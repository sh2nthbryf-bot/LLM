#!/usr/bin/env python3
"""Generate a compact study-design flowchart for the paper."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
OUT_DIR = ROOT / "analysis_output" / "visualizations"


def add_box(ax, xy, width, height, step, title, lines, facecolor, edgecolor):
    x, y = xy
    patch = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        linewidth=1.8,
        edgecolor=edgecolor,
        facecolor=facecolor,
    )
    ax.add_patch(patch)

    bubble = Circle((x + 0.045, y + height - 0.05), 0.026, facecolor="#ffffff", edgecolor=edgecolor, linewidth=1.5)
    ax.add_patch(bubble)
    ax.text(x + 0.045, y + height - 0.05, step, fontsize=12, fontweight="bold", ha="center", va="center", color=edgecolor)

    ax.text(x + 0.085, y + height - 0.03, title, fontsize=13.5, fontweight="bold", ha="left", va="top", color="#17212b")

    text_y = y + height - 0.10
    for line in lines:
        ax.text(x + 0.02, text_y, line, fontsize=10.6, ha="left", va="top", color="#31404d")
        text_y -= 0.040


def add_arrow(ax, start, end, label=""):
    arrow = FancyArrowPatch(
        start,
        end,
        arrowstyle="-|>",
        mutation_scale=16,
        linewidth=1.8,
        color="#627385",
        shrinkA=7,
        shrinkB=7,
    )
    ax.add_patch(arrow)
    if label:
        ax.text((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 0.025, label, fontsize=9.8, ha="center", va="center", color="#536272")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(13.6, 6.4))
    fig.patch.set_facecolor("#f6f8fb")
    ax.set_facecolor("#f6f8fb")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.03, 0.96, "Study Design Overview", fontsize=21, fontweight="bold", ha="left", va="top", color="#17212b")
    ax.text(0.03, 0.92, "Compact workflow from seed papers to RQ-linked findings.", fontsize=11, ha="left", va="top", color="#556474")

    add_box(ax, (0.04, 0.58), 0.17, 0.18, "1", "Seed Papers", ["3 domains", "Prizes", "Gender-OSS", "AI work"], "#f7e7cf", "#c99557")
    add_box(ax, (0.25, 0.55), 0.19, 0.24, "2", "LLM Expansion", ["R1: 10", "R2: 100", "R3: 1000", "", "1 → 10 → 100 → 1000"], "#dcecf8", "#6492b1")
    add_box(ax, (0.49, 0.55), 0.18, 0.24, "3", "Corpus Analysis", ["RQ1–RQ2", "breadth", "methods", "theory + computing", "anchoring + bridges"], "#dff1e6", "#6a9b79")
    add_box(ax, (0.72, 0.55), 0.20, 0.24, "4", "Corpus Findings", ["Can LLMs generate", "interdisciplinary ideas?", "", "How deep is integration?"], "#f6e1d9", "#c77d65")

    add_box(ax, (0.11, 0.16), 0.21, 0.19, "5", "Abstract Writing", ["IC2S2-style", "generated papers", "+ human baselines"], "#efe6fb", "#8a73bc")
    add_box(ax, (0.39, 0.16), 0.19, 0.19, "6", "Human Reviews", ["rating", "feasibility", "novelty", "excitement", "surprise"], "#e7f5f1", "#5f9f92")
    add_box(ax, (0.64, 0.16), 0.24, 0.19, "7", "Comment Coding", ["RQ3–RQ4", "open codes", "axial themes", "trust vs. legitimacy", "surprise type"], "#fbe9ef", "#c27a92")

    add_arrow(ax, (0.21, 0.67), (0.25, 0.67))
    add_arrow(ax, (0.44, 0.67), (0.49, 0.67))
    add_arrow(ax, (0.67, 0.67), (0.72, 0.67))
    add_arrow(ax, (0.34, 0.55), (0.22, 0.35), "select")
    add_arrow(ax, (0.32, 0.25), (0.39, 0.25))
    add_arrow(ax, (0.58, 0.25), (0.64, 0.25))

    ax.text(
        0.50,
        0.055,
        "RQ1 generation   •   RQ2 depth   •   RQ3 evaluation   •   RQ4 productive vs. off-rail surprise",
        fontsize=10.2,
        ha="center",
        va="center",
        color="#31404d",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#ffffff", edgecolor="#d6dde6"),
    )

    out = OUT_DIR / "study_design_flowchart.png"
    fig.savefig(out, dpi=220, bbox_inches="tight", facecolor=fig.get_facecolor())
    print(out)


if __name__ == "__main__":
    main()
