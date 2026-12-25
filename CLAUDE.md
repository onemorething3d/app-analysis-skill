# app-analysis-skill — 작업 규칙

- 공개용 저장소예요. 커밋 전에 개인 경로(`/Users/…`), 이메일, 내부 주소, 키, 분석한 앱에서 나온 값이 없는지 `rg`로 확인해요.
- 남의 바이너리(APK, `.so`, `.jar`, frida-server)는 넣지 않고 `setup.md`에서 링크로 안내해요.
- 스크립트를 고치면 그 스크립트를 작은 샘플로 돌려 보고, `claude plugin validate .`가 통과해야 커밋해요.
- 사용자에게 보이는 변경은 `.claude-plugin/plugin.json`의 `version`을 올려요.

## Git · 워크트리

- 기본 브랜치 `main`은 항상 설치해서 쓸 수 있는 상태로 두고 `origin`과 맞춰요.
- 새 기능·여러 파일 수정·실험만 워크트리에서 하고, 확인되면 바로 `main`에 합치고 push한 뒤 워크트리를 지워요. 작은 수정은 `main`에서 해요.
