#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["frida==17.32.3"]
# ///
"""Dump the decrypted IL2CPP global-metadata.dat from a running Android app's memory (Frida).

  il2cpp_meta_dump.py PACKAGE OUT.dat [--device emulator-5610] [--wait 20]

Spawns the app, waits until libil2cpp has loaded its metadata, scans readable memory for the metadata magic
(af 1b b1 fa + version), works out the length from the header's (offset,size) pairs and writes it to OUT.dat.
Use it when the file inside the APK is encrypted/obfuscated but the game decrypts it at start-up.
It does not defeat Frida detection: if the app kills itself, it prints that.
"""
import argparse, sys, time, frida

JS = r"""
rpc.exports = {
  find() {
    const out = [];
    for (const r of Process.enumerateRanges('r--')) {
      if (r.size < 0x1000) continue;
      try {
        for (const m of Memory.scanSync(r.base, r.size, 'af 1b b1 fa')) {
          const v = m.address.add(4).readS32();
          if (v >= 20 && v <= 140) out.push({addr: m.address.toString(), version: v, range: r.base.toString(), rsize: r.size});
        }
      } catch (e) {}
    }
    return out;
  },
  read(addr, n) { return ptr(addr).readByteArray(n); }
};
"""

def meta_len(head):
    import struct
    ints = struct.unpack('<%di' % (len(head) // 4), head)
    end = 0
    for i in range(2, len(ints) - 1, 2):
        off, size = ints[i], ints[i + 1]
        if off < 0x100:
            if off == 0 and size == 0:
                continue
            break
        if 0 <= size < 0x20000000 and off < 0x20000000:
            end = max(end, off + size)
    return end

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("package"); ap.add_argument("out")
    ap.add_argument("--device", default="emulator-5610"); ap.add_argument("--wait", type=int, default=20)
    a = ap.parse_args()
    dev = frida.get_device(a.device)
    pid = dev.spawn([a.package])
    sess = dev.attach(pid)
    dead = []
    sess.on("detached", lambda reason, crash: dead.append(reason))
    sc = sess.create_script(JS); sc.load()
    dev.resume(pid)
    t0, hits = time.time(), []
    while time.time() - t0 < a.wait and not dead:
        time.sleep(3)
        try:
            hits = sc.exports_sync.find()
        except Exception as e:
            print("scan failed:", e); break
        if hits: break
    if dead:
        sys.exit(f"app detached/killed: {dead[0]} (Frida detection?)")
    if not hits:
        sys.exit("metadata magic not found in memory")
    print(f"found {len(hits)} copies:", [(h['addr'], h['version']) for h in hits], flush=True)
    best = None
    for h in hits:
        head = sc.exports_sync.read(h['addr'], 0x200)
        n = meta_len(bytes(head))
        if n and (best is None or n > best[1]):
            best = (h, n)
    if not best:
        sys.exit("header looks odd; could not compute length")
    h, n = best
    data = bytearray()
    for off in range(0, n, 1 << 20):
        data += bytes(sc.exports_sync.read(hex(int(h['addr'], 16) + off), min(1 << 20, n - off)))
    open(a.out, "wb").write(data)
    print(f"wrote {len(data)} bytes, version {h['version']} -> {a.out}")
    try:
        dev.kill(pid)
    except Exception:
        pass

main()
