#!/usr/bin/env python3
# Needs IDA 9+ with idalib: pip install idapro, then run IDA's py-activate-idalib.py once.
"""Name Dart (Flutter) functions in IDA without a window (idalib), using blutter output.

  blutter_ida_apply.py libapp.so blutter출력폴더

Runs the function-name part of <out>/ida_script/addNames.py and imports ida_dart_struct.h (DartThread, DartObjectPool types).
The struct-comment part of addNames.py uses the ida_struct module, which IDA 9.4 no longer has, so it is skipped.
Creates libapp.so.i64 next to the binary, so give it a copy in a temp folder. Run with run_in_background.
"""
import os, sys, time, pathlib

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    binary = str(pathlib.Path(sys.argv[1]).expanduser().resolve())
    out = pathlib.Path(sys.argv[2]).expanduser().resolve()
    script = out / "ida_script" / "addNames.py"
    for p in (pathlib.Path(binary), script):
        if not p.is_file():
            sys.exit(f"not found: {p}")
    src = script.read_text().split("\nimport ida_struct", 1)[0]
    header = out / "ida_script" / "ida_dart_struct.h"
    import idapro
    t = time.time()
    if idapro.open_database(binary, True) != 0:
        sys.exit("open_database failed")
    print(f"opened + analyzed in {time.time() - t:.0f}s", flush=True)
    import idc
    g = {"__name__": "__main__"}
    exec("from idc import *\nimport idaapi, idc, ida_funcs, ida_kernwin, ida_typeinf\n", g)
    t = time.time()
    try:
        exec(compile(src, "blutter_addNames", "exec"), g)
    except Exception as e:  # keep the names already applied
        print(f"script stopped: {type(e).__name__}: {e}", flush=True)
    print(f"names applied in {time.time() - t:.0f}s", flush=True)
    if header.is_file():
        print(f"struct header errors: {idc.parse_decls(str(header), idc.PT_FILE)}", flush=True)
    import ida_funcs
    named = sum(1 for i in range(ida_funcs.get_func_qty())
                if not ida_funcs.get_func_name(ida_funcs.getn_func(i).start_ea).startswith(("sub_", "j_sub_")))
    print(f"functions: {ida_funcs.get_func_qty()}, named: {named}", flush=True)
    idapro.close_database(True)

main()
