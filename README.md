# app-analysis

![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![macOS](https://img.shields.io/badge/macOS-Apple%20Silicon-000000?logo=apple&logoColor=white)
![Agents](https://img.shields.io/badge/Agents-Claude%20Code%20%7C%20Codex%20%7C%20Antigravity-6E56CF)
![Language](https://img.shields.io/badge/Language-한국어-2EA043)

https://github.com/user-attachments/assets/00426673-dc71-485c-9ea4-641b39d23236

**소개 영상** (34초, 소리 있음). Codex CLI 장면은 시험용으로 제작한 앱을 분석한 실제 녹화를 빠르게 재생한 것이다(실제 분석 시간 18초).

APK, 네이티브 바이너리, 데스크톱 앱, 웹 JavaScript를 분석하는 AI 코딩 에이전트용 스킬이다. 대상에 맞는 분석 도구를 고르는 기준, 도구를 GUI 없이 실행하는 방법, 큰 분석 결과를 적은 토큰으로 읽는 방법을 담고 있다. Claude Code를 기준으로 작성했으며, 같은 `SKILL.md` 형식을 읽는 Codex CLI와 Antigravity CLI(`agy`)에서도 사용할 수 있다. 대상 환경은 Apple Silicon 기반 macOS이고, 스킬 본문은 한국어로 작성되어 있다.

[분석 절차](#분석-절차) · [대상과 도구](#1-분석-대상과-도구) · [지원 에이전트](#2-지원-에이전트) · [설치](#3-설치) · [사용법](#4-사용법) · [스크립트](#5-포함된-스크립트)

> *An agent skill for static and dynamic analysis of Android apps, native binaries, desktop apps and web JavaScript on Apple Silicon Macs. Built for Claude Code; also usable from Codex CLI and Antigravity CLI. The instructions are written in Korean.*

<p align="center"><img src="docs/images/demo.gif" width="720" alt="Codex CLI 화면 녹화. notes.apk 분석을 요청하자 app-analysis 스킬을 읽고 명령을 실행한 뒤, 통신 서버와 HMAC-SHA256 요청 서명 방식을 답한다."></p>

**그림 1.** Codex CLI에서 스킬로 APK를 분석하는 화면. 시험용으로 제작한 앱을 대상으로 실제 터미널 화면을 녹화하였다. 요청문은 스크립트로 입력하였고 2배속으로 재생된다(실제 분석 시간 24초).

## 분석 절차

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-dark.svg">
    <img src="docs/images/flow-light.svg" width="640" alt="분석 절차 흐름도. 정체 파악, 정적 분석 순으로 진행하고, 답을 얻지 못하면 동적 분석을 거쳐 결과를 보고한다. 수정 요청이 있을 때만 재빌드하고 서명한다.">
  </picture>
</p>

**그림 2.** 분석 절차. 2단계(정적 분석)에서 답을 얻지 못한 경우에만 동적 분석을 수행한다.

## 1. 분석 대상과 도구

| 대상 | 사용 도구 |
|---|---|
| APK (Java·Kotlin) | JADX, JEB Pro, apktool |
| Flutter / Unity / React Native | blutter / Il2CppDumper·Cpp2IL / hermes-dec |
| Electron·.NET·Go·Rust·WebAssembly | asar, ilspycmd, IDA, wabt |
| `.so`·dylib·ELF·PE | IDA(idalib), Ghidra |
| 실행 중인 값 확인 | Frida (에뮬레이터, gadget) |
| 수정 후 재빌드·서명 | apktool, zipalign, apksigner |

IDA와 JEB는 필수가 아니다. 두 도구가 없으면 Ghidra와 JADX로 대체한다. 에디션별 지원 범위는 다음과 같다(2026년 12월 제작사 비교표 기준).

| 도구 | 에디션 | MCP 서버 | GUI 없는 실행 | 비고 |
|---|---|---|---|---|
| IDA | Free | 불가 | 불가 | Ghidra로 대체한다 |
| | Home | 공식 서버 가능 | 가능 | 비상업용이다. `ida-pro-mcp`의 지원 여부는 명시되어 있지 않다 |
| | Pro | 가능 | 가능 | 이 스킬의 기준 환경이다 |
| JEB | CE | 미확인 | 불가 | APK(Dalvik) 디컴파일러가 없으므로 JADX로 대체한다 |
| | Android | 미확인 | 불가 | `jeb_mcp.sh start`를 사용할 수 없다 |
| | Pro | 가능 | 가능 | 이 스킬의 기준 환경이다 |

이 스킬은 IDA에 [`ida-pro-mcp`](https://github.com/mrexodia/ida-pro-mcp)를 사용하며, 해당 프로젝트는 IDA Pro를 요구하고 IDA Free를 지원하지 않는다. 제작사의 [공식 IDA MCP 서버](https://github.com/HexRaysSA/ida-mcp)는 IDA 9.4 이상이 필요하며 이 스킬에서는 시험하지 않았다. 에디션별 기능은 [IDA](https://docs.hex-rays.com/editions-and-licenses/ida-features-by-edition)와 [JEB](https://www.pnfsoftware.com/jeb/#features-matrix)의 비교표에서 확인할 수 있다.

## 2. 지원 에이전트

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/arch-dark.svg">
    <img src="docs/images/arch-light.svg" width="640" alt="구조도. 에이전트가 app-analysis 스킬의 SKILL.md와 references를 읽고, MCP 서버나 스크립트로 분석 도구를 실행한다.">
  </picture>
</p>

**그림 3.** 구성. 에이전트는 스킬의 절차와 규칙을 읽고 분석 도구를 GUI 없이 실행한다. 분석 도구는 MCP 서버로 실행하는 것과 스크립트로 실행하는 것으로 나뉘며, IDA는 두 방법을 모두 사용한다. Pro로 표기한 도구는 해당 방법에 Pro 에디션이 필요하다. 스크립트로 실행하는 IDA에는 idalib을 지원하는 Home 이상의 에디션이 필요하다. JADX와 JEB의 MCP 서버를 시작하는 스크립트도 포함되어 있다.

| 에이전트 | 스킬 위치 | 확인 범위 |
|---|---|---|
| Claude Code | 플러그인 또는 `~/.claude/skills/` | 플러그인 설치, 실제 APK 분석 |
| Codex CLI | `~/.agents/skills/` 또는 프로젝트의 `.agents/skills/` | 프로젝트 폴더에서 스킬 인식, 스크립트 실행, 소형 바이너리 분석 |
| Antigravity CLI | 프로젝트의 `.agents/skills/` | 스킬 인식과 문서 읽기 |

본문에 나오는 `run_in_background`와 `ToolSearch`는 Claude Code의 기능 이름이다. 다른 에이전트에서는 각각 백그라운드 실행과 도구 검색에 해당하는 기능으로 대신한다.

## 3. 설치

### 3.1 Claude Code

```
/plugin marketplace add onemorething3d/app-analysis-skill
/plugin install app-analysis@app-analysis-skill
```

### 3.2 Codex CLI

```bash
git clone https://github.com/onemorething3d/app-analysis-skill
mkdir -p ~/.agents/skills
cp -R app-analysis-skill/skills/app-analysis ~/.agents/skills/
```

### 3.3 Antigravity CLI

분석 작업을 하는 프로젝트 폴더에서 실행한다.

```bash
git clone https://github.com/onemorething3d/app-analysis-skill /tmp/app-analysis-skill
mkdir -p .agents/skills
cp -R /tmp/app-analysis-skill/skills/app-analysis .agents/skills/
```

### 3.4 분석 도구

분석 도구는 저장소에 포함되어 있지 않으므로 별도로 설치한다. 누락된 도구는 내려받은 저장소 폴더 안에서 다음 명령으로 확인한다. 도구별 설치 방법은 [setup.md](skills/app-analysis/references/setup.md)에 정리되어 있다.

```bash
skills/app-analysis/scripts/doctor.sh
```

## 4. 사용법

별도의 명령 없이 일반적인 문장으로 요청한다.

- "이 APK 분석해줘. 어떤 서버와 통신해?"
- "이 `.so`에서 `check_login`이 무슨 일을 하는지 봐줘"
- "두 버전에서 바뀐 부분 비교해줘"

스킬이 자동으로 호출되지 않으면 요청에 스킬 이름 `app-analysis`를 함께 적는다.

## 5. 포함된 스크립트

| 파일 | 기능 |
|---|---|
| `doctor.sh` | 설치된 도구와 누락된 도구를 표시한다 |
| `jadx_mcp.sh` | jadx-ai-mcp 서버를 GUI 없이 127.0.0.1에서만 실행한다 |
| `jeb_mcp.sh` | JEB Pro의 MCP 서버를 GUI 없이 실행한다 |
| `ghidra_ask.py` | Ghidra를 실행해 지정한 질의를 처리한 뒤 종료한다 |
| `il2cpp_ida_apply.py`, `cpp2il_ida_apply.py`, `blutter_ida_apply.py` | Unity·Flutter 함수 이름을 IDA 데이터베이스에 적용한다 |
| `il2cpp_meta_dump.py` | 실행 중인 Unity 앱의 메모리에서 메타데이터를 추출한다 |
| `gadget_patch.py` | APK에 Frida gadget을 삽입한다 |
| `frida-android` | Frida용 에뮬레이터와 frida-server를 시작하고 종료한다 |
| `mcp/frida_mcp.py`, `mcp/imhex_mcp.py` | Frida와 ImHex를 위한 소형 MCP 서버다 |

![같은 함수의 디컴파일 결과를 위아래로 비교한 그림. 적용 전에는 sub_AF5A10처럼 주소만 보이고, 적용 후에는 ShootAR_Bullet__OnTriggerEnter, GetComponent_Enemy, Destroy 같은 이름이 보인다.](docs/images/before-after.png)

**그림 4.** `il2cpp_ida_apply.py` 적용 전후의 IDA 디컴파일 결과. 적용 후에는 총알이 적과 충돌하면 두 객체를 제거하는 함수임을 이름만으로 파악할 수 있다. 반복 코드와 형 변환은 생략하였다. 표본은 MIT 라이선스로 공개된 [ShootAR](https://github.com/AnimaRain/ShootAR) v0.5.0이다.

## 6. 한계

- Apple Silicon Mac에서만 시험하였다.
- JADX와 JEB의 헤드리스 런처는 각 프로그램의 내부 클래스를 사용하므로 새 버전에서 동작하지 않을 수 있다. 기준 버전은 jadx-ai-mcp 6.5.0과 JEB 5.48.0이다.
- 메타데이터가 암호화된 Unity 앱으로는 시험하지 못하였다.
- Antigravity CLI에서는 스크립트 실행까지 확인하지 못하였다.

## 7. 책임 있는 사용

이 스킬은 본인이 만든 앱, 허락받은 보안 점검, CTF와 교육, 상호운용 및 개인 연구를 위한 것이다. 라이선스나 결제 검사를 제거한 복제본을 만들거나 타인의 서비스를 허락 없이 조작하는 데 사용해서는 안 된다. 같은 규칙이 스킬 본문에도 포함되어 있다. 관련 법률과 앱 약관을 준수할 책임은 사용자에게 있다.

## 8. 라이선스

이 저장소의 코드와 문서는 [MIT 라이선스](LICENSE)를 따른다. 분석 도구는 저장소에 포함되어 있지 않으며 각 도구의 라이선스를 따른다. 그림 3의 에이전트·도구 아이콘과 상표는 각 소유자의 것으로, 제품을 식별하기 위해서만 사용하였으며 MIT 라이선스가 적용되지 않는다. 이 프로젝트는 해당 제품의 제작사와 제휴 관계가 없다.
