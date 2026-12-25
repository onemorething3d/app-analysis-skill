# 설치 (macOS, Apple Silicon)

`$S/doctor.sh`로 빠진 것을 확인하고 **지금 일에 필요한 것만** 설치해요. 설치 전에 사용자에게 알려요. 내려받는 도구의 기본 폴더는 `~/tools`(바꾸려면 `APP_ANALYSIS_TOOLS`)예요.

## 기본

```bash
brew install uv jadx apktool ripgrep jq binwalk radare2 wabt openjdk@21 node
brew install --cask android-commandlinetools wireshark   # sdkmanager "build-tools;36.0.0" "platform-tools" → aapt2·apksigner·zipalign·dexdump를 PATH에
uv tool install apkid; uv tool install mitmproxy; uv tool install frida-tools; uv tool install hermes-dec
npm install -g @electron/asar
```

## 선택 도구

| 쓰임 | 설치 |
|---|---|
| JADX MCP | `uv tool install git+https://github.com/zinja-coder/jadx-mcp-server`, jadx-gui 플러그인 `jadx-ai-mcp`(`jadx plugins --install "github:zinja-coder:jadx-ai-mcp"`) → `claude mcp add -s user jadx-mcp-server -- jadx_mcp_server` |
| apktool MCP | https://github.com/zinja-coder/apktool-mcp-server 를 받아 `--workspace 폴더`로 등록 |
| JEB Pro(유료, CE·Android 에디션은 창 없는 실행이 안 돼요) | `/Applications/JEB-버전/`에 설치 → `claude mcp add -s user -t http jeb http://localhost:8425/mcp`, GUI는 `jeb-gui` 8426 |
| IDA Pro 9+(유료, Free는 안 돼요) | https://github.com/mrexodia/ida-pro-mcp . idalib을 켠 파이썬에서 `idalib-mcp --stdio`로 등록. `*_ida_apply.py`도 그 파이썬으로 실행해요 |
| Ghidra | `brew install ghidra openjdk@25`, `uv tool install "ghidra-mcp[headless] @ git+https://github.com/LaurieWired/GhidraMCP"`, 릴리스의 `GhidraMCP.jar`를 `~/tools/ghidra-mcp/`에 |
| Frida MCP | `claude mcp add -s user frida -- $S/mcp/frida_mcp.py`, `$S/frida-android fetch` |
| Frida용 에뮬레이터 | `sdkmanager "emulator" "system-images;android-35;google_apis;arm64-v8a"` → `avdmanager create avd -n frida_lab -k "system-images;android-35;google_apis;arm64-v8a"`(Play 스토어 이미지는 루트가 안 돼요) |
| ImHex MCP | `brew install --cask imhex` → `claude mcp add -s user imhex -- $S/mcp/imhex_mcp.py` |
| Flutter | https://github.com/worawit/blutter 를 `~/tools/blutter`에 받고, `blutter.py`를 부르는 `blutter` 명령을 PATH에 |
| Unity | [Cpp2IL](https://github.com/SamboyCoding/Cpp2IL) 릴리스를 `cpp2il`로, [Il2CppDumper](https://github.com/Perfare/Il2CppDumper) .NET판을 `~/tools/il2cppdumper/`에, `dotnet tool install -g ilspycmd` |
| split APK 합치기 | [APKEditor](https://github.com/REAndroid/APKEditor) 릴리스를 `~/tools/apkeditor/APKEditor.jar`로 |

`claude mcp add`의 `$S`는 실제 절대 경로로 바꿔요. 등록한 MCP는 새 세션부터 보여요.

다른 에이전트에서는 등록 명령만 달라요.

| | 명령 실행형 | HTTP형(JEB) |
|---|---|---|
| Codex CLI | `codex mcp add 이름 -- 명령` | `codex mcp add 이름 --url 주소` |
| Antigravity CLI | `agy mcp add 이름 명령` | `agy mcp add --type http 이름 주소` |
