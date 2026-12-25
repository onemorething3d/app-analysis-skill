#!/usr/bin/env python3
# Needs IDA 9+ with idalib: pip install idapro, then run IDA's py-activate-idalib.py once.
"""Name IL2CPP functions in IDA without a window (idalib), using a Cpp2IL ISIL dump.

  cpp2il_ida_apply.py libil2cpp.so isil출력폴더

For metadata versions Il2CppDumper cannot read (e.g. 107). Make the dump with a Cpp2IL that supports the version:
  Cpp2IL --game-path 앱.apk --output-as isil --output-to $W/isil </dev/null
Names functions as Namespace.Type::Method_<addr>. Names only (no C types). Creates libil2cpp.so.i64 next to the binary:
give it a copy in a temp folder and run with run_in_background (64MB .so: about 8 min).
"""
import os, re, sys, time, pathlib

def split_ret(sig):
    """'System.Void Foo<A, B>(int x)' -> 'Foo<A, B>' (drop the return type and the parameters)."""
    depth, start, end = 0, 0, len(sig)
    for i, c in enumerate(sig):
        if c == "<": depth += 1
        elif c == ">": depth -= 1
        elif depth == 0 and c == " " and start == 0:
            start = i + 1
        elif depth == 0 and c == "(":
            end = i
            break
    return sig[start:end]

def parse(isil_dir):
    out = []
    for f in pathlib.Path(isil_dir).rglob("*.txt"):
        typ, method, want = None, None, False
        for line in f.read_text(errors="replace").splitlines():
            if line.startswith("Type: "):
                typ = line[6:].strip()
            elif line.startswith("Method: "):
                method, want = line[8:].strip(), True
            elif want and line.startswith("\t0x"):
                out.append((int(line.split()[0], 16), typ, method))
                want = False
    return out

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    binary = str(pathlib.Path(sys.argv[1]).expanduser().resolve())
    isil = pathlib.Path(sys.argv[2]).expanduser().resolve()
    if not os.path.isfile(binary) or not isil.is_dir():
        sys.exit("binary or isil dir not found")
    items = parse(isil)
    print(f"methods in dump: {len(items)}", flush=True)
    import idapro
    t = time.time()
    if idapro.open_database(binary, True) != 0:
        sys.exit("open_database failed")
    print(f"opened + analyzed in {time.time() - t:.0f}s", flush=True)
    import idc, ida_funcs, ida_name
    t = time.time()
    # 1) IDA often merges neighbouring methods into one big function: split it at every method start.
    split = 0
    for addr, _, _ in items:
        f = ida_funcs.get_func(addr)
        if f and f.start_ea != addr:
            old = f.start_ea
            ida_funcs.del_func(old)
            ida_funcs.add_func(addr)
            ida_funcs.add_func(old)
            split += 1
        elif not f:
            ida_funcs.add_func(addr)
    print(f"functions split: {split}", flush=True)
    # 2) names
    ok = 0
    for addr, typ, method in items:
        name = re.sub(r"[^0-9A-Za-z_$.:]", "_", f"{typ}::{split_ret(method)}")[:180] + f"_{addr:x}"
        if ida_name.set_name(addr, name, ida_name.SN_NOWARN | ida_name.SN_NOCHECK):
            ok += 1
    print(f"names applied: {ok}/{len(items)} in {time.time() - t:.0f}s", flush=True)
    named = sum(1 for i in range(ida_funcs.get_func_qty())
                if not ida_funcs.get_func_name(ida_funcs.getn_func(i).start_ea).startswith(("sub_", "j_sub_")))
    print(f"functions: {ida_funcs.get_func_qty()}, named: {named}", flush=True)
    idapro.close_database(True)

main()
