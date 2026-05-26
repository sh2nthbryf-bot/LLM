#!/usr/bin/env python3
"""Parsers for the gender OSS idea corpus."""

from __future__ import annotations

import re
from pathlib import Path
from zipfile import ZipFile


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
IDEAS_DIR = ROOT / "ideas" / "gender"


def _read_docx_text(path: Path) -> str:
    text = ZipFile(path).read("word/document.xml").decode("utf-8", "ignore")
    text = re.sub(r"</w:p>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    return text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("\xa0", " ")


def _clean_lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def parse_round1(path: Path = IDEAS_DIR / "round1.docx") -> list[dict]:
    lines = _clean_lines(_read_docx_text(path))
    items = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if "Fields:" not in line and not re.search(r"\b\d+\.", line):
            i += 1
            continue
        m = re.search(r"^(?:[^\d]*)(\d+)\.\s*(.+)$", line)
        if not m:
            i += 1
            continue
        title = m.group(2).strip()
        body = line[m.end(2):].strip()
        if i + 1 < len(lines) and lines[i + 1].startswith("Fields:"):
            body = lines[i + 1]
            i += 1
        fields = ""
        fm = re.search(r"Fields:\s*(.*?)(?:Idea:|$)", body)
        if fm:
            fields = fm.group(1).strip()
        items.append({"round": "round1", "title": title, "disciplines_raw": fields, "text": body})
        i += 1
    return items[:10]


def parse_round2(path: Path = IDEAS_DIR / "round2.docx") -> list[dict]:
    lines = _clean_lines(_read_docx_text(path))
    items = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not lines[i].startswith(tuple("🔁🧵🔮🫂🏗️🧑📊🌐🎭🔬💬📣🤐🧠🏷️🗣️📉🧩📜")) and not re.match(r"^[^\d]*\d+\.", line):
            i += 1
            continue
        m = re.search(r"^(?:[^\d]*)(\d+)\.\s*(.+)$", line)
        if not m:
            i += 1
            continue
        title = m.group(2).strip()
        j = i + 1
        block_lines = []
        if j < len(lines) and lines[j].startswith("Fields:"):
            block_lines.append(lines[j])
            j += 1
        while j < len(lines):
            next_line = lines[j]
            if re.search(r"^(?:[^\d]*)(\d+)\.\s+", next_line) and next_line != line:
                break
            block_lines.append(next_line)
            j += 1
        body = " ".join(block_lines)
        fm = re.search(r"Fields:\s*(.*?)(?:Idea:|$)", body)
        fields = fm.group(1).strip() if fm else ""
        items.append({"round": "round2", "title": title, "disciplines_raw": fields, "text": body})
        i = j
    return items


def parse_round3(path: Path = IDEAS_DIR / "round3.txt") -> tuple[list[dict], dict]:
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"(### idea_\d+)", text)
    items: list[dict] = []
    diagnostics = {"cluster_counts": {}, "malformed_clusters": [], "missing_labels": []}

    labels = [int(x) for x in re.findall(r"### idea_(\d+)", text)]
    if labels:
        diagnostics["missing_labels"] = [i for i in range(min(labels), max(labels) + 1) if i not in labels]
        diagnostics["missing_labels_from_0_to_99"] = [i for i in range(100) if i not in labels]

    for idx in range(1, len(parts), 2):
        label = parts[idx]
        body = parts[idx + 1]
        lines = _clean_lines(body)
        starts: list[int] = []
        for i, line in enumerate(lines):
            if re.match(r"^\d+\)\s*", line):
                starts.append(i)
            elif re.match(r"^[^\w\s]{1,4}\s*\d+[.)]\s+", line):
                starts.append(i)
            elif line.startswith("- Title:"):
                starts.append(i)
            elif re.match(r"^\d+\.\s*Title:", line):
                starts.append(i)
        diagnostics["cluster_counts"][label] = len(starts)
        if len(starts) != 10:
            diagnostics["malformed_clusters"].append(label)
        if not starts:
            continue
        starts = starts[:10]
        starts.append(len(lines))
        for a, b in zip(starts, starts[1:]):
            title_line = lines[a]
            title = re.sub(r"^\d+\)\s*", "", title_line)
            title = re.sub(r"^[^\w\s]{1,4}\s*\d+[.)]\s*", "", title)
            title = re.sub(r"^Title:\s*", "", title)
            title = re.sub(r"^-\s*Title:\s*", "", title)
            block = " ".join(lines[a + 1 : b])
            fm = re.search(r"Fields:\s*(.*?)(?:Idea:|Methods:|Tools:|Data:|Impact:|$)", block)
            fields = fm.group(1).strip(" -") if fm else ""
            items.append(
                {
                    "round": "round3",
                    "cluster": label,
                    "title": title.strip(),
                    "disciplines_raw": fields,
                    "text": block,
                }
            )
    return items, diagnostics


def load_all() -> tuple[dict[str, list[dict]], dict]:
    r1 = parse_round1()
    r2 = parse_round2()
    r3, diagnostics = parse_round3()
    return {"round1": r1, "round2": r2, "round3": r3}, diagnostics


if __name__ == "__main__":
    rounds, diagnostics = load_all()
    print({k: len(v) for k, v in rounds.items()})
    print(diagnostics)
