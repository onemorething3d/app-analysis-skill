#!/usr/bin/env python3
# Needs IDA 9+ with idalib: pip install idapro, then run IDA's py-activate-idalib.py once.
"""Name IL2CPP functions in IDA without a window (idalib), using Il2CppDumper output.

  il2cpp_ida_apply.py libil2cpp.so script.json [il2cpp.h]

With il2cpp.h it runs Il2CppDumper's ida_with_struct_py3.py (names + C types), otherwise ida_py3.py (names only).
The IDA scripts ask for files in a dialog; this replaces those two calls with the given paths.
Creates libil2cpp.so.i64 next to the binary, so give it a copy in a temp folder. Auto analysis of a 15MB .so takes ~2.5 min,
applying the names a few more minutes: run it with run_in_background.
"""
import os, sys, time, pathlib

TOOLS = pathlib.Path(os.environ.get("APP_ANALYSIS_TOOLS", pathlib.Path.home() / "tools"))
DUMPER = TOOLS / "il2cppdumper"

def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    binary, script_json = (str(pathlib.Path(p).expanduser().resolve()) for p in sys.argv[1:3])
    header = str(pathlib.Path(sys.argv[3]).expanduser().resolve()) if len(sys.argv) == 4 else None
    for p in (binary, script_json, header):
        if p and not os.path.isfile(p):
            sys.exit(f"not found: {p}")
    src = (DUMPER / ("ida_with_struct_py3.py" if header else "ida_py3.py")).read_text()
    src = src.replace("idaapi.ask_file(False, '*.json', 'script.json from Il2cppdumper')", repr(script_json))
    if header:
        src = src.replace("idaapi.ask_file(False, '*.h', 'il2cpp.h from Il2cppdumper')", repr(header))
    if "ask_file" in src:
        sys.exit("IDA script changed upstream: ask_file call not replaced")

    import idapro
    t = time.time()
    if idapro.open_database(binary, True) != 0:
        sys.exit("open_database failed")
    print(f"opened + analyzed in {time.time() - t:.0f}s", flush=True)
    g = {"__name__": "__main__"}
    exec("from idc import *\nimport idaapi, idc, ida_funcs, ida_kernwin, ida_typeinf\n", g)
    t = time.time()
    exec(compile(src, "il2cpp_ida_script", "exec"), g)
    print(f"names applied in {time.time() - t:.0f}s", flush=True)
    import ida_funcs
    named = sum(1 for i in range(ida_funcs.get_func_qty())
                if not ida_funcs.get_func_name(ida_funcs.getn_func(i).start_ea).startswith(("sub_", "j_sub_")))
    print(f"functions: {ida_funcs.get_func_qty()}, named: {named}", flush=True)
    idapro.close_database(True)

main()
