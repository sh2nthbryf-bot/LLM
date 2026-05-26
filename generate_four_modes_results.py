#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analyze_ideas_interdisciplinarity import parse_round1 as parse_prizes_r1
from analyze_ideas_interdisciplinarity import parse_round2 as parse_prizes_r2
from analyze_ideas_interdisciplinarity import parse_round3 as parse_prizes_r3
from analyze_ideas_interdisciplinarity import METHOD_CATEGORIES as PRIZES_METHODS
from analyze_social_theory_computing_integration import SOCIAL_THEORY_FAMILIES as PRIZES_THEORIES
from parse_gender_ideas import load_all as load_gender
from analyze_gender_corpus import METHOD_FAMILY_PATTERNS as GENDER_METHODS
from analyze_gender_social_theory_computing import SOCIAL_THEORY_FAMILIES as GENDER_THEORIES
from parse_ai_ideas import load_all as load_ai
from analyze_ai_corpus import METHOD_FAMILY_PATTERNS as AI_METHODS
from analyze_ai_social_theory_computing import SOCIAL_THEORY_FAMILIES as AI_THEORIES


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
OUT_DIR = ROOT / "analysis_output" / "integration_modes"
VIZ = OUT_DIR / "four_integration_modes_by_round.pdf"

ROUND_ORDER = ["round1", "round2", "round3"]
ROUND_LABELS = {"round1": "Round 1", "round2": "Round 2", "round3": "Round 3"}
ROUND_COLORS = {"round1": "#1f4e79", "round2": "#3d7ea6", "round3": "#d97b2d"}

MODE_LABELS = {
    "theory_theory": "Theory--Theory",
    "theory_method": "Theory--Method",
    "method_method": "Method--Method",
    "cross_level": "Cross-Level",
}


def idea_text(item: dict) -> str:
    return " ".join(part for part in [item.get("title", ""), item.get("disciplines_raw", ""), item.get("text", "")] if part)


def classify(text: str, pattern_map: dict[str, str | list[str]]) -> list[str]:
    hits = []
    for name, patterns in pattern_map.items():
        if isinstance(patterns, str):
            patterns = [patterns]
        if any(re.search(pattern, text, re.I) for pattern in patterns):
            hits.append(name)
    return hits


def summarize_domain(rounds: dict[str, list[dict]], theory_map, method_map, level_map: dict[str, str]) -> dict:
    summary = {}
    rows = []
    for round_name, items in rounds.items():
        counts = {k: 0 for k in MODE_LABELS}
        for idx, item in enumerate(items):
            text = idea_text(item)
            theory_hits = classify(text, theory_map)
            method_hits = classify(text, method_map)
            level_hits = classify(text, level_map)
            modes = {
                "theory_theory": len(theory_hits) >= 2,
                "theory_method": len(theory_hits) >= 1 and len(method_hits) >= 1,
                "method_method": len(method_hits) >= 2,
                "cross_level": len(level_hits) >= 2,
            }
            for key, flag in modes.items():
                counts[key] += int(flag)
            rows.append(
                {
                    "round": round_name,
                    "idea_index": idx,
                    "title": item.get("title", ""),
                    **{k: int(v) for k, v in modes.items()},
                }
            )
        n = len(items)
        summary[round_name] = {
            "n": n,
            "counts": counts,
            "rates": {k: counts[k] / n for k in counts},
        }
    return {"summary": summary, "rows": rows}


def plot(data: dict[str, dict]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams.update(
        {
            "figure.facecolor": "#fcfbf7",
            "axes.facecolor": "#fcfbf7",
            "axes.edgecolor": "#d8dee9",
            "grid.color": "#d8dee9",
            "text.color": "#1b1f23",
            "axes.labelcolor": "#1b1f23",
            "xtick.color": "#1b1f23",
            "ytick.color": "#1b1f23",
            "font.size": 11,
        }
    )
    fig, axes = plt.subplots(3, 1, figsize=(7.2, 9.6), sharex=True)
    x = np.arange(len(MODE_LABELS))
    width = 0.22
    for ax, domain in zip(axes, ["Prizes", "Gender-OSS", "AI-Work"]):
        summary = data[domain]["summary"]
        for idx, rnd in enumerate(ROUND_ORDER):
            vals = [summary[rnd]["rates"][k] for k in MODE_LABELS]
            bars = ax.bar(x + (idx - 1) * width, vals, width=width, color=ROUND_COLORS[rnd], label=ROUND_LABELS[rnd])
            for bar, v in zip(bars, vals):
                ax.text(bar.get_x() + bar.get_width()/2, v + 0.012, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
        ax.set_ylim(0, 1.04)
        ax.set_ylabel("Share of ideas")
        ax.set_title(domain, fontsize=13, pad=8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        if domain == "Prizes":
            ax.legend(frameon=False, ncol=3, loc="upper left")
    axes[-1].set_xticks(x, list(MODE_LABELS.values()))
    fig.suptitle("Four Forms of Interdisciplinary Integration Across Rounds", fontsize=15, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    fig.savefig(VIZ, bbox_inches="tight")


def main() -> None:
    prizes_rounds = {
        "round1": parse_prizes_r1(ROOT / "ideas" / "prizes" / "round1.docx"),
        "round2": parse_prizes_r2(ROOT / "ideas" / "prizes" / "round2.docx"),
        "round3": parse_prizes_r3(ROOT / "ideas" / "prizes" / "Round3.docx"),
    }
    gender_rounds, _ = load_gender()
    ai_rounds, _ = load_ai()

    data = {
        "Prizes": summarize_domain(
            prizes_rounds,
            PRIZES_THEORIES,
            PRIZES_METHODS,
            {
                "individual": r"\b(scientist|researcher|individual|career|cognitive|brain|emotion|sleep|chronotype|reviewer|author|person)\b",
                "team_lab": r"\b(team|lab|mentor|mentee|coauthor|collaboration|peer review|reviewer|committee|group|collective)\b",
                "institution_system": r"\b(institution|field|funding|grant|journal|university|ecosystem|platform|policy|region|global|award|agency)\b",
            },
        ),
        "Gender-OSS": summarize_domain(
            gender_rounds,
            GENDER_THEORIES,
            GENDER_METHODS,
            {
                "individual": r"\b(contributor|developer|newcomer|mentee|mentor|individual|women|woman|man|gender minorities|participant|worker)\b",
                "team_project": r"\b(team|project|maintainer|reviewer|mentorship|moderator|community|collaboration|group)\b",
                "institution_system": r"\b(platform|policy|governance|ecosystem|foundation|global|region|organization|foundation|program)\b",
            },
        ),
        "AI-Work": summarize_domain(
            ai_rounds,
            AI_THEORIES,
            AI_METHODS,
            {
                "individual": r"\b(worker|employee|developer|manager|contributor|annotator|personality|trust|emotion|user|professional|person)\b",
                "team_project": r"\b(team|organization|project|workplace|collaboration|human-AI team|collective|coworker|supervisor)\b",
                "institution_system": r"\b(platform|policy|law|market|global|state|institution|governance|regulation|firm|industry)\b",
            },
        ),
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "four_integration_modes_summary.json").write_text(
        json.dumps({k: v["summary"] for k, v in data.items()}, indent=2),
        encoding="utf-8",
    )
    with (OUT_DIR / "four_integration_modes_rows.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["domain", "round", "idea_index", "title", *MODE_LABELS.keys()])
        writer.writeheader()
        for domain, payload in data.items():
            for row in payload["rows"]:
                writer.writerow({"domain": domain, **row})
    plot(data)
    print(json.dumps({k: v["summary"] for k, v in data.items()}, indent=2))


if __name__ == "__main__":
    main()
