#!/usr/bin/env python3
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
OUT_DIR = ROOT / "analysis_output" / "reviewer_demographics"
VIZ_DIR = OUT_DIR / "visualizations"


RAW_ROWS = [
    ("Men", "Social Sciences", "PostDoc/Independent Researcher"),
    ("Men", "Social Sciences", "Junior Professor"),
    ("Women", "Social Sciences", "PostDoc/Independent Researcher"),
    ("Men", "AI for health", "Junior Professor"),
    ("Men", "Social Sciences", "Junior Professor"),
    ("Woman", "Computational Social Science", "PostDoc/Independent Researcher"),
    ("Men", "Sociology and Computational Social Science", "Junior Professor"),
    ("Men", "Complex networks, Urban Science", "Junior Professor"),
    ("Men", "Technological forecasting and management", "Ph.D."),
    ("Woman", "Computer Science", "Junior Professor"),
    ("Woman", "Information management", "Junior Professor"),
    ("Men", "Social Computing", "Junior Professor"),
    ("Woman", "sociology", "Ph.D."),
    ("Men", "CS", "PostDoc/Independent Researcher"),
    ("Men", "Visualization, Art", "PostDoc/Independent Researcher"),
    ("Woman", "Science of science", "Ph.D."),
    ("Men", "Data Science, Machine Learning", "Industry"),
    ("Woman", "computational social science", "Ph.D."),
    ("Men", "Computer Science, Network Science, Computational Social Science", "Ph.D."),
    ("Man", "Domain expert in OSS community research", "Postdoc/Indepe"),
    ("Man", "Computational Social Science, Science of Science", "Faculty"),
    ("Woman", "Social Network Analysis / Gender in OSS", "Ph.D."),
    ("Man", "CS/AI/HCI", "Ph.D."),
    ("Man", "Information Science and the Science of Science", "Postdoc/Indepe"),
    ("Man", "Software Engineering", "Ph.D."),
]


def normalize_gender(value: str) -> str:
    value = value.strip().lower()
    if value in {"man", "men"}:
        return "Men"
    if value in {"woman", "women"}:
        return "Women"
    return value.title()


def normalize_level(value: str) -> str:
    value = value.strip()
    lowered = value.lower()
    if lowered in {"postdoc/indepe", "postdoc/independent researcher"}:
        return "PostDoc/Independent Researcher"
    if lowered == "faculty":
        return "Faculty"
    if lowered == "junior professor":
        return "Junior Professor"
    if lowered == "ph.d.":
        return "Ph.D."
    if lowered == "industry":
        return "Industry"
    return value


def normalize_discipline(value: str) -> str:
    value = value.strip()
    mapping = {
        "computational social science": "Computational Social Science",
        "sociology": "Sociology",
        "science of science": "Science of Science",
        "technological forecasting and management": "Technological Forecasting and Management",
        "social sciences": "Social Sciences",
    }
    lowered = value.lower()
    return mapping.get(lowered, value)


def pct(n: int, total: int) -> str:
    return f"{100 * n / total:.1f}%"


def write_csv(rows: list[dict]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "reviewer_demographics.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["reviewer_index", "gender", "discipline", "professional_level"])
        writer.writeheader()
        writer.writerows(rows)


def write_summary(total: int, genders: Counter, levels: Counter, disciplines: Counter) -> None:
    summary_path = OUT_DIR / "reviewer_demographics_summary.md"
    top_disciplines = disciplines.most_common()
    lines = [
        f"Total reviewers: {total}",
        "",
        "Gender",
    ]
    for label, count in genders.items():
        lines.append(f"- {label}: {count} ({pct(count, total)})")
    lines.extend(["", "Professional level"])
    for label, count in levels.items():
        lines.append(f"- {label}: {count} ({pct(count, total)})")
    lines.extend(["", "Discipline / expertise"])
    for label, count in top_disciplines:
        lines.append(f"- {label}: {count}")
    summary_path.write_text("\n".join(lines), encoding="utf-8")


def annotate_barh(ax, values):
    xmax = max(values) if values else 0
    for i, v in enumerate(values):
        ax.text(v + xmax * 0.02 + 0.03, i, str(v), va="center", fontsize=10)


def main() -> None:
    rows = []
    for idx, (gender, discipline, level) in enumerate(RAW_ROWS, start=1):
        rows.append(
            {
                "reviewer_index": idx,
                "gender": normalize_gender(gender),
                "discipline": normalize_discipline(discipline),
                "professional_level": normalize_level(level),
            }
        )

    genders = Counter(row["gender"] for row in rows)
    levels = Counter(row["professional_level"] for row in rows)
    disciplines = Counter(row["discipline"] for row in rows)

    write_csv(rows)
    write_summary(len(rows), genders, levels, disciplines)
    VIZ_DIR.mkdir(parents=True, exist_ok=True)

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.titlesize": 14,
            "axes.labelsize": 11,
        }
    )

    # Gender
    fig, ax = plt.subplots(figsize=(5.6, 3.8))
    labels = list(genders.keys())
    values = [genders[k] for k in labels]
    colors = ["#395B64", "#A97155"][: len(labels)]
    bars = ax.bar(labels, values, color=colors, width=0.6)
    ax.set_title("Reviewer Gender")
    ax.set_ylabel("Count")
    ax.set_ylim(0, max(values) + 3)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.15, f"{value}\n({pct(value, len(rows))})", ha="center", va="bottom", fontsize=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(VIZ_DIR / "reviewer_gender.png", dpi=220, bbox_inches="tight")
    fig.savefig(VIZ_DIR / "reviewer_gender.pdf", bbox_inches="tight")
    plt.close(fig)

    # Professional level
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    level_items = sorted(levels.items(), key=lambda kv: kv[1], reverse=True)
    labels = [k for k, _ in level_items]
    values = [v for _, v in level_items]
    ax.barh(labels, values, color="#5E8B7E")
    ax.invert_yaxis()
    ax.set_title("Reviewer Professional Level")
    ax.set_xlabel("Count")
    annotate_barh(ax, values)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(VIZ_DIR / "reviewer_professional_level.png", dpi=220, bbox_inches="tight")
    fig.savefig(VIZ_DIR / "reviewer_professional_level.pdf", bbox_inches="tight")
    plt.close(fig)

    # Top disciplines
    fig, ax = plt.subplots(figsize=(8.4, 5.4))
    top_items = sorted(disciplines.items(), key=lambda kv: (-kv[1], kv[0]))[:12]
    labels = [k for k, _ in top_items]
    values = [v for _, v in top_items]
    ax.barh(labels, values, color="#C2B280")
    ax.invert_yaxis()
    ax.set_title("Reviewer Expertise (Top 12 Labels)")
    ax.set_xlabel("Count")
    annotate_barh(ax, values)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(VIZ_DIR / "reviewer_expertise_top12.png", dpi=220, bbox_inches="tight")
    fig.savefig(VIZ_DIR / "reviewer_expertise_top12.pdf", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
