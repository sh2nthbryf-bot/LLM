#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
OUT = ROOT / "analysis_output" / "visualizations" / "four_interdisciplinarity_modes.pdf"


def add_box(ax, xy, w, h, title, lines, fc, ec="#4a5568"):
    x, y = xy
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.02",
        linewidth=1.2,
        facecolor=fc,
        edgecolor=ec,
    )
    ax.add_patch(patch)
    ax.text(x + 0.03, y + h - 0.06, title, fontsize=14, fontweight="bold", va="top")
    ax.text(x + 0.03, y + h - 0.14, "\n".join(lines), fontsize=11, va="top", linespacing=1.45)


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "figure.facecolor": "#fcfbf7",
            "axes.facecolor": "#fcfbf7",
            "text.color": "#1f2933",
        }
    )

    fig, ax = plt.subplots(figsize=(8.6, 6.6))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(
        0.5,
        0.96,
        "Four Ways Ideas Combine Science and Social Science",
        ha="center",
        va="top",
        fontsize=16,
        fontweight="bold",
    )

    add_box(
        ax,
        (0.06, 0.53),
        0.40,
        0.30,
        "1. Theory--Theory",
        [
            "Combine distinct explanatory traditions",
            "Example: sociology of science + behavioral economics",
            "Measured as 2+ theory-family matches",
        ],
        "#dceefb",
    )
    add_box(
        ax,
        (0.54, 0.53),
        0.40,
        0.30,
        "2. Theory--Method",
        [
            "Operationalize a theory with a method",
            "Example: gatekeeping + citation networks",
            "Measured as 1+ theory family + 1+ method family",
        ],
        "#e8f5dc",
    )
    add_box(
        ax,
        (0.06, 0.15),
        0.40,
        0.30,
        "3. Method--Method",
        [
            "Combine multiple evidence-generating methods",
            "Example: NLP + causal inference + interviews",
            "Measured as 2+ method-family matches",
        ],
        "#fff0cf",
    )
    add_box(
        ax,
        (0.54, 0.15),
        0.40,
        0.30,
        "4. Cross-Level",
        [
            "Link micro, meso, and macro explanations",
            "Example: individual + team + institution",
            "Measured as 2+ level-of-analysis matches",
        ],
        "#f7dfe8",
    )

    fig.tight_layout()
    fig.savefig(OUT, bbox_inches="tight")


if __name__ == "__main__":
    main()
