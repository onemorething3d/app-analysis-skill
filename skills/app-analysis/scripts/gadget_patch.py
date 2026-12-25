#!/usr/bin/env python3
"""gadget_patch.py IN.apk OUT.apk [--cls a.b.C]
Put the Frida gadget (arm64) into a single APK, keeping an existing <clinit>.
objection 1.12.5 misses a <clinit> that is not the first direct method and adds a second one,
so the app loses its static initialisers and crashes."""
import argparse, os, re, shutil, subprocess, sys, tempfile, zipfile

VER = os.environ.get("FRIDA_VERSION", "17.32.3")
GADGET = os.path.join(os.environ.get("APP_ANALYSIS_TOOLS", os.path.expanduser("~/tools")), f"frida/frida-gadget-{VER}-android-arm64.so")
KS = os.path.expanduser("~/.android/debug.keystore")
A = "{http://schemas.android.com/apk/res/android}"
LOAD = ['    const-string v0, "frida-gadget"', "",
        "    invoke-static {v0}, Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V", ""]


def run(*c):
    r = subprocess.run(c, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"failed: {' '.join(c[:3])}\n{(r.stdout + r.stderr)[-1500:]}")
    return r.stdout


def pick_class(manifest):
    import xml.etree.ElementTree as ET
    root = ET.parse(manifest).getroot()
    app = root.find("application")
    name = app.get(A + "name")
    if not name:
        for act in list(app.findall("activity")) + list(app.findall("activity-alias")):
            if any(c.get(A + "name") == "android.intent.category.LAUNCHER" for c in act.iter("category")):
                name = act.get(A + "targetActivity") or act.get(A + "name")
                break
    if not name:
        sys.exit("no Application or launcher activity found; pass --cls")
    pkg = root.get("package")
    return pkg + name if name.startswith(".") else name if "." in name else f"{pkg}.{name}"


def patch_smali(path):
    L = open(path, encoding="utf8").read().split("\n")
    start = next((i for i, l in enumerate(L) if l.startswith(".method") and "<clinit>()V" in l), None)
    if start is None:
        L += ["", ".method static constructor <clinit>()V", "    .locals 1", ""] + LOAD + ["    return-void", ".end method", ""]
        how = "new <clinit>"
    else:
        i = next(i for i in range(start, len(L)) if re.match(r"\s*\.(locals|registers) \d+", L[i]))
        kind, n = L[i].split()
        L[i] = f"    {kind} {max(int(n), 1)}"
        i += 1
        while not L[i].strip() or L[i].strip().startswith(".annotation"):
            if L[i].strip().startswith(".annotation"):
                while L[i].strip() != ".end annotation":
                    i += 1
            i += 1
        L[i:i] = LOAD
        how = "existing <clinit> kept"
    open(path, "w", encoding="utf8").write("\n".join(L))
    return how


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--cls")
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"{a.out} already exists")
    if not os.path.isfile(GADGET):
        sys.exit(f"gadget missing: {GADGET}\nrun: frida-android fetch")
    t = tempfile.mkdtemp(prefix="gadget_")
    try:
        d = f"{t}/x"
        run("apktool", "d", "-q", os.path.abspath(a.src), "-o", d)
        mf = f"{d}/AndroidManifest.xml"
        cls = a.cls or pick_class(mf)
        rel = cls.replace(".", "/") + ".smali"
        hit = [p for s in sorted(os.listdir(d)) if s.startswith("smali") and os.path.isfile(p := f"{d}/{s}/{rel}")]
        if not hit:
            sys.exit(f"class {cls} not found (packed app?); pass --cls")
        print(cls, "-", patch_smali(hit[0]))
        s = open(mf, encoding="utf8").read()
        if '"android.permission.INTERNET"' not in s:
            s = s.replace("<application", '<uses-permission android:name="android.permission.INTERNET"/>\n    <application', 1)
        s = re.sub(r'android:extractNativeLibs="false"', 'android:extractNativeLibs="true"', s)
        open(mf, "w", encoding="utf8").write(s)
        libs = f"{d}/lib"
        if os.path.isdir(libs) and "arm64-v8a" not in os.listdir(libs):
            sys.exit(f"app has only {os.listdir(libs)}; this gadget is arm64")
        os.makedirs(f"{libs}/arm64-v8a", exist_ok=True)
        shutil.copy(GADGET, f"{libs}/arm64-v8a/libfrida-gadget.so")
        run("apktool", "b", "-q", d, "-o", f"{t}/u.apk")
        run("zipalign", "-P", "16", "4", f"{t}/u.apk", f"{t}/al.apk")
        run("apksigner", "sign", "--ks", KS, "--ks-pass", "pass:android", "--v4-signing-enabled", "false",
            "--out", f"{t}/s.apk", f"{t}/al.apk")
        run("apksigner", "verify", f"{t}/s.apk")
        if "lib/arm64-v8a/libfrida-gadget.so" not in zipfile.ZipFile(f"{t}/s.apk").namelist():
            sys.exit("gadget missing from the result")
        shutil.move(f"{t}/s.apk", a.out)
        print("ok", a.out)
    finally:
        shutil.rmtree(t, ignore_errors=True)


main()
