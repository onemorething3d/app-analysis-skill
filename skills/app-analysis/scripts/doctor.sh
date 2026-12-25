#!/bin/bash
# doctor.sh : show which analysis tools this Mac has. Read-only.
T="${APP_ANALYSIS_TOOLS:-$HOME/tools}"; V="${FRIDA_VERSION:-17.32.3}"
c() { for x in "$@"; do command -v "$x" >/dev/null 2>&1 && printf '  ok       %s\n' "$x" || printf '  missing  %s\n' "$x"; done; }
f() { [ -e "$2" ] && printf '  ok       %s\n' "$1" || printf '  missing  %s (%s)\n' "$1" "$2"; }
echo "Base";      c uv jadx apktool rg jq apkid aapt2 dexdump zipalign apksigner adb binwalk radiff2
echo "Frameworks"; c blutter cpp2il ilspycmd dotnet hbc-decompiler asar wasm-objdump vineflower
f Il2CppDumper "$T/il2cppdumper/Il2CppDumper.dll"; f APKEditor "$T/apkeditor/APKEditor.jar"
echo "Network";   c tshark mitmdump
echo "MCP / decompilers"; c jadx_mcp_server ghidra-mcp idalib-mcp
f "Ghidra" "${GHIDRA_INSTALL_DIR:-/opt/homebrew/opt/ghidra/libexec}"; f "GhidraMCP.jar" "$T/ghidra-mcp/GhidraMCP.jar"
f "JEB" "$(ls -d /Applications/JEB-*/ 2>/dev/null | sort -V | tail -1 | grep . || echo '/Applications/JEB-*')"
f "ImHex" /Applications/ImHex.app
echo "Frida ($V)"; c frida objection
f frida-server "$T/frida/frida-server-$V-android-arm64"; f frida-gadget "$T/frida/frida-gadget-$V-android-arm64.so"
f "AVD frida_lab" "$HOME/.android/avd/frida_lab.ini"
exit 0
