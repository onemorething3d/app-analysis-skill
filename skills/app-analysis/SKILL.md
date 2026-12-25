---
name: app-analysis
description: 컴파일된 파일(APK·DEX·.so·dylib·exe·펌웨어), 데스크톱 앱(Electron·.NET·Go·Rust), 남의 웹사이트의 JavaScript, pcap을 분석·디컴파일·후킹·수정할 때의 필수 시작점. `file`·`nm`·`strings`·IDA·JEB·JADX·Frida 같은 첫 명령을 쓰기 전에 반드시 먼저 불러요. "이 파일 분석해줘", "뜯어봐", "무슨 일을 하는 함수야?", "후킹해줘", "고쳐서 다시 빌드·서명해줘", "두 버전 비교해줘"에 써요. macOS용 도구 쓰는 법과, 암호화·패킹·탐지를 만났을 때의 규칙이 들어 있어요. 소스가 있는 프로젝트의 평소 개발에는 쓰지 않아요.
---

# 앱·바이너리 분석

도구는 묻지 말고 골라서 직접 켜요. 답은 아래 "답 쓰기" 형식으로 적어요.

스크립트 폴더는 이 `SKILL.md`가 있는 폴더의 `scripts/`예요(Claude Code에서는 `${CLAUDE_SKILL_DIR}/scripts`). 참고 문서의 `$S`와 `scripts/`는 이 경로로 바꿔서 실행해요. 도구가 없거나 처음 쓰는 맥이면 `$S/doctor.sh`로 빠진 것을 보고 [references/setup.md](references/setup.md)를 읽어요.

## 범위

- 겉으로 보이는 코드·구조를 읽는 것은 바로 해요.
- **보호(암호화·패킹·난독화·루팅/후킹 탐지·서명 검사)를 푸는 일은 정당한 분석일 때 해요**: 본인 앱, 허락받은 보안 점검, CTF·교육, 악성코드 분석, 상호운용·개인 연구. 대화에서 목적이 드러나지 않으면 한 번만 물어요.
- **하지 않는 것**: ① 라이선스·결제·구독·광고 검사를 없앤 복제본 만들기(검사 방식을 읽고 설명하는 것은 해요). ② 허락 없이 남의 서버·계정·결제에 요청을 보내거나 값을 바꾸기. ③ 고친 남의 앱이나 풀어낸 코드를 퍼뜨리기.
- 원본은 그대로 두고 새 임시 폴더의 사본으로 작업해요. 답을 쓰기 전에 임시 폴더를 지워요(결과로 줄 파일만 남겨요). 찾은 키·토큰·개인 정보는 값 대신 위치만 적어요.
- 에뮬레이터·IDA·JADX·JEB는 다른 세션이 쓰고 있을 수 있어요. 내가 켠 것만 끄고, 에뮬레이터를 켜기 전에 남은 메모리(`top -l 1 -n 0 | grep PhysMem`)가 3GB 이상인지 봐요.

## 순서

1. **정체 파악.** `file`로 형식을 보고 아래로 가요. 형식·CPU·보호 여부를 말할 수 있으면 끝이에요.
   - **분할 묶음**(`.apks`·`.xapk`, 때로는 `.apk`): `unzip -l`에 `base.apk`·`split_config.*.apk`가 보이면 임시 폴더에 풀어요. 코드·`assets/`는 `base.apk`에서, `.so`는 `split_config.arm64_v8a.apk`에서 봐요(합치기는 설치·수정할 때만).
   - APK: `apkid 파일.apk` + `unzip -l`로 `lib/`·`assets/` 목록. APKiD의 "DexGuard"는 자주 틀려요(보호가 없는 오픈소스 앱에도 그렇게 나왔어요). 라이브러리 이름과 실제로 코드가 읽히는지로 판단해요. `com.pairip.*`은 Google Play 보호예요: `libpairipcore.so`가 있으면 코드 가상화까지, 없고 `LicenseClient`만 있으면 라이선스 검사만이에요.
   - 프레임워크·언어: Flutter(`libflutter.so`), Unity(`libil2cpp.so`·`Assembly-CSharp.dll`), React Native(`index.android.bundle`), Electron(`app.asar`), 웹 JavaScript, Go·Rust·.NET이면 실제 코드가 다른 곳에 있어요 → [references/frameworks.md](references/frameworks.md) (Unity는 `scripts/il2cpp_ida_apply.py`(최신 Unity는 `cpp2il_ida_apply.py`), Flutter는 `scripts/blutter_ida_apply.py`로 IDA에 함수 이름을 창 없이 입혀요. 메타데이터가 암호화돼 있으면 `scripts/il2cpp_meta_dump.py`로 실행 중인 앱 메모리에서 꺼내요)
   - 펌웨어·모르는 파일: `binwalk 파일`(풀기 `-e`는 임시 폴더에서), 구조는 `imhex` MCP `run_pattern`(`select`는 패턴 이름부터 써요: DEX 매직은 `pattern="dex"`, `select="dex.header.magic"`).
2. **코드 읽기(정적).** 아래 표에서 골라요. 질문에 답할 클래스·함수·주소를 짚으면 끝이에요.
3. **실행해서 보기(동적).** 코드만으로 값이 안 나올 때만 해요 → [references/frida.md](references/frida.md)
4. **고쳐서 다시 빌드.** 수정 요청이 있을 때만 해요 → [references/repack.md](references/repack.md)

| 대상 | 먼저 | 막히면 |
|---|---|---|
| APK의 Java·Kotlin | JEB Pro | JADX로 교차 확인(JEB를 못 쓰면 JADX로 진행), `.jar`·`.class`는 `vineflower 파일 출력폴더` |
| 리소스·smali | `apktool` MCP | `aapt2 dump`, `dexdump` |
| Flutter·Unity·React Native·Electron·웹·Go·Rust·.NET | [references/frameworks.md](references/frameworks.md)의 전용 명령 | IDA로 네이티브 부분 확인 |
| `.so`·dylib·ELF·PE·펌웨어 | IDA | 묻지 말고 Ghidra → [references/ghidra.md](references/ghidra.md) |
| 두 버전 비교 | Java는 JADX로 각각, 바이너리는 `radiff2 -s a b` | IDA로 바뀐 함수 비교 |
| 네트워크 | 저장된 pcap은 `tshark -r`, HTTPS는 `mitmdump` | Frida로 보내기 직전 값 확인 |

## 답 쓰기

결론을 먼저 쓰고, 그 아래에 근거를 이 모양으로 적어요. 간단한 질문이면 주장 한두 줄이면 돼요.

- **대상**: 파일 이름, 버전(있으면), 원본의 SHA-256(`shasum -a 256`). 묶음에서 꺼낸 파일이면 안쪽 경로도 적어요. 두 버전 비교면 둘 다 적어요.
- **주장마다 표시 하나와 위치**:
  - **확인함**: 코드나 실행 결과에서 직접 봤어요. 위치(클래스·메서드, 함수 이름과 주소, 파일 안 경로와 오프셋)와 도구를 적어요. 실행해서 본 값이면 "실행 중 확인"이라고 적어요.
  - **추정**: 본 것에서 미루어 짐작했어요. 무엇을 보고 그렇게 생각했는지 적어요. 이름·문자열만 보고 동작을 말하면 추정이에요.
  - **모름**: 못 봤거나 못 풀었어요. 이유와 확인할 방법을 적어요. 검색에서 안 나온 것은 "없음"이 아니라 어디까지 찾았는지 적어요.
- 주소는 도구마다 기준이 달라요. IDA·Ghidra 주소면 어느 도구의 주소인지 적어요.

## 도구 켜기

IDA·JEB·JADX는 **처음 쓰기 전에 그 도구의 참고 문서를 읽어요.** 켜는 법과 끄는 법, 사용자 창을 지키는 법이 거기 있어요.

| 도구 | 창 없이(기본) | GUI | MCP 포트 | 참고 |
|---|---|---|---|---|
| IDA `ida-pro-mcp` | `idb_open` | IDA 창 플러그인 + `mode="prefer_gui"` | GUI만 13337 | [references/ida.md](references/ida.md) |
| JEB `jeb` / `jeb-gui` | `scripts/jeb_mcp.sh start` | `JEB.app`(MCP는 File 메뉴) | 8425. 헤드리스가 떠 있을 때 켠 GUI는 8426(`jeb-gui`, 안 켰으면 연결 실패가 정상) | [references/jeb.md](references/jeb.md) |
| JADX `jadx-mcp-server` | `scripts/jadx_mcp.sh start 파일` | `scripts/jadx_mcp.sh start-gui 파일` | 둘 다 8650(제어 8652는 헤드리스만) | [references/jadx.md](references/jadx.md) |
| Ghidra | `scripts/ghidra_ask.py`(호출마다 켜고 꺼요) | 안 써요 | 없음 | [references/ghidra.md](references/ghidra.md) |

- **apktool** (`apktool-mcp-server`): 작업 폴더는 등록할 때 준 `--workspace`. 빌드할 때 `output_apk`를 꼭 지정해요.
- **LIEF** (ELF·Mach-O·PE 수정): `uv run --with lief python -I 스크립트.py`.
- MCP 도구가 목록에 안 보이면 Claude Code에서는 ToolSearch로 찾고, 등록되지 않았으면 명령줄 도구로 진행해요. Ghidra MCP와 ImHex 내장 MCP는 등록하지 않는 편이 나아요(도구 목록이 토큰을 많이 쓰고, ImHex 내장 MCP는 앱이 죽을 수 있어요).
