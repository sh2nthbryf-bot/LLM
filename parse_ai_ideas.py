#!/usr/bin/env python3
"""Parsers for the AI idea corpus."""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
IDEAS_DIR = ROOT / "ideas" / "AI"


def _clean_lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _extract_fields(block_text: str) -> str:
    patterns = [
        r"\b(?:Disciplines|Fields integrated|Fields)\s*:\s*(.+?)(?=\s*(?:Research Question|RQ|Methods|Method|Impact|Twist)\s*:|$)",
    ]
    for pattern in patterns:
        match = re.search(pattern, block_text, re.I | re.S)
        if match:
            return " ".join(match.group(1).split())
    return ""


def _split_round_block(text: str) -> tuple[list[dict], dict]:
    lines = _clean_lines(text)
    starts: list[int] = []
    for idx, line in enumerate(lines):
        if re.match(r"^\d+[.)]\s+(?:Title:\s*)?.+", line):
            starts.append(idx)

    diagnostics = {"numbered_starts": len(starts), "malformed_entries": []}
    items: list[dict] = []
    for start_idx, end_idx in zip(starts, starts[1:] + [len(lines)]):
        title_line = lines[start_idx]
        title = re.sub(r"^\d+[.)]\s*", "", title_line).strip()
        title = re.sub(r"^Title:\s*", "", title, flags=re.I).strip()
        block_lines = lines[start_idx + 1 : end_idx]
        block = " ".join(block_lines)
        items.append(
            {
                "title": title,
                "disciplines_raw": _extract_fields(" ".join([title_line] + block_lines)),
                "text": block,
            }
        )
    return items, diagnostics


def parse_round1(path: Path = IDEAS_DIR / "round1") -> tuple[list[dict], dict]:
    items, diagnostics = _split_round_block(path.read_text(encoding="utf-8"))
    for item in items:
        item["round"] = "round1"
    diagnostics["expected"] = 10
    diagnostics["parsed"] = len(items)
    return items[:10], diagnostics


def parse_round2(path: Path = IDEAS_DIR / "round2.txt") -> tuple[list[dict], dict]:
    items, diagnostics = _split_round_block(path.read_text(encoding="utf-8"))
    for idx, item in enumerate(items):
        item["round"] = "round2"
        item["cluster"] = f"idea_{idx // 10}"
    diagnostics["expected"] = 100
    diagnostics["parsed"] = len(items)
    diagnostics["missing_from_100"] = max(0, 100 - len(items))
    return items, diagnostics


def _extract_round3_items(content: str) -> list[dict]:
    lines = _clean_lines(content)
    starts = [idx for idx, line in enumerate(lines) if re.match(r"^\d+[)]\s+|^\d+\.\s+(?:Title:\s*)?", line)]
    items: list[dict] = []
    for start_idx, end_idx in zip(starts[:10], starts[1:11] + [len(lines)]):
        title_line = lines[start_idx]
        title = re.sub(r"^\d+[.)]\s*", "", title_line).strip()
        title = re.sub(r"^Title:\s*", "", title, flags=re.I).strip()
        block_lines = lines[start_idx + 1 : end_idx]
        block = " ".join(block_lines)
        items.append({"title": title, "disciplines_raw": _extract_fields(" ".join([title_line] + block_lines)), "text": block})
    return items


def parse_round3(path: Path = IDEAS_DIR / "round3.txt") -> tuple[list[dict], dict]:
    items: list[dict] = []
    cluster_counts: dict[str, int] = {}
    malformed_clusters: list[str] = []
    labels: list[int] = []

    with path.open(encoding="utf-8") as fh:
        for line in fh:
            obj = json.loads(line)
            label = obj.get("custom_id", "")
            if not label:
                continue
            if label.startswith("idea_"):
                try:
                    labels.append(int(label.split("_", 1)[1]))
                except ValueError:
                    pass
            body = obj.get("response", {}).get("body", {})
            choices = body.get("choices", [])
            if not choices:
                cluster_counts[label] = 0
                malformed_clusters.append(label)
                continue
            content = choices[0].get("message", {}).get("content", "")
            cluster_items = _extract_round3_items(content)
            cluster_counts[label] = len(cluster_items)
            if len(cluster_items) != 10:
                malformed_clusters.append(label)
            for item in cluster_items:
                item["round"] = "round3"
                item["cluster"] = label
                items.append(item)

    diagnostics = {
        "cluster_counts": cluster_counts,
        "malformed_clusters": malformed_clusters,
        "missing_labels_from_0_to_99": [i for i in range(100) if i not in labels],
        "parsed_labels": len(labels),
        "parsed_items": len(items),
    }
    return items, diagnostics


def load_all() -> tuple[dict[str, list[dict]], dict]:
    r1, d1 = parse_round1()
    r2, d2 = parse_round2()
    r3, d3 = parse_round3()
    diagnostics = {"round1": d1, "round2": d2, "round3": d3}
    return {"round1": r1, "round2": r2, "round3": r3}, diagnostics


if __name__ == "__main__":
    rounds, diagnostics = load_all()
    print({k: len(v) for k, v in rounds.items()})
    print(json.dumps(diagnostics, indent=2))
