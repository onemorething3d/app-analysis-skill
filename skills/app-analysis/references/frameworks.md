# 프레임워크·언어별로 푸는 법

아래 명령은 Apple Silicon 맥에서 샘플로 확인했어요(2026-12). 확인 못 한 것은 그 자리에 적었어요. `$W`는 새 임시 폴더예요.

## Flutter (`libapp.so`, `libflutter.so`)

```bash
unzip -qjo 앱.apk 'lib/arm64-v8a/libapp.so' 'lib/arm64-v8a/libflutter.so' -d $W/lib
blutter $W/lib $W/out        # arm64 안드로이드만
```

- 처음 보는 Dart 버전은 Dart를 받아 빌드하느라 1분쯤 걸려요. `run_in_background`로 돌려요. 다음부터는 약 10초예요.
- 앱 코드는 `$W/out/asm/<앱 패키지>/`. 나머지 폴더는 라이브러리예요. 함수 이름과 호출이 달린 어셈블리라서 Dart 소스처럼 읽히지는 않아요. 문자열·객체는 `pp.txt`·`objs.txt`, Frida 훅 틀은 `blutter_frida.js`.
- `Analysis error` 줄은 함수 몇 개를 못 푼 거예요. 끝까지 돌았으면 결과를 써요.
- 새 Dart라서 빌드가 실패하면 `git -C ~/tools/blutter pull` 뒤 다시 해요.
- **IDA에 이름 입히기**(LocalSend 1.19.1 arm64, Dart 3.11.5, `libapp.so` 15MB로 확인): `blutter`는 Dart 3.11.5를 5초에 풀어요(`Analysis error` 511줄은 정상). 이어서 창 없이 IDA에 이름을 입혀요.

```bash
cp $W/lib/libapp.so $W/ida/ && $S/blutter_ida_apply.py $W/ida/libapp.so $W/out   # run_in_background, 약 2분
# 끝나면: idb_open(input_path="$W/ida/libapp.so", run_auto_analysis=false)  → 6초에 열려요
```

  - 결과: 함수 67,675개 중 59,395개에 이름이 붙어요(`localsend_app$config$init_::preInit_b61ea4`처럼 `패키지$파일::함수_주소`). `list_funcs`에 `filter="*localsend_app*"`처럼 줘요. `main`을 디컴파일하면 `preInit → runApp` 흐름이 이름으로 읽히지만 Dart 레지스터 규칙(`THR`=x26, `PP`=x27) 때문에 `*(v7 + 72)` 같은 식이 섞여요. 앱 로직은 `$W/out/asm/<패키지>/*.dart`(주석 달린 어셈블리)가 더 읽기 쉬워서 그쪽을 먼저 봐요.
  - blutter가 만든 `ida_script/addNames.py`는 IDA 9.4에서 `import ida_struct`에서 멈춰요(그 모듈이 없어졌어요). `blutter_ida_apply.py`는 이름 부분만 실행하고 `ida_dart_struct.h` 타입(`DartThread`, `DartObjectPool`)은 따로 불러와요. 구조체 멤버 주석과 `op_stroff` 표시는 빠져요.

## Unity

- **IL2CPP** (`libil2cpp.so` + `global-metadata.dat`): 이름과 구조는 돌아오고, 함수 내용은 기계어예요.

```bash
cpp2il --game-path 앱.apk --output-as dll_empty --output-to $W/dll      # 클래스·함수 목록
cpp2il --force-binary-path libil2cpp.so --force-metadata-path global-metadata.dat --force-unity-version 2022.3.35 --output-as diffable-cs --output-to $W/cs   # APK째로 안 될 때
ilspycmd -t 네임스페이스.클래스 $W/dll/이름.dll
```

  `cpp2il`은 APK를 그대로 받아요(21MB 앱에서 3초, 32비트 armeabi-v7a도 됨). `ilspycmd -l c 파일.dll`로 클래스 목록, `ilspycmd -t 네임스페이스.클래스 파일.dll`로 구조(필드·프로퍼티)가 나와요. 함수 본문은 비어 있어요. 함수 내용은 `libil2cpp.so`를 IDA로 열어 봐요. 그냥 열면 게임 함수는 이름이 없고(`sub_…`) `il2cpp_*` 내보내기만 이름이 있어요(15MB·함수 5만 개에 `idb_open` 약 2분 반). 이름을 입히려면 Il2CppDumper → IDA 순서로 해요(ShootAR로 확인, 메타데이터 v24·armeabi-v7a):

```bash
unzip -qjo 앱.apk 'lib/armeabi-v7a/libil2cpp.so' 'assets/bin/Data/Managed/Metadata/global-metadata.dat' -d $W/in
mkdir -p $W/out   # 폴더가 없으면 결과가 Il2CppDumper 설치 폴더에 저장돼요
DOTNET_ROLL_FORWARD=Major dotnet ~/tools/il2cppdumper/Il2CppDumper.dll $W/in/libil2cpp.so $W/in/global-metadata.dat $W/out </dev/null   # 2초. script.json·il2cpp.h·dump.cs
$S/il2cpp_ida_apply.py $W/in/libil2cpp.so $W/out/script.json $W/out/il2cpp.h   # run_in_background, 약 3분
# 끝나면: idb_open(input_path="$W/in/libil2cpp.so", run_auto_analysis=false)  → 5초에 열려요
```

  - 결과: 이름 있는 함수가 2,241개에서 34,662개로 늘었고, `list_funcs`에 `filter="*Bullet*"`처럼 주면 `ShootAR.Bullet$$OnTriggerEnter`가 나와요. 디컴파일하면 `GetComponent<Enemy>()` 확인 → `Destroy(gameObject)`처럼 읽혀요. 매개변수·구조체 타입(`ShootAR_Bullet_o*`)도 붙어요.
  - `il2cpp_ida_apply.py`는 IDA 창 없이(`idalib`) Il2CppDumper의 `ida_with_struct_py3.py`를 돌려요(헤더 인자를 빼면 이름만 입혀요). `.i64`가 `.so` 옆에 생기니 임시 폴더에서 해요. `~/.idapro/plugins`의 `pci_plugin`이 `PySide6 can only be used from the GUI version` 오류를 찍는데 무시해도 돼요.
  - `apply_type failed`가 몇 줄(2,4만 개 중 2개) 나와도 정상이에요. 제네릭 이름이 `GetComponent_GUILayer_`처럼 어색하게 나오는 건 Il2CppDumper 이름 규칙이에요.
  - **arm64·메타데이터 v31도 돼요**(Sandwired v1.2.0, 33MB `libil2cpp.so`): Il2CppDumper 4초, `cpp2il` APK째 3초(DLL 32개), IDA 분석 291초(전체 약 5분 반) 뒤 이름 적용 33초. 함수 108,514개 중 82,661개에 이름이 붙었고 `apply_type failed`는 71줄(`AndroidJNIHelper` 제네릭)이에요. 저장한 `.i64`(640MB)는 `run_auto_analysis=false`로 14초에 열려요. `filter`에 `*UnityMain*`처럼 `*`를 앞에 붙여요(이름이 `DLS.Game.UnityMain$$Update`처럼 네임스페이스로 시작해요). 디컴파일하면 `DLS_Game_UnityMain_o *this`와 필드 이름이 붙어 읽혀요. Il2CppDumper가 `WARNING: find JNI_OnLoad / ERROR: This file may be protected`를 찍어도 `CodeRegistration`을 찾고 `Done!`이 나오면 정상이에요.
  - **메타데이터 v107(Unity 6.x)은 `cpp2il` 개발판으로 풀어요**(샘플 게임, arm64, 64MB `libil2cpp.so`). 정식 릴리스는 안 돼요: Il2CppDumper 6.7.46은 `not a supported version[107]`, `cpp2il` pre-release.21은 `We support 23-106, got 107`. 소스(`development` 브랜치)는 23~112를 지원해서 `dotnet publish Cpp2IL/Cpp2IL.csproj -c Release -f net10.0 -o 출력폴더`로 25초에 빌드했고(.NET 10 SDK), `~/tools/cpp2il-dev/Cpp2IL`(커밋 5dceb92, `BUILD.txt`)에 둬요. 새 버전이 필요하면 `git clone --depth 1 -b development https://github.com/SamboyCoding/Cpp2IL` 뒤 같은 명령으로 다시 빌드해요. 쓸 때는 `</dev/null`을 붙이고, 현재 폴더에 `Plugins`가 있으면 읽으니 빈 폴더에서 해요.

```bash
~/tools/cpp2il-dev/Cpp2IL --game-path 앱.apk --output-as dll_empty --output-to $W/dll </dev/null      # 3초, DLL 70개. ilspycmd -l c $W/dll/Assembly-CSharp.dll 로 클래스 목록
~/tools/cpp2il-dev/Cpp2IL --game-path 앱.apk --output-as isil --output-to $W/isil </dev/null          # 14초. 메서드마다 시작 주소와 어셈블리가 들어 있어요
unzip -qjo 앱.apk lib/arm64-v8a/libil2cpp.so -d $W/ida
$S/cpp2il_ida_apply.py $W/ida/libil2cpp.so $W/isil   # run_in_background. 분석 441초 + 이름 적용 약 10초
```

    - Il2CppDumper가 못 읽는 버전은 `script.json`이 없어서 `cpp2il_ida_apply.py`가 ISIL 덤프의 `Type:`·`Method:`·첫 주소로 이름을 입혀요(`WaveManager::Awake_1c6ce08`). IDA가 이웃 메서드를 한 함수로 합쳐 놓는 경우가 많아서(13,674곳) 메서드 시작마다 함수를 쪼개고 나서 이름을 붙여요. 결과: 함수 211,822개 중 69,935개에 이름이 붙었어요.
    - 이름만 붙고 구조체·필드 타입은 없어요(`a1 + 88` 같은 식이 남아요). 필드 이름과 오프셋은 `--output-as diffable-cs`의 `// Field offset: 0x20` 주석으로 찾아요. 그래도 `WaveManager::CanCallNextWave`처럼 호출 관계와 메서드 이름은 읽혀요.
  - **암호화된 메타데이터**: 첫 4바이트가 `af1bb1fa`가 아니면(`xxd -l 8`) 암호화·변조된 거예요. 암호화된 샘플로는 시험하지 못했어요.
    - 먼저 메모리에서 꺼내요: `scripts/il2cpp_meta_dump.py 패키지 출력.dat`(에뮬레이터 `frida_lab`, [frida.md](frida.md)). 암호화 안 된 앱에서는 APK 안 파일과 똑같이 나왔어요. 꺼낸 파일을 그대로 Il2CppDumper에 넣어요. `libil2cpp.so`도 암호화돼 있으면 ELF를 따로 꺼내야 해요.
    - 안 되면(Frida 탐지로 앱이 죽거나 복호화 사본이 메모리에 없음) 정적으로: `libil2cpp.so`에서 문자열 `global-metadata.dat`의 참조를 따라 로더와 복호화 함수를 읽어요. 사례: https://imconfident11.github.io/2025/11/03/just (XOR류 + ELF 헤더 암호화, Frida로 복호화 함수를 불러 풀어요).
    - 다른 도구(시험 안 함): Il2CppInspector(Redux), 루팅 기기의 Zygisk-Il2CppDumper.
- **Mono** (`assets/bin/Data/Managed/*.dll`, 게임 코드는 `Assembly-CSharp.dll`이나 프로젝트별 이름의 DLL): 아래 .NET처럼 풀면 함수 본문까지 거의 원본 C#이 나와요(UltraStar Play의 `Common.dll`로 확인). `libmono*.so`가 있으면 Mono예요.

## React Native (`assets/index.android.bundle`)

- 첫 4바이트가 `c61fbc03`이면 Hermes예요: `hbc-decompiler 번들 $W/out.js`(7MB에 13~20초, 결과 55MB). 자세한 명령 단위는 `hbc-disassembler`. `references unknown register` 경고는 무시해요.
- 결과는 레지스터 코드(`r2 = r1[r0]`)라 통째로 읽지 않아요. `rg -n "Original name: .*찾는이름"`이나 로그·API 문자열로 줄을 찾고, `sed -n`으로 그 함수만 봐요. 상수 값은 몇 줄 위 `rN = …`에 있어요.
- 글자로 읽히면 일반 JavaScript예요. 아래 "압축된 JavaScript"처럼 봐요.
- 화면·통신은 번들에, 기기 기능은 Java의 네이티브 모듈에 있어요. `NativeModules` 이름으로 JADX 결과와 이어 봐요.

## Electron (`*.app/Contents/Resources/app.asar`)

```bash
asar extract "/Applications/앱.app/Contents/Resources/app.asar" $W/x
jq '{name,version,main}' $W/x/package.json
rg -uu -l --glob '!node_modules' 'exposeInMainWorld' $W/x                        # 화면 ↔ 본체 통로
rg -uu -o --no-filename --glob '!node_modules' '"[a-z]+:[a-z0-9:-]+"' $W/x | sort -u   # IPC 이름
```

- `rg -uu`로 찾아요. 코드가 `.webpack/` 같은 숨김 폴더에 있어서 그냥 `rg`는 놓쳐요.
- 네이티브 부분은 `app.asar.unpacked/`의 `.node` → IDA.
- 순서: 화면 글자나 IPC 이름 → `ipcMain` 처리 부분 → 그 안의 요청·네이티브 호출.

## 웹사이트·압축된 JavaScript

- 파일은 `curl -sL`로 받고, 로그인이나 실제 동작이 필요하면 `ego-browser`를 써요.
- 끝에 `sourceMappingURL`이 있으면 `.map`을 받아 `jq -r '.sources[]'`로 목록을, `.sourcesContent[]`로 원본을 꺼내요.
- 큰 파일은 통째로 읽지 말고 잘라 봐요: `rg -o '.{0,200}찾는말.{0,200}' 파일 | head`. 넓게 볼 때만 `npx -y prettier --parser babel 파일 > $W/p.js`.
- WebAssembly는 `wasm-objdump -x 파일`로 함수·내보내기를, `wasm2wat 파일`로 코드를 봐요.

## Go·Rust·.NET

- **Go**: `go version -m 파일`로 버전·라이브러리·빌드 옵션이 한 번에 나와요. 코드는 IDA로 봐요(Go 플러그인 있음).
- **Rust**: `cargo-audit audit bin 파일`. "No dependency information"이면(흔해요) `strings -a 파일 | rg -o '[a-z0-9_-]+-[0-9]+\.[0-9]+\.[0-9]+/src' | sort -u`로 라이브러리와 버전을 찾아요.
- **.NET** (`file`에 Mono/.Net): `ilspycmd 파일.dll`, 프로젝트째는 `ilspycmd -p -o $W/cs 파일.dll`. `[DllImport`로 네이티브 호출을 찾아요. NativeAOT는 IDA로 봐요.
