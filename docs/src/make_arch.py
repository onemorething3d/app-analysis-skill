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
        ("에이전트", 130, [
            (172, 192, "Claude Code", ""),
            (400, 192, "Codex CLI", ""),
            (628, 192, "Antigravity CLI", ""),
        ]),
        ("app-analysis 스킬", 184, [
            (229, 306, "SKILL.md", "절차와 규칙"),
            (571, 306, "references", "도구별 안내"),
        ]),
        ("실행 통로", 218, [
            (286, 420, "MCP 서버", ["JADX", "JEB", "IDA", "Frida", "ImHex", "apktool"]),
            (628, 192, "scripts", ["Ghidra", "IDA"]),
        ]),
        ("분석 도구", 190, []),
    ]
    height = 80 + sum(h for _, h, _ in layers) + 48 * (len(layers) - 1)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="{height}" viewBox="0 0 800 {height}" role="img" aria-labelledby="arch-title arch-desc">',
        '<title id="arch-title">app-analysis 스킬 구조</title>',
        '<desc id="arch-desc">에이전트에서 app-analysis 스킬과 실행 통로를 거쳐 분석 도구로 이어지는 구조</desc>',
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
            parts.append(f'<text x="{x}" y="{y+96}" class="heading" text-anchor="middle">{label}</text>')
            if detail:
                parts.append(f'<path d="M{x-width//2} {y+115} h{width}" stroke="{theme["border"]}" stroke-width="1"/>')
                if isinstance(detail, list):
                    for i, tool in enumerate(detail):
                        cx = x + 70 * (i - (len(detail) - 1) / 2)
                        parts.append(f'<image x="{cx-18}" y="{y+131}" width="36" height="36" href="{icon(tool, name)}"/>')
                        parts.append(f'<text x="{cx}" y="{y+190}" class="label" text-anchor="middle">{tool}</text>')
                else:
                    parts.append(f'<text x="{x}" y="{y+149}" class="body" text-anchor="middle">{detail}</text>')
        if not columns:
            for i, tool in enumerate(["JADX", "JEB", "IDA", "Ghidra", "Frida", "ImHex", "apktool"]):
                x = 106 + 98 * i
                parts.append(f'<image x="{x-26}" y="{y+72}" width="52" height="52" href="{icon(tool, name)}"/>')
                parts.append(f'<text x="{x}" y="{y+157}" class="tool" text-anchor="middle">{tool}</text>')
        y += h + 48
    return "\n".join(parts + ["</svg>", ""])


if __name__ == "__main__":
    for name, theme in THEMES.items():
        (Path(__file__).resolve().parents[1] / "images" / f"arch-{name}.svg").write_text(render(theme, name), encoding="utf-8")
