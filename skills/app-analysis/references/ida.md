# IDA 9.4 (`ida-pro-mcp`)

- 기본은 창 없는 idalib(`/opt/homebrew/bin/idalib-mcp`, 포트 없음). `idb_open(input_path)` → 받은 `session_id`를 다른 도구의 `database`로 넘겨요 → 끝나면 `idb_close`(바꾼 게 없으면 `save=false`). 동시에 2개까지 열려요.
- 도구가 안 보이면 ToolSearch로 `idb_open`, `list_funcs`, `decompile`, `idb_close`를 먼저 불러와요.
- 사용자가 IDA 창에 열어 둔 파일은 `mode="prefer_gui"`(창 플러그인 13337, `~/.idapro/mcp/instances/`에 등록돼요).
- `.i64`가 파일 옆에 생기니 사본을 임시 폴더에서 열고 끝나면 지워요(15MB `.so` → 330MB, 33MB → 640MB).
- 처음 여는 큰 파일은 자동 분석이 몇 분 걸려요(15MB 약 2분 반, 33MB 약 5분, 64MB 약 7분 반). 분석과 이름 입히기가 길면 MCP로 열지 말고 `idapro.open_database(경로, True)`를 쓰는 파이썬을 `run_in_background`로 돌려요(`scripts/*_ida_apply.py`가 그 예). 저장된 `.i64`는 `idb_open(..., run_auto_analysis=false)`로 5~20초에 열려요.
- `list_funcs`의 `filter`는 글롭이라 `*이름*`처럼 앞에도 `*`를 붙여요(`Foo*`는 `ns.Foo$$…`를 못 찾아요).
- `pci_plugin`의 `PySide6 can only be used from the GUI version` 오류는 결과에 영향이 없어요.
- IDA 9.4에는 `ida_struct` 모듈이 없어서 그걸 쓰는 옛 스크립트는 import에서 멈춰요. 파일 선택창(`ask_file`)을 쓰는 스크립트는 경로로 바꿔서 돌려요.
