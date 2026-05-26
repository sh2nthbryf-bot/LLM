#!/usr/bin/env python3
"""Generate visualizations for method family counts across rounds."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
INPUT_PATH = ROOT / "analysis_output" / "method_family_counts.json"
OUTPUT_DIR = ROOT / "analysis_output" / "visualizations"


ROUND_ORDER = ["round1", "round2", "round3"]
ROUND_LABELS = {"round1": "Round 1", "round2": "Round 2", "round3": "Round 3"}
ROUND_COLORS = {"round1": "#1f4e79", "round2": "#3d7ea6", "round3": "#d97b2d"}

METHOD_LABELS = {
    "nlp_text_analysis": "NLP / Text Analysis",
    "scientometrics_bibliometrics": "Scientometrics / Bibliometrics",
    "network_analysis": "Network Analysis",
    "causal_inference": "Causal Inference",
    "experiments_rct": "Experiments / RCTs",
    "surveys_psychometrics": "Surveys / Psychometrics",
    "interviews_ethnography": "Interviews / Ethnography",
    "neuro_physiology": "Neuro / Physiology",
    "time_series_dynamic_models": "Time-Series / Dynamic Models",
    "agent_based_simulation": "Agent-Based / Simulation",
    "hci_systems_tools": "HCI / Systems / Tools",
    "historical_archival": "Historical / Archival",
    "geospatial_mobility": "Geospatial / Mobility",
}


def load_data() -> dict:
    return json.loads(INPUT_PATH.read_text(encoding="utf-8"))


def style() -> None:
    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams.update(
        {
            "figure.facecolor": "#fcfbf7",
            "axes.facecolor": "#fcfbf7",
            "axes.edgecolor": "#d8dee9",
            "grid.color": "#d8dee9",
            "axes.labelcolor": "#1b1f23",
            "xtick.color": "#1b1f23",
            "ytick.color": "#1b1f23",
            "text.color": "#1b1f23",
            "font.size": 11,
        }
    )


def plot_top_methods(summary: dict) -> Path:
    round3_counts = summary["round3"]["counts"]
    methods = sorted(round3_counts, key=round3_counts.get, reverse=True)[:10]

    x = np.arange(len(methods))
    width = 0.24

    fig, ax = plt.subplots(figsize=(13, 6.2))
    for idx, rnd in enumerate(ROUND_ORDER):
        values = [summary[rnd]["rates"][m] for m in methods]
        offsets = x + (idx - 1) * width
        bars = ax.bar(offsets, values, width=width, label=ROUND_LABELS[rnd], color=ROUND_COLORS[rnd])
        for bar, value in zip(bars, values):
            if value > 0:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 0.006,
                    f"{value:.2f}",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                )

    ax.set_xticks(x, [METHOD_LABELS[m] for m in methods], rotation=35, ha="right")
    ax.set_ylabel("Share of ideas")
    ax.set_ylim(0, 0.32)
    ax.set_title("Most Common Research Method Families by Rate", fontsize=16, pad=14)
    ax.legend(frameon=False)
    fig.tight_layout()

    out = OUTPUT_DIR / "method_family_top_rates.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_method_heatmap(summary: dict) -> Path:
    methods = sorted(summary["round3"]["counts"], key=summary["round3"]["counts"].get, reverse=True)
    matrix = np.array([[summary[r]["rates"][m] for m in methods] for r in ROUND_ORDER])

    fig, ax = plt.subplots(figsize=(13.5, 4.8))
    im = ax.imshow(matrix, cmap="YlOrBr", aspect="auto")
    ax.set_xticks(np.arange(len(methods)), [METHOD_LABELS[m] for m in methods], rotation=35, ha="right")
    ax.set_yticks(np.arange(len(ROUND_ORDER)), [ROUND_LABELS[r] for r in ROUND_ORDER])
    ax.set_title("Method Family Usage Rate by Round", fontsize=16, pad=14)

    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            val = matrix[i, j]
            color = "#1b1f23" if val < 0.16 else "white"
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=8.5, color=color)

    cbar = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cbar.set_label("Share of ideas")
    fig.tight_layout()

    out = OUTPUT_DIR / "method_family_heatmap.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_round_profiles(summary: dict) -> Path:
    methods = sorted(summary["round3"]["counts"], key=summary["round3"]["counts"].get, reverse=True)[:8]
    y = np.arange(len(methods))

    fig, axes = plt.subplots(1, 3, figsize=(15, 5.8), sharey=True)
    method_labels = [METHOD_LABELS[m] for m in methods]
    for idx, (ax, rnd) in enumerate(zip(axes, ROUND_ORDER)):
        values = [summary[rnd]["rates"][m] for m in methods]
        ax.barh(y, values, color=ROUND_COLORS[rnd])
        ax.set_title(ROUND_LABELS[rnd], fontsize=14, pad=10)
        ax.set_xlim(0, 0.32)
        ax.set_xlabel("Share of ideas")
        ax.set_yticks(y)
        if idx == 0:
            ax.set_yticklabels(method_labels)
            ax.tick_params(axis="y", labelsize=10)
        else:
            ax.tick_params(axis="y", labelleft=False)
        for yy, value in zip(y, values):
            ax.text(value + 0.005, yy, f"{value:.2f}", va="center", fontsize=8.5)
        ax.invert_yaxis()

    fig.suptitle("Method Mix Within Each Round", fontsize=16, y=0.98)
    fig.tight_layout(rect=(0.18, 0, 1, 0.96))

    out = OUTPUT_DIR / "method_family_round_profiles.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    style()
    summary = load_data()
    outputs = {
        "top_counts": str(plot_top_methods(summary)),
        "heatmap": str(plot_method_heatmap(summary)),
        "round_profiles": str(plot_round_profiles(summary)),
    }
    (OUTPUT_DIR / "method_family_visualizations_manifest.json").write_text(
        json.dumps(outputs, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(outputs, indent=2))


if __name__ == "__main__":
    main()
