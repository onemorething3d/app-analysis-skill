# 고쳐서 다시 빌드·서명

```bash
java -jar ~/tools/apkeditor/APKEditor.jar m -i split폴더 -o 합친.apk   # split APK일 때만
apktool d -q 앱.apk -o x                    # x/ 안의 smali·리소스를 고쳐요
apktool b -q x -o u.apk
zipalign -P 16 4 u.apk al.apk
apksigner sign --ks ~/.android/debug.keystore --ks-pass pass:android --out 결과.apk al.apk
apksigner verify -v 결과.apk
```

- apktool 3은 명령(`d`·`b`)이 옵션보다 앞에 와요. `--use-aapt2`는 없어졌어요.
- 서명 뒤에 고치면 서명이 깨지니 `zipalign` → `apksigner` 순서로 해요.
- 끝난 기준: 서명 검증 통과, 고친 내용이 결과 APK 안에 있음(`unzip -l`·`dexdump`·`aapt2 dump`), `frida_lab`에서 앱이 꺼지지 않고 켜짐. 고친 앱이 꺼지면 **수정 없이 재조립만 한 APK**와 비교해서 원인을 가려요.
- 서명이 바뀌니 원래 앱을 지워야 깔리고 앱 데이터도 지워져요. 지워도 되는 기기가 아니면 frida.md의 읽기 전용 에뮬레이터에서 해요.
- 사용자의 앱을 배포용으로 빌드할 때는 debug 키 대신 그 프로젝트의 서명 키와 규칙을 따라요.

## Frida gadget 넣기 (루팅 안 된 기기용)

```bash
$S/gadget_patch.py 원본.apk 새이름.apk   # 클래스 지정은 --cls a.b.C
```

- arm64 APK 하나만 받아요. split은 먼저 합쳐요.
- `objection patchapk` 대신 이 스크립트를 써요. objection 1.12.5는 앱의 초기화 코드(`<clinit>`)를 없애서 앱이 켜지다 꺼지고, 빌드가 실패해도 성공이라고 나올 때가 있어요.
- 앱을 켜면 gadget이 연결을 기다리며 멈춰 있어요(정상). `frida -D <serial> -n Gadget -l 훅.js`나 `objection -S <serial> -n Gadget start`로 붙으면 이어서 켜져요. 대상 이름은 패키지 이름이 아니라 `Gadget`이에요.
- `frida-server`와 같은 포트(27042)를 쓰니 같은 기기에서는 먼저 `frida-android stop`을 해요.
- 서명 검사나 무결성 검사가 있는 앱은 재서명만으로도 꺼질 수 있어요. 재조립만 한 APK와 먼저 비교해요.
