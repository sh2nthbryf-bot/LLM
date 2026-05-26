#!/usr/bin/env python3
"""Generate method and social theory visualizations for the AI corpus."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
BASE_DIR = ROOT / "analysis_output" / "AI"
VIZ_DIR = BASE_DIR / "visualizations"

ROUND_ORDER = ["round1", "round2", "round3"]
ROUND_LABELS = {"round1": "Round 1", "round2": "Round 2", "round3": "Round 3"}
ROUND_COLORS = {"round1": "#1f4e79", "round2": "#3d7ea6", "round3": "#d97b2d"}

METHOD_LABELS = {
    "nlp_text_analysis": "NLP / Text",
    "network_analysis": "Network Analysis",
    "causal_inference": "Causal Inference",
    "experiments_rct": "Experiments / RCTs",
    "surveys_psychometrics": "Surveys / Psychometrics",
    "interviews_ethnography": "Interviews / Ethnography",
    "neuro_physiology": "Neuro / Physiology",
    "time_series_dynamic_models": "Longitudinal / Dynamic",
    "agent_based_simulation": "Simulation / Optimization",
    "hci_systems_tools": "HCI / Systems / Tools",
    "historical_archival": "Historical / Legal",
    "geospatial_mobility": "Global / Cross-Border",
}

THEORY_LABELS = {
    "organizational_leadership_theory": "Org / Leadership",
    "labor_process_theory": "Labor Process",
    "critical_inequality_theory": "Critical / Inequality",
    "sts_postcolonial_political_economy": "STS / Political Econ",
    "social_psychology_affect": "Social Psych / Affect",
    "governance_legal_theory": "Governance / Legal",
    "communication_cultural_theory": "Comm / Cultural",
}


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


def plot_method_rates() -> dict[str, str]:
    summary = json.loads((BASE_DIR / "method_family_counts.json").read_text(encoding="utf-8"))
    methods = sorted(summary["round3"]["counts"], key=summary["round3"]["counts"].get, reverse=True)[:10]
    x = np.arange(len(methods))
    width = 0.24

    fig, ax = plt.subplots(figsize=(13, 6.2))
    for idx, rnd in enumerate(ROUND_ORDER):
        values = [summary[rnd]["rates"][m] for m in methods]
        bars = ax.bar(x + (idx - 1) * width, values, width=width, label=ROUND_LABELS[rnd], color=ROUND_COLORS[rnd])
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, value + 0.006, f"{value:.2f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x, [METHOD_LABELS[m] for m in methods], rotation=35, ha="right")
    ax.set_ylim(0, min(1.0, max(max(summary[r]["rates"][m] for m in methods) for r in ROUND_ORDER) + 0.08))
    ax.set_ylabel("Share of ideas")
    ax.set_title("AI Corpus: Method Family Rates", fontsize=16, pad=14)
    ax.legend(frameon=False)
    fig.tight_layout()
    p1 = VIZ_DIR / "method_family_top_rates.png"
    fig.savefig(p1, dpi=220, bbox_inches="tight")
    plt.close(fig)

    matrix = np.array([[summary[r]["rates"][m] for m in methods] for r in ROUND_ORDER])
    fig, ax = plt.subplots(figsize=(12.8, 4.6))
    im = ax.imshow(matrix, cmap="YlOrBr", aspect="auto")
    ax.set_xticks(np.arange(len(methods)), [METHOD_LABELS[m] for m in methods], rotation=35, ha="right")
    ax.set_yticks(np.arange(len(ROUND_ORDER)), [ROUND_LABELS[r] for r in ROUND_ORDER])
    ax.set_title("AI Corpus: Method Family Heatmap", fontsize=16, pad=14)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            ax.text(j, i, f"{matrix[i,j]:.02f}", ha="center", va="center", fontsize=8, color="white" if matrix[i,j] > 0.18 else "#1b1f23")
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    fig.tight_layout()
    p2 = VIZ_DIR / "method_family_heatmap.png"
    fig.savefig(p2, dpi=220, bbox_inches="tight")
    plt.close(fig)

    profile_methods = sorted(summary["round3"]["counts"], key=summary["round3"]["counts"].get, reverse=True)[:8]
    y = np.arange(len(profile_methods))
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.8), sharey=True)
    method_labels = [METHOD_LABELS[m] for m in profile_methods]
    xmax = min(1.0, max(max(summary[r]["rates"][m] for m in profile_methods) for r in ROUND_ORDER) + 0.08)
    for idx, (ax, rnd) in enumerate(zip(axes, ROUND_ORDER)):
        values = [summary[rnd]["rates"][m] for m in profile_methods]
        ax.barh(y, values, color=ROUND_COLORS[rnd])
        ax.set_title(ROUND_LABELS[rnd], fontsize=14, pad=10)
        ax.set_xlim(0, xmax)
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
    fig.suptitle("AI Corpus: Method Mix Within Each Round", fontsize=16, y=0.98)
    fig.tight_layout(rect=(0.18, 0, 1, 0.96))
    p3 = VIZ_DIR / "method_family_round_profiles.png"
    fig.savefig(p3, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return {"method_top_rates": str(p1), "method_heatmap": str(p2), "method_round_profiles": str(p3)}


def plot_social_theory() -> dict[str, str]:
    summary = json.loads((BASE_DIR / "social_theory_computing_summary.json").read_text(encoding="utf-8"))
    metrics = ["theory_presence_rate", "computing_presence_rate", "integrated_rate", "explicit_integration_rate"]
    metric_labels = ["Any Theory", "Any Computing", "Theory + Computing", "Explicit Integration"]
    x = np.arange(len(ROUND_ORDER))
    width = 0.18
    fig, ax = plt.subplots(figsize=(10.2, 5.6))
    colors = ["#4c78a8", "#72b7b2", "#dd8452", "#c44e52"]
    for idx, (metric, label) in enumerate(zip(metrics, metric_labels)):
        vals = [summary[r][metric] for r in ROUND_ORDER]
        bars = ax.bar(x + (idx - 1.5) * width, vals, width=width, label=label, color=colors[idx])
        for bar, value in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, value + 0.01, f"{value:.02f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x, [ROUND_LABELS[r] for r in ROUND_ORDER])
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("Share of ideas")
    ax.set_title("AI Corpus: Social Theory and Computing Integration", fontsize=16, pad=14)
    ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    fig.tight_layout()
    p1 = VIZ_DIR / "social_theory_integration_rates.png"
    fig.savefig(p1, dpi=220, bbox_inches="tight")
    plt.close(fig)

    theories = list(THEORY_LABELS.keys())
    matrix = np.array([[summary[r]["theory_family_counts"].get(t, 0) / summary[r]["n"] for t in theories] for r in ROUND_ORDER])
    fig, ax = plt.subplots(figsize=(12.8, 4.6))
    im = ax.imshow(matrix, cmap="YlGnBu", aspect="auto")
    ax.set_xticks(np.arange(len(theories)), [THEORY_LABELS[t] for t in theories], rotation=35, ha="right")
    ax.set_yticks(np.arange(len(ROUND_ORDER)), [ROUND_LABELS[r] for r in ROUND_ORDER])
    ax.set_title("AI Corpus: Social Theory Diversity", fontsize=16, pad=14)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            ax.text(j, i, f"{matrix[i,j]:.02f}", ha="center", va="center", fontsize=8, color="white" if matrix[i,j] > 0.18 else "#1b1f23")
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    fig.tight_layout()
    p2 = VIZ_DIR / "social_theory_diversity_heatmap.png"
    fig.savefig(p2, dpi=220, bbox_inches="tight")
    plt.close(fig)

    comp_labels = {
        "nlp_llm_semantics": "NLP / Semantics",
        "network_graph_ml": "Network / Graph",
        "causal_statistical_modeling": "Causal / Statistical",
        "hci_bots_tools": "HCI / Bots / Tools",
        "simulation_optimization": "Simulation / Optimization",
        "vision_affective_computing": "Vision / Affective",
        "repo_trace_audit": "Audit / Trace",
    }
    pairs = summary["round3"]["top_theory_computing_pairs"][:10]
    labels = [f"{THEORY_LABELS.get(p['theory'], p['theory'])} + {comp_labels.get(p['computing'], p['computing'])}" for p in pairs]
    values = [p["count"] / summary["round3"]["n"] for p in pairs]
    fig, ax = plt.subplots(figsize=(14.8, 7.6))
    bars = ax.barh(np.arange(len(labels)), values, color="#d97b2d")
    ax.set_yticks(np.arange(len(labels)), labels)
    ax.tick_params(axis="y", labelsize=10, pad=6)
    ax.set_xlabel("Share of Round 3 ideas")
    ax.set_title("AI Corpus: Top Theory-Computing Pairings in Round 3", fontsize=16, pad=14)
    ax.invert_yaxis()
    for bar, value in zip(bars, values):
        ax.text(value + 0.005, bar.get_y() + bar.get_height() / 2, f"{value:.02f}", va="center", fontsize=8.5)
    fig.tight_layout(rect=(0.23, 0, 1, 1))
    p3 = VIZ_DIR / "social_theory_top_pairs_round3.png"
    fig.savefig(p3, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return {"social_theory_rates": str(p1), "social_theory_heatmap": str(p2), "social_theory_top_pairs": str(p3)}


def main() -> None:
    VIZ_DIR.mkdir(parents=True, exist_ok=True)
    style()
    outputs = {}
    outputs.update(plot_method_rates())
    outputs.update(plot_social_theory())
    (VIZ_DIR / "manifest.json").write_text(json.dumps(outputs, indent=2), encoding="utf-8")
    print(json.dumps(outputs, indent=2))


if __name__ == "__main__":
    main()
