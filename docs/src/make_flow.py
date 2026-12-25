#!/usr/bin/env python3
"""Render the vertical analysis flowchart in dark and light SVG themes."""

from pathlib import Path


THEMES = {
    "dark": {
        "key": "#22d3ee",
        "background": "#0f1115",
        "box": "#171b21",
        "border": "#343d47",
        "text": "#f2f5f7",
        "muted": "#b6c0c9",
    },
    "light": {
        "key": "#0891b2",
        "background": "#ffffff",
        "box": "#f7f9fa",
        "border": "#d2dbe0",
        "text": "#1d2830",
        "muted": "#53636d",
    },
}


def arrow_down(top: int, bottom: int, *, dotted: bool = False) -> str:
    dash = ' stroke-dasharray="5 6"' if dotted else ""
    color = "var(--muted)" if dotted else "var(--key)"
    return (
        f'<path d="M400 {top} V{bottom - 9}" fill="none" '
        f'stroke="{color}" stroke-width="2"{dash}/>'
        f'<path d="M395 {bottom - 9} L400 {bottom} L405 {bottom - 9}" '
        f'fill="none" stroke="{color}" stroke-width="2" '
        'stroke-linejoin="round"/>'
    )


def step_heading(x: int, baseline: int, number: int, label: str) -> str:
    return (
        f'<text x="{x}" y="{baseline}" class="heading" text-anchor="middle">'
        f'<tspan class="number">{number}</tspan>'
        f'<tspan dx="12">{label}</tspan></text>'
    )


def render(theme: dict[str, str]) -> str:
    columns = [
        (172, "Java · Kotlin", ["JADX", "JEB"]),
        (400, "프레임워크", ["blutter", "Il2CppDumper", "hermes-dec", "asar"]),
        (628, "네이티브", ["IDA", "Ghidra"]),
    ]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="990" viewBox="0 44 800 990" role="img" aria-labelledby="flow-title flow-desc">',
        '<title id="flow-title">분석 절차</title>',
        '<desc id="flow-desc">파일의 정체를 파악하고 정적 분석을 진행한다. 답을 얻지 못하면 동적 분석을 거친다. 결과를 보고한 뒤 수정 요청이 있을 때 재빌드하고 서명한다.</desc>',
        '<style>',
        '  .heading, .body, .label { font-family: Pretendard, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif; fill: var(--text); }',
        '  .heading { font-size: 22px; font-weight: 700; }',
        '  .body { font-size: 18px; fill: var(--muted); }',
        '  .number { font-size: 26px; fill: var(--key); }',
        '  .label { font-size: 16px; fill: var(--muted); }',
        '  .tool { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 18px; fill: var(--muted); }',
        '</style>',
        '<rect y="44" width="800" height="990" rx="16" fill="var(--background)"/>',
        # All six principal stages use a 48 px vertical gap.
        arrow_down(136, 184),
        arrow_down(272, 320),
        arrow_down(590, 638),
        arrow_down(722, 770),
        arrow_down(858, 906, dotted=True),
        '<rect x="280" y="84" width="240" height="52" rx="26" fill="var(--box)" stroke="var(--border)" stroke-width="2"/>',
        '<text x="400" y="117" class="heading" text-anchor="middle">분석할 파일</text>',
        '<rect x="180" y="184" width="440" height="88" rx="14" fill="var(--box)" stroke="var(--border)" stroke-width="2"/>',
        step_heading(400, 224, 1, "정체 파악"),
        '<text x="400" y="253" class="body" text-anchor="middle">형식 · CPU · 보호 여부</text>',
        '<rect x="40" y="320" width="720" height="270" rx="14" fill="var(--box)" stroke="var(--border)" stroke-width="2"/>',
        '<text x="64" y="365" class="heading"><tspan class="number">2</tspan><tspan dx="12">정적 분석</tspan></text>',
    ]
    for x, label, tools in columns:
        parts.append(f'<text x="{x}" y="416" class="heading" text-anchor="middle">{label}</text>')
        parts.append(f'<path d="M{x - 96} 435 H{x + 96}" stroke="var(--border)" stroke-width="1"/>')
        for index, tool in enumerate(tools):
            parts.append(f'<text x="{x}" y="{469 + 30 * index}" class="tool" text-anchor="middle">{tool}</text>')
    parts.extend([
        '<path d="M298 638 H502 L528 680 L502 722 H298 L272 680 Z" fill="var(--box)" stroke="var(--border)" stroke-width="2" stroke-linejoin="round"/>',
        '<text x="400" y="688" class="heading" text-anchor="middle">답을 얻었는가</text>',
        '<text x="419" y="753" class="label">예</text>',
        '<path d="M528 680 H581" fill="none" stroke="var(--muted)" stroke-width="2"/>',
        '<path d="M581 675 L590 680 L581 685" fill="none" stroke="var(--muted)" stroke-width="2" stroke-linejoin="round"/>',
        '<text x="558" y="668" class="label" text-anchor="middle">아니요</text>',
        '<rect x="590" y="638" width="170" height="84" rx="14" fill="var(--box)" stroke="var(--border)" stroke-width="2"/>',
        step_heading(675, 674, 3, "동적 분석"),
        '<text x="675" y="704" class="body" text-anchor="middle">Frida</text>',
        '<path d="M675 722 V804 Q675 814 665 814 H629" fill="none" stroke="var(--muted)" stroke-width="2"/>',
        '<path d="M629 809 L620 814 L629 819" fill="none" stroke="var(--muted)" stroke-width="2" stroke-linejoin="round"/>',
        '<rect x="180" y="770" width="440" height="88" rx="14" fill="var(--box)" stroke="var(--key)" stroke-width="2"/>',
        '<text x="400" y="810" class="heading" text-anchor="middle">결과 보고</text>',
        '<text x="400" y="839" class="body" text-anchor="middle">근거 위치 · 확인하지 못한 점</text>',
        '<text x="420" y="889" class="label">수정 요청이 있을 때</text>',
        '<rect x="180" y="906" width="440" height="88" rx="14" fill="var(--box)" stroke="var(--border)" stroke-width="2"/>',
        step_heading(400, 946, 4, "재빌드 · 서명"),
        '<text x="400" y="975" class="body" text-anchor="middle">apktool · zipalign · apksigner</text>',
        '</svg>',
    ])
    svg = "\n".join(parts) + "\n"
    for name, value in theme.items():
        svg = svg.replace(f"var(--{name})", value)
    return svg


def main() -> None:
    directory = Path(__file__).resolve().parents[1] / "images"
    for name, theme in THEMES.items():
        (directory / f"flow-{name}.svg").write_text(render(theme), encoding="utf-8")


if __name__ == "__main__":
    main()
