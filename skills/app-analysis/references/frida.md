# Frida (실행 중인 값 보기)

먼저 코드에서 후킹할 클래스·함수를 찾고, 그다음 `frida` MCP로 확인해요. 앱 동작을 바꾸지 않고 값만 출력하는 훅부터 써요.

## Android

```bash
F=$S/frida-android
$F fetch   # 처음 한 번: frida-server·gadget 내려받기
$F boot    # 루트 되는 에뮬레이터 frida_lab(Android 15) 켜기 → emulator-5610
$F start   # frida-server 켜기 (다른 기기는 뒤에 serial)
$F stop; $F off   # 다 쓰면 끄기
```

- 앱 시작부터 잡으려면 `run_script(spawn=true, keep=true)`로 훅을 걸어요(`Activity.onResume` 훅으로 확인). 끝나면 `$F stop`·`$F off`.
- Play 스토어 이미지 에뮬레이터는 루트가 없어서 안 돼요. 분석할 APK를 `frida_lab`에 `adb -s emulator-5610 install`로 깔아요.
- MCP `run_script`에 `device="emulator-5610"`, 앱 시작부터 보려면 `spawn=true`, 계속 걸어 두려면 `keep=true` 뒤 `read_hook`·`stop_hook`.
- Java 훅은 `Java.perform(() => { ... })` 안에 써요. `Java`·`ObjC`·`Swift`는 스크립트에 이름이 나오면 자동으로 들어가요.
- 많이 불리는 함수는 스크립트 안에서 걸러서 출력해요(호출마다 12,000자에서 잘려요).
- 기존 앱·데이터를 건드리면 안 될 때는 임시로 켜요: `~/Library/Android/sdk/emulator/emulator -avd frida_lab -port 5610 -read-only -no-window -no-audio -no-snapshot-save`(변경은 끄면 사라져요). 앱이 밖으로 통신하면 안 되면 비행기 모드도 켜요.
- 루팅 안 된 기기에서는 gadget을 넣은 APK를 만들어요 → [repack.md](repack.md)의 "Frida gadget 넣기".
- 화면이 필요하면 `scrcpy -s <serial> --no-window --no-audio --no-control --time-limit=8 --record=파일.mp4`로 녹화해요. 실제 폰에서는 시험하지 않았어요.

## 맥 앱

- SIP가 켜져 있어서 Apple 앱과 보호된(hardened runtime) 앱에는 못 붙어요. SIP를 끄자고 권하지 않아요.
- 직접 빌드한 프로그램은 돼요. 시간 초과가 나면 관리자 암호 창 때문이에요. 사용자가 `sudo DevToolsSecurity -enable`을 한 번 해야 해요.

## 버전

`frida-server`·gadget·MCP(`scripts/mcp/frida_mcp.py`)·`il2cpp_meta_dump.py`·`objection` 환경의 `frida`는 버전이 같아야 해요(기본 17.32.3). 올릴 때는 두 파이썬 파일 머리의 `frida==`와 환경 변수 `FRIDA_VERSION`을 같이 바꿔요.
