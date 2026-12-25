# JEB Pro (`jeb`, `jeb-gui`)

## 켜고 끄기

- `scripts/jeb_mcp.sh start`: 창 없는 헤드리스(8425), 1~2초. "already on"이면 다른 세션이나 사용자가 켠 서버예요. 쓰되 끄지 않아요.
- 프로젝트는 하나만 열려요. `get_project_information`이 빈 상태일 때만 `open_project(사본)`. 다른 프로젝트가 열려 있으면 남의 것이니 그대로 두고 JADX로 해요.
- 끝나면 내가 연 것만 `close_project(save_project=false)`, 내가 켠 것만 `scripts/jeb_mcp.sh stop`.
- 프로세스는 `kill`하지 않아요. 헤드리스는 `stop`이 SIGTERM으로 정상 종료하고, GUI를 `kill`하면 설정(테마·창 배치)이 초기화돼요.

## GUI

- 화면이 필요할 때만 `scripts/jeb_mcp.sh start-gui`. 사용자가 연 `JEB.app`은 사용자 몫이라 건드리지 않아요(`stop`도 "left running"으로 둬요).
- 직접 GUI를 정상 종료해야 하면 `keystroke "q" using command down`(메뉴 클릭은 가끔 안 먹어요).

## 전체를 뽑아 `rg`로 읽기

`run_script(scripts/JebExport.py의 절대 경로, ["출력폴더", "서명 정규식 또는 빈칸", "제한 초"])`. 정규식 예: `Lcom/abc/.*`. 2,500~3,000개 클래스에 약 45초예요. 결과 요약은 `출력폴더/_export.txt`. 한두 개만 볼 때는 `decompile_code_item`.
