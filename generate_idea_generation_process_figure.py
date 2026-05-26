#!/usr/bin/env python3
"""Generate a figure showing the 3-round idea generation process."""

from __future__ import annotations

from pathlib import Path


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
OUT_DIR = ROOT / "analysis_output" / "visualizations"


def rounded_box(x: int, y: int, w: int, h: int, fill: str, stroke: str, title: str, body_lines: list[str]) -> str:
    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="{fill}" stroke="{stroke}" stroke-width="2.5"/>',
        f'<text x="{x + 22}" y="{y + 34}" font-size="24" font-family="Helvetica, Arial, sans-serif" font-weight="700" fill="#16202a">{title}</text>',
    ]
    base_y = y + 70
    for i, line in enumerate(body_lines):
        parts.append(
            f'<text x="{x + 22}" y="{base_y + i * 28}" font-size="17" font-family="Helvetica, Arial, sans-serif" fill="#26323d">{line}</text>'
        )
    return "".join(parts)


def arrow(x1: int, y1: int, x2: int, y2: int, label: str) -> str:
    midx = (x1 + x2) / 2
    midy = (y1 + y2) / 2
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#5c6f82" stroke-width="4" marker-end="url(#arrowhead)"/>'
        f'<text x="{midx}" y="{midy - 12}" text-anchor="middle" font-size="16" font-family="Helvetica, Arial, sans-serif" fill="#445466">{label}</text>'
    )


def generate_svg() -> str:
    width, height = 1680, 760
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<defs>',
        '<linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">'
        '<stop offset="0%" stop-color="#fbfaf4"/>'
        '<stop offset="100%" stop-color="#f2f6fb"/>'
        '</linearGradient>',
        '<marker id="arrowhead" markerWidth="12" markerHeight="8" refX="10" refY="4" orient="auto">'
        '<polygon points="0 0, 12 4, 0 8" fill="#5c6f82"/>'
        '</marker>',
        '</defs>',
        f'<rect width="{width}" height="{height}" fill="url(#bg)"/>',
        '<text x="80" y="72" font-size="36" font-family="Helvetica, Arial, sans-serif" font-weight="700" fill="#16202a">Three-Round GPT Idea Expansion Process</text>',
        '<text x="80" y="108" font-size="20" font-family="Helvetica, Arial, sans-serif" fill="#51606e">Starting from one recently published paper, GPT recursively generated future interdisciplinary research ideas.</text>',
    ]

    boxes = [
        (80, 180, 280, 300, "#f7e6c9", "#cf9350", "Seed Paper", [
            "Recently published paper",
            "used as the starting point",
            "",
            "Prompted GPT to generate",
            "future interdisciplinary",
            "research ideas",
            "",
            "Count: 1 seed"
        ]),
        (440, 180, 300, 300, "#dceef8", "#5f95b8", "Round 1", [
            "Generate 10 new",
            "interdisciplinary ideas",
            "from the seed paper",
            "",
            "Each idea is a future",
            "research direction",
            "",
            "Count: 10 ideas"
        ]),
        (820, 180, 300, 300, "#dff3e6", "#6ba47a", "Round 2", [
            "For each of the 10",
            "round-1 ideas, generate",
            "10 more descendant ideas",
            "",
            "10 x 10 expansion",
            "",
            "Count: 100 ideas"
        ]),
        (1200, 180, 320, 300, "#f7dfd6", "#c2775e", "Round 3", [
            "For each of the 100",
            "round-2 ideas, generate",
            "10 further descendants",
            "",
            "100 x 10 expansion",
            "",
            "Count: 1000 ideas"
        ]),
    ]
    for spec in boxes:
        parts.append(rounded_box(*spec))

    parts.extend(
        [
            arrow(360, 330, 440, 330, "GPT prompt"),
            arrow(740, 330, 820, 330, "10 per parent"),
            arrow(1120, 330, 1200, 330, "10 per parent"),
        ]
    )

    parts.append(
        '<text x="820" y="585" text-anchor="middle" font-size="28" font-family="Helvetica, Arial, sans-serif" font-weight="700" fill="#16202a">Expansion Pattern: 1 → 10 → 100 → 1000</text>'
    )
    parts.append(
        '<text x="820" y="625" text-anchor="middle" font-size="18" font-family="Helvetica, Arial, sans-serif" fill="#4f5e6d">Recursive prompting turns one seed paper into a large tree of interdisciplinary idea variants.</text>'
    )

    parts.append(
        '<rect x="140" y="660" width="1400" height="44" rx="14" fill="#ffffff" stroke="#d8dee9" stroke-width="1.5"/>'
        '<text x="840" y="689" text-anchor="middle" font-size="18" font-family="Helvetica, Arial, sans-serif" fill="#32404c">Round 1 explores broad directions; Round 2 expands each direction; Round 3 creates a full idea tree for downstream analysis.</text>'
    )

    parts.append("</svg>")
    return "".join(parts)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    svg = generate_svg()
    out = OUT_DIR / "idea_generation_process.svg"
    out.write_text(svg, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
