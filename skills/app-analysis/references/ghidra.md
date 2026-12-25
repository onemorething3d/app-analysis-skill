# Ghidra (IDA가 막힐 때)

쓰는 때: `idb_open`이 실패할 때, IDA가 그 CPU·형식을 디컴파일하지 못할 때, 의사코드가 이상하거나 중요한 결론을 교차 확인할 때. 답에 "Ghidra로 했다"고 한 줄 적어요. 창은 안 켜도 돼요.

```bash
G=$S/ghidra_ask.py
$G 파일 tools                                     # 도구 이름·인자 목록
$G 파일 get_program_info -- list_functions filter=login limit=30
$G 파일 decompile_function name=함수이름
$G 파일 decompile_function_by_address address=00109fcc -- get_xrefs_to address=00109fcc
```

- 켤 때마다 몇 초가 들어요. 물을 게 여러 개면 `--`로 이어서 한 번에 보내요.
- 처음 여는 파일은 자동 분석을 해요(66KB `.so` 약 13초, 다음부터 약 4초). 수 MB가 넘으면 `run_in_background`로 돌려요.
- 답은 호출마다 12,000자에서 잘려요. `filter`·`limit`·`offset`으로 먼저 좁히고, 그래도 모자라면 `--max-chars`를 늘려요.
- 분석 결과는 `~/tools/ghidra-mcp/projects`에 저장돼요. 프로젝트가 잠기니 같은 파일은 한 번에 하나만 열어요.
- 오류는 `~/Library/Logs/ghidra-ask.log`.
- `list_functions limit=5`가 `items: [{name, address}…]`, `total`, `has_more`로 나와요.
