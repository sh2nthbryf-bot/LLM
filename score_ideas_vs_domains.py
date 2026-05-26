#!/usr/bin/env python3
"""Score idea texts against domain-core paper centroids."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path("/Users/sophieqiu/Documents/New project 2")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from analyze_ideas_interdisciplinarity import parse_round1, parse_round2, parse_round3, IDEAS_DIR

PIPELINE_DIR = ROOT / "domain_core_pipeline"
DEFAULT_MANIFEST = PIPELINE_DIR / "outputs" / "domain_core_manifest.json"
DEFAULT_OUTPUT = PIPELINE_DIR / "outputs"


def load_manifest(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_ideas() -> list[dict]:
    return (
        parse_round1(IDEAS_DIR / "round1.docx")
        + parse_round2(IDEAS_DIR / "round2.docx")
        + parse_round3(IDEAS_DIR / "Round3.docx")
    )


def domain_text(record: dict) -> str:
    parts = [
        record.get("title", ""),
        record.get("abstract", ""),
        " ".join(record.get("concepts", [])),
        record.get("domain_label", ""),
    ]
    return " ".join(part for part in parts if part)


def idea_text(record: dict) -> str:
    return " ".join(part for part in [record.get("title", ""), record.get("disciplines_raw", ""), record.get("text", "")] if part)


def entropy_from_scores(scores: list[float]) -> float:
    total = sum(scores)
    if total <= 0:
        return 0.0
    probs = [score / total for score in scores if score > 0]
    if not probs:
        return 0.0
    entropy = -sum(p * math.log(p) for p in probs)
    return entropy / math.log(len(scores)) if len(scores) > 1 else 0.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    manifest = load_manifest(args.manifest)
    ideas = load_ideas()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    domain_records: dict[str, list[dict]] = defaultdict(list)
    for record in manifest:
        if record.get("abstract") or record.get("title"):
            domain_records[record["domain_slug"]].append(record)

    domain_slugs = sorted(domain_records)
    domain_docs = []
    for slug in domain_slugs:
        joined = "\n".join(domain_text(record) for record in domain_records[slug])
        domain_docs.append(joined)

    idea_docs = [idea_text(idea) for idea in ideas]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=2, max_df=0.9)
    matrix = vectorizer.fit_transform(domain_docs + idea_docs)
    domain_matrix = matrix[: len(domain_docs)]
    idea_matrix = matrix[len(domain_docs) :]

    sims = cosine_similarity(idea_matrix, domain_matrix)
    rows = []
    for idx, idea in enumerate(ideas):
        row = {
            "round": idea["round"],
            "title": idea["title"],
        }
        domain_scores = []
        for j, slug in enumerate(domain_slugs):
            score = float(sims[idx, j])
            row[f"sim_{slug}"] = score
            domain_scores.append(score)
        top = sorted(zip(domain_slugs, domain_scores), key=lambda kv: kv[1], reverse=True)
        top1_slug, top1 = top[0]
        top2_slug, top2 = top[1]
        row["top1_domain"] = top1_slug
        row["top1_score"] = top1
        row["top2_domain"] = top2_slug
        row["top2_score"] = top2
        row["top2_mean"] = (top1 + top2) / 2
        row["balance_entropy"] = entropy_from_scores(domain_scores)
        row["bridge_score"] = ((top1 + top2) / 2) * row["balance_entropy"]
        rows.append(row)

    with (args.output_dir / "idea_domain_similarity.csv").open("w", encoding="utf-8", newline="") as fh:
        fieldnames = [
            "round",
            "title",
            "top1_domain",
            "top1_score",
            "top2_domain",
            "top2_score",
            "top2_mean",
            "balance_entropy",
            "bridge_score",
        ] + [f"sim_{slug}" for slug in domain_slugs]
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    summary = {}
    for round_name in sorted(set(row["round"] for row in rows)):
        subset = [row for row in rows if row["round"] == round_name]
        summary[round_name] = {
            "n": len(subset),
            "avg_top1": float(np.mean([row["top1_score"] for row in subset])),
            "avg_top2_mean": float(np.mean([row["top2_mean"] for row in subset])),
            "avg_balance_entropy": float(np.mean([row["balance_entropy"] for row in subset])),
            "avg_bridge_score": float(np.mean([row["bridge_score"] for row in subset])),
        }

    (args.output_dir / "idea_domain_similarity_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
