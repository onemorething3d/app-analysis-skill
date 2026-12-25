#!/usr/bin/env python3
"""Render the 1280 × 640 sharing preview with librsvg."""

import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from make_flow import THEMES, arrow_down


def render():
    palette = THEMES["dark"]
    arrow = arrow_down(284, 348).replace("var(--key)", palette["key"])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="640" viewBox="0 0 1280 640" role="img" aria-labelledby="social-title social-desc">
<title id="social-title">app-analysis</title>
<desc id="social-desc">앱·바이너리 분석 에이전트 스킬. sub_AF5A10에 Bullet::OnTriggerEnter라는 이름이 붙는다.</desc>
<style>
  text {{ font-family: Pretendard, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif; fill: {palette["text"]}; }}
  .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
  .muted {{ fill: {palette["muted"]}; }}
  .key {{ fill: {palette["key"]}; }}
</style>
<rect width="1280" height="640" fill="{palette["background"]}"/>
<text x="68" y="303" class="mono" font-size="88" font-weight="700">app-analysis</text>
<text x="72" y="384" font-size="36">앱·바이너리 분석 에이전트 스킬</text>
<text x="72" y="559" class="muted" font-size="26">Claude Code · Codex · Antigravity</text>
<g text-anchor="middle" transform="translate(574 0)">
<text x="400" y="252" class="mono muted" font-size="32">sub_AF5A10</text>
{arrow}
<text x="400" y="402" class="mono key" font-size="32">Bullet::OnTriggerEnter</text>
</g>
</svg>
"""


if __name__ == "__main__":
    svg = Path(__file__).resolve().parents[1] / "images" / "social.svg"
    svg.write_text(render(), encoding="utf-8")
    subprocess.run(["rsvg-convert", "-o", svg.with_suffix(".png"), svg], check=True)
