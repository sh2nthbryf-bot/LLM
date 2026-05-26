#!/usr/bin/env python3
"""Pooled review analysis for original prize submissions."""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from openpyxl import load_workbook


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
BASE = ROOT / "analysis_output" / "prize_selected"
OUT = BASE / "pooled_reviews"
VIZ = OUT / "visualizations"
KEEP = {"14", "15", "17", "18", "28"}

METRICS = [
    ("rating_numeric", "Overall Rating"),
    ("feasibility_numeric", "Feasibility"),
    ("novelty_numeric", "Novelty"),
    ("excitement_numeric", "Excitement"),
    ("surprise_numeric", "Surprise"),
]


def clean(text: str) -> str:
    text = (text or "").replace("\r", "\n")
    text = re.sub(r"\n+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_num(text: str) -> int | None:
    text = clean(str(text))
    m = re.match(r"(\d+)", text)
    return int(m.group(1)) if m else None


def load_titles() -> dict[str, str]:
    ideas = json.loads((BASE / "idea_pdfs.json").read_text(encoding="utf-8"))
    titles = {}
    for idea in ideas:
        m = re.match(r"(\d+)_", idea["file_name"])
        if m:
            titles[m.group(1)] = idea["title"]
    return {k: v for k, v in titles.items() if k in KEEP}


def load_rows() -> list[dict]:
    rows = list(csv.DictReader((BASE / "review_rows.csv").open(encoding="utf-8")))
    out = []
    for row in rows:
        sub = str(row["submission_number"])
        if sub not in KEEP:
            continue
        out.append(
            {
                "submission_number": sub,
                "review_id": f"{sub}_{row['review_index']}",
                "rating_numeric": parse_num(row.get("rating_numeric", row.get("rating", ""))),
                "feasibility_numeric": parse_num(row.get("feasibility_numeric", row.get("feasibility", ""))),
                "novelty_numeric": parse_num(row.get("novelty_numeric", row.get("novelty", ""))),
                "excitement_numeric": parse_num(row.get("excitement_numeric", row.get("excitement", ""))),
                "surprise_numeric": parse_num(row.get("surprise_numeric", row.get("surprise", ""))),
                "interdisciplinarity_level": clean(row.get("interdisciplinarity_level", "")),
                "interdisciplinarity_comments": clean(row.get("interdisciplinarity_comments", "")),
                "paper_summary": clean(row.get("paper_summary", "")),
                "strengths": clean(row.get("strengths", "")),
                "weaknesses": clean(row.get("weaknesses", "")),
            }
        )
    return out


def load_workbook_rows_from(path: Path) -> list[dict]:
    if not path.exists():
        return []
    wb = load_workbook(path, read_only=True, data_only=True)
    out = []
    for sheet_name in wb.sheetnames:
        m = re.match(r"(?:Submission|Submisison)\s+(\d+)$", sheet_name)
        if not m:
            continue
        sub = m.group(1)
        if sub not in KEEP:
            continue
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        header = [str(x) if x is not None else "" for x in rows[0]]
        for idx, values in enumerate(rows[1:], start=1):
            if not any(v is not None and str(v).strip() for v in values):
                continue
            row = {header[i]: values[i] for i in range(min(len(header), len(values)))}
            out.append(
                {
                    "submission_number": sub,
                    "review_id": f"{sub}_sheet_{idx}",
                    "rating_numeric": parse_num(row.get("Overall merit", "")),
                    "feasibility_numeric": parse_num(row.get("Feasibility", "")),
                    "novelty_numeric": parse_num(row.get("Novelty", "")),
                    "excitement_numeric": parse_num(row.get("Excitement", "")),
                    "surprise_numeric": parse_num(row.get("Level of surprise - how surprising did you find the idea?", "")),
                    "interdisciplinarity_level": clean(str(row.get("Level of interdisciplinarity ", ""))),
                    "interdisciplinarity_comments": clean(str(row.get("Please further comment on the manuscript's level of interdisciplinarity.", ""))),
                    "paper_summary": clean(str(row.get("Paper summary", ""))),
                    "strengths": clean(str(row.get("Strengths", ""))),
                    "weaknesses": clean(str(row.get("Weaknesses", ""))),
                }
            )
    return out


def load_workbook_rows() -> list[dict]:
    paths = [
        ROOT / "ideas" / "prizes" / "reviews" / "reviews_googledoc.xlsx",
        ROOT / "ideas" / "prizes" / "reviews" / "Review-28 (Responses).xlsx",
    ]
    out: list[dict] = []
    for path in paths:
        out.extend(load_workbook_rows_from(path))
    return out


def summarize(rows: list[dict], titles: dict[str, str]) -> dict:
    by_sub = defaultdict(list)
    for row in rows:
        by_sub[row["submission_number"]].append(row)
    summary = {"overall": {}, "by_submission": {}}
    summary["overall"]["n_reviews"] = len(rows)
    summary["overall"]["n_submissions"] = len(by_sub)
    summary["overall"]["metrics"] = {}
    for key, _ in METRICS:
        vals = [r[key] for r in rows if r[key] is not None]
        summary["overall"]["metrics"][key] = {"mean": mean(vals), "median": median(vals), "min": min(vals), "max": max(vals)}
    summary["overall"]["interdisciplinarity_levels"] = {
        lvl: sum(1 for r in rows if r["interdisciplinarity_level"] == lvl)
        for lvl in sorted({r["interdisciplinarity_level"] for r in rows if r["interdisciplinarity_level"]})
    }
    for sub in sorted(by_sub, key=int):
        subrows = by_sub[sub]
        metric_stats = {}
        for key, _ in METRICS:
            vals = [r[key] for r in subrows if r[key] is not None]
            metric_stats[key] = {"mean": mean(vals), "median": median(vals), "values": vals}
        summary["by_submission"][sub] = {
            "title": titles.get(sub, ""),
            "n_reviews": len(subrows),
            "metrics": metric_stats,
            "paper_summaries": [r["paper_summary"] for r in subrows if r["paper_summary"]],
            "strengths": [r["strengths"] for r in subrows if r["strengths"]],
            "weaknesses": [r["weaknesses"] for r in subrows if r["weaknesses"]],
            "interdisciplinarity_comments": [r["interdisciplinarity_comments"] for r in subrows if r["interdisciplinarity_comments"]],
        }
    return summary


def plot_rating_distribution(rows: list[dict]) -> Path:
    subs = sorted({r["submission_number"] for r in rows}, key=int)
    data = [[r["rating_numeric"] for r in rows if r["submission_number"] == sub and r["rating_numeric"] is not None] for sub in subs]
    fig, ax = plt.subplots(figsize=(8.8, 5.6))
    fig.patch.set_facecolor("#fcfbf7")
    ax.set_facecolor("#fcfbf7")
    bp = ax.boxplot(
        data,
        positions=np.arange(1, len(subs) + 1),
        widths=0.55,
        patch_artist=True,
        medianprops={"color": "#1b1f23", "linewidth": 1.4},
        boxprops={"linewidth": 1.1, "edgecolor": "#566573"},
        whiskerprops={"linewidth": 1.0, "color": "#566573"},
        capprops={"linewidth": 1.0, "color": "#566573"},
    )
    palette = ["#8fb9e0", "#f2c185", "#9fd0a7", "#d8b4e2", "#f0a6a6"]
    for patch, color in zip(bp["boxes"], palette):
        patch.set_facecolor(color)
        patch.set_alpha(0.85)
    rng = np.random.default_rng(7)
    for i, vals in enumerate(data, start=1):
        jitter = rng.uniform(-0.08, 0.08, size=len(vals))
        ax.scatter(np.full(len(vals), i) + jitter, vals, color="#1f4e79", s=34, alpha=0.9, zorder=3)
        ax.scatter(i, np.mean(vals), marker="D", color="#c44e52", s=46, zorder=4)
    ax.set_xticks(np.arange(1, len(subs) + 1), subs)
    ax.set_ylim(1, 9.2)
    ax.set_yticks(range(1, 10))
    ax.set_xlabel("Submission")
    ax.set_ylabel("Overall rating")
    ax.set_title("Overall Rating Distribution by Prize Submission", fontsize=15, pad=12)
    fig.tight_layout()
    out = VIZ / "overall_rating_distribution.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_means(summary: dict) -> Path:
    subs = sorted(summary["by_submission"], key=int)
    x = np.arange(len(METRICS))
    width = 0.15
    fig, ax = plt.subplots(figsize=(10.5, 5.9))
    fig.patch.set_facecolor("#fcfbf7")
    ax.set_facecolor("#fcfbf7")
    colors = ["#1f4e79", "#3d7ea6", "#d97b2d", "#4f7c5b", "#8b5e3c"]
    for idx, sub in enumerate(subs):
        vals = [summary["by_submission"][sub]["metrics"][key]["mean"] for key, _ in METRICS]
        xpos = x + (idx - (len(subs) - 1) / 2) * width
        bars = ax.bar(xpos, vals, width=width, label=sub, color=colors[idx % len(colors)])
        for bar, yi in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, yi + 0.08, f"{yi:.1f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x, [label for _, label in METRICS], rotation=20, ha="right")
    ax.set_ylim(1, 8.3)
    ax.set_ylabel("Average reviewer score")
    ax.set_title("Average Scores by Original Prize Submission", fontsize=15, pad=12)
    ax.legend(title="Submission", frameon=False)
    fig.tight_layout()
    out = VIZ / "submission_mean_scores.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def main() -> None:
    rows = load_rows() + load_workbook_rows()
    titles = load_titles()
    summary = summarize(rows, titles)
    OUT.mkdir(parents=True, exist_ok=True)
    VIZ.mkdir(parents=True, exist_ok=True)
    with (OUT / "pooled_review_rows.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    (OUT / "pooled_review_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    rating_dist = plot_rating_distribution(rows)
    means = plot_means(summary)
    report = [
        "# Pooled Review Analysis for Original Prize Submissions",
        "",
        f"- Submissions analyzed: {', '.join(sorted(summary['by_submission'], key=int))}",
        f"- Total reviews: {summary['overall']['n_reviews']}",
        "",
        "## Overall score statistics",
        "",
    ]
    for key, label in METRICS:
        stats = summary["overall"]["metrics"][key]
        report.append(f"- {label}: mean={stats['mean']:.2f}, median={stats['median']:.2f}, min={stats['min']}, max={stats['max']}")
    report.extend(["", "## Submission-level summary", ""])
    for sub in sorted(summary["by_submission"], key=int):
        item = summary["by_submission"][sub]
        report.append(f"### Submission {sub}")
        report.append(item["title"])
        report.append(f"- Reviews: {item['n_reviews']}")
        report.append("- Mean scores: " + ", ".join(f"{label}={item['metrics'][key]['mean']:.2f}" for key, label in METRICS))
        if item["strengths"]:
            report.append(f"- Common strengths: {' '.join(item['strengths'][:2])}")
        if item["weaknesses"]:
            report.append(f"- Common weaknesses: {' '.join(item['weaknesses'][:2])}")
        report.append("")
    (OUT / "pooled_review_report.md").write_text("\n".join(report), encoding="utf-8")
    (VIZ / "manifest.json").write_text(json.dumps({"overall_rating_distribution": str(rating_dist), "submission_mean_scores": str(means)}, indent=2), encoding="utf-8")
    print(json.dumps({"overall": summary["overall"], "submissions": sorted(summary["by_submission"], key=int)}, indent=2))


if __name__ == "__main__":
    main()
