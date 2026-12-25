# app-analysis

APK, 네이티브 바이너리, 데스크톱 앱, 웹 JavaScript를 분석하는 **Claude Code 스킬**이에요. 상황에 맞는 도구를 고르고, 창 없이 켜고, 큰 결과를 토큰을 아끼며 읽는 방법이 들어 있어요. macOS(Apple Silicon)용이고 문서는 한국어예요.

> *A Claude Code skill for static and dynamic analysis of Android apps, native binaries, desktop apps and web JavaScript on Apple Silicon Macs. The instructions are written in Korean.*

## 할 수 있는 일

| 대상 | 쓰는 도구 |
|---|---|
| APK (Java·Kotlin) | JADX, JEB Pro, apktool |
| Flutter / Unity / React Native | blutter / Il2CppDumper·Cpp2IL / hermes-dec |
| Electron·.NET·Go·Rust·WebAssembly | asar, ilspycmd, IDA, wabt |
| `.so`·dylib·ELF·PE | IDA(idalib), Ghidra |
| 실행 중인 값 보기 | Frida (에뮬레이터, gadget) |
| 고쳐서 다시 빌드·서명 | apktool, zipalign, apksigner |

IDA와 JEB는 유료이고 없어도 돼요. 없으면 Ghidra와 JADX를 써요.

## 설치

Claude Code에서:

```
/plugin marketplace add onemorething3d/app-analysis-skill
/plugin install app-analysis@app-analysis-skill
```

플러그인 없이 쓰려면:

```bash
git clone https://github.com/onemorething3d/app-analysis-skill
cp -R app-analysis-skill/skills/app-analysis ~/.claude/skills/
```

분석 도구는 따로 설치해요. 무엇이 빠졌는지는 아래 명령으로 보고, 설치 방법은 [setup.md](skills/app-analysis/references/setup.md)를 봐요.

```bash
~/.claude/skills/app-analysis/scripts/doctor.sh
```

## 쓰는 법

평소처럼 부탁하면 돼요.

- "이 APK 분석해줘. 어떤 서버와 통신해?"
- "이 `.so`에서 `check_login`이 무슨 일을 하는지 봐줘"
- "두 버전에서 바뀐 부분 비교해줘"

## 들어 있는 스크립트

| 파일 | 하는 일 |
|---|---|
| `jadx_mcp.sh` | jadx-ai-mcp 서버를 GUI 없이, 127.0.0.1에만 켜요 |
| `jeb_mcp.sh` | JEB Pro의 MCP 서버를 GUI 없이 켜요 |
| `ghidra_ask.py` | Ghidra를 잠깐 켜서 질문 몇 개만 하고 꺼요 |
| `il2cpp_ida_apply.py`, `cpp2il_ida_apply.py`, `blutter_ida_apply.py` | Unity·Flutter 함수 이름을 IDA에 창 없이 입혀요 |
| `il2cpp_meta_dump.py` | 실행 중인 Unity 앱에서 메타데이터를 꺼내요 |
| `gadget_patch.py` | Frida gadget을 APK에 넣어요 |
| `frida-android` | Frida용 에뮬레이터와 frida-server를 켜고 꺼요 |
| `mcp/frida_mcp.py`, `mcp/imhex_mcp.py` | Frida·ImHex용 작은 MCP 서버 |

## 한계

- Apple Silicon 맥에서만 시험했어요.
- JADX·JEB 헤드리스 런처는 각 프로그램의 내부 클래스를 써서, 새 버전에서 깨질 수 있어요(확인한 버전: jadx-ai-mcp 6.5.0, JEB 5.48.0).
- 암호화된 Unity 메타데이터를 가진 앱으로는 시험하지 못했어요.

## 책임 있는 사용

본인 앱, 허락받은 보안 점검, CTF·교육, 상호운용·개인 연구에 쓰세요. 라이선스·결제 검사를 없앤 복제본을 만들거나 남의 서비스를 허락 없이 건드리는 데 쓰지 마세요. 스킬에도 같은 규칙이 들어 있어요. 지역의 법과 앱 약관을 지키는 책임은 사용자에게 있어요.

## 라이선스

이 저장소의 코드와 문서는 [MIT](LICENSE)예요. 각 분석 도구는 포함돼 있지 않고, 저마다의 라이선스를 따라요.
