# JADX

## 훑어보기 (MCP 없이)

`jadx --no-res -d 임시폴더/out 파일` 뒤 `rg`로 읽어요(리소스가 필요하면 `--no-res`를 빼요). 작은 앱은 5~10초, dex 10개·클래스 2만 5천 개면 1~2분이라 큰 앱은 `run_in_background`로 돌려요. 끝에 `finished with errors, count: N`이 나와도 일부 메서드만 빠진 거라 결과를 써요. 지역 변수 이름이 읽기 쉬워서 교차 확인에도 좋아요. `Method not decompiled`로 빠진 메서드는 `jadx -m simple --single-class 클래스 --single-class-output 파일.java`로 다시 뽑아요(`goto`가 섞여요). 그래도 안 나오면 JEB로 봐요.

## MCP (`jadx-mcp-server`)

호출 관계·이름 바꾸기·주석·smali가 필요할 때만 써요.

1. `scripts/jadx_mcp.sh start 사본파일`(1~2초). "did NOT open"이면 다른 세션의 서버일 수 있어요. 내가 켠 서버일 때만 `jadx_mcp.sh open 다른파일`, 아니면 `jadx -d`로 해요.
2. 도구 호출. 파일 없이 켠 상태에서는 연결 거부로 답해요(`open` 먼저).
3. 끝나면 내가 켠 것만 `jadx_mcp.sh stop`.

- 헤드리스(`scripts/java/JadxHeadlessMcp.java`)는 jadx-ai-mcp 플러그인 서버를 127.0.0.1에만 창 없이 열어요.
- 이름은 새 이름으로만 바꿀 수 있어요(빈 값은 거절). 되돌리려면 원래 이름으로 다시 바꿔요.
- `fetch_current_class`·`get_selected_text`·`debug_*`는 GUI가 필요해요(헤드리스는 오류 문장으로 답해요).

## GUI

- `jadx_mcp.sh start-gui 파일`(헤드리스를 먼저 꺼요). GUI 플러그인은 8650을 **모든 네트워크 인터페이스에 인증 없이** 여니 꼭 필요할 때만 써요.
- `status`가 `port 8650 is open but not headless`면 사용자의 jadx-gui예요. 그대로 두고, `get_android_manifest`로 원하는 파일인지 확인한 뒤 다르면 사용자에게 물어요.
