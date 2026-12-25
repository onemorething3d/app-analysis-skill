#!/usr/bin/env python3
"""Generate the two README architecture diagrams beside this script."""

import base64
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from make_flow import THEMES, arrow_down, render as flow_svg


ICONS = Path(__file__).resolve().parent / "icons"


def icon(tool, name):
    """Official tool icon as a data URI (an SVG shown through <img> cannot load other files)."""
    for file in (f"{tool.lower()}-{name}.png", f"{tool.lower()}.svg", f"{tool.lower()}.png"):
        path = ICONS / file
        if path.is_file():
            kind = "svg+xml" if path.suffix == ".svg" else "png"
            return f"data:image/{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"
    raise FileNotFoundError(tool)


def render(theme, name):
    # Keep the typography identical to the approved flowchart.
    style = flow_svg(theme).split("<style>")[1].split("</style>")[0]
    layers = [
        ("에이전트", 190, [
            (172, 192, "Claude Code", ("claude",)),
            (400, 192, "Codex CLI", ("codex",)),
            (628, 192, "Antigravity CLI", ("antigravity",)),
        ]),
        ("app-analysis 스킬", 184, [
            (229, 306, "SKILL.md", "절차와 규칙"),
            (571, 306, "references", "도구별 안내"),
        ]),
        ("분석 도구", 218, [
            (286, 420, "MCP 서버로 실행", ["JADX", "JEB Pro", "IDA Pro", "Frida", "ImHex", "apktool"]),
            (628, 192, "스크립트로 실행", ["Ghidra", "IDA"]),
        ]),
    ]
    height = 80 + sum(h for _, h, _ in layers) + 48 * (len(layers) - 1)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="{height}" viewBox="0 0 800 {height}" role="img" aria-labelledby="arch-title arch-desc">',
        '<title id="arch-title">app-analysis 스킬 구조</title>',
        '<desc id="arch-desc">에이전트에서 app-analysis 스킬과 MCP 서버나 스크립트로 실행하는 분석 도구로 이어지는 구조</desc>',
        f'<style>{style}</style>',
        f'<rect width="800" height="{height}" rx="16" fill="{theme["background"]}"/>',
    ]
    y = 40
    for index, (title, h, columns) in enumerate(layers):
        if index:
            parts.append(arrow_down(y - 40, y - 8).replace("var(--key)", theme["key"]))
        border = theme["key" if title == "app-analysis 스킬" else "border"]
        parts.extend([
            f'<rect x="40" y="{y}" width="720" height="{h}" rx="14" fill="{theme["box"]}" stroke="{border}" stroke-width="2"/>',
            f'<text x="64" y="{y+45}" class="heading">{title}</text>',
        ])
        for x, width, label, detail in columns:
            if isinstance(detail, tuple):
                parts.append(f'<image x="{x-28}" y="{y+68}" width="56" height="56" href="{icon(detail[0], name)}"/>')
                parts.append(f'<text x="{x}" y="{y+158}" class="heading" text-anchor="middle">{label}</text>')
                continue
            parts.append(f'<text x="{x}" y="{y+96}" class="heading" text-anchor="middle">{label}</text>')
            if detail:
                parts.append(f'<path d="M{x-width//2} {y+115} h{width}" stroke="{theme["border"]}" stroke-width="1"/>')
                if isinstance(detail, list):
                    for i, tool in enumerate(detail):
                        cx = x + 70 * (i - (len(detail) - 1) / 2)
                        parts.append(f'<image x="{cx-18}" y="{y+131}" width="36" height="36" href="{icon(tool.removesuffix(" Pro"), name)}"/>')
                        parts.append(f'<text x="{cx}" y="{y+190}" class="label" text-anchor="middle">{tool}</text>')
                else:
                    parts.append(f'<text x="{x}" y="{y+149}" class="body" text-anchor="middle">{detail}</text>')
        y += h + 48
    return "\n".join(parts + ["</svg>", ""])


if __name__ == "__main__":
    for name, theme in THEMES.items():
        (Path(__file__).resolve().parents[1] / "images" / f"arch-{name}.svg").write_text(render(theme, name), encoding="utf-8")
