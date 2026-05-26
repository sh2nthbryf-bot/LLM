#!/usr/bin/env python3
"""Parse selected gender-OSS paper PDFs and review PDFs."""

from __future__ import annotations

import csv
import json
import re
import subprocess
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from pypdf import PdfReader


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
IDEAS_DIR = ROOT / "ideas" / "gender"
PDF_DIR = IDEAS_DIR / "pdfs"
REVIEW_DIR = IDEAS_DIR / "reviews"
OUTPUT_DIR = ROOT / "analysis_output" / "gender_selected"

PROMOTIONAL_WORDS = {
    "groundbreaking",
    "innovative",
    "compelling",
    "transformative",
    "urgent",
    "rigorous",
    "rigor",
    "novel",
    "cutting-edge",
    "pioneering",
    "remarkable",
    "powerful",
    "high-stakes",
}


def pdf_text(path: Path) -> str:
    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    text = "\n".join(pages)
    return text.replace("\x00", " ").replace("\u000c", "\n")


def pdftotext_text(path: Path) -> str:
    proc = subprocess.run(
        ["pdftotext", str(path), "-"],
        check=True,
        capture_output=True,
        text=True,
    )
    return proc.stdout


def clean_space(text: str) -> str:
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def slugify_title(title: str) -> str:
    base = title.lower()
    base = re.sub(r"[^a-z0-9]+", "_", base)
    return base.strip("_")


def file_key(path: Path) -> str:
    name = path.name.lower()
    name = name.replace(".pdf.pdf", ".pdf")
    name = re.sub(r"\s*\(\d+\)", "", name)
    name = re.sub(r"\.pdf$", "", name)
    return name


def promotional_count(text: str) -> dict:
    lowered = text.lower()
    counts = {word: len(re.findall(rf"\b{re.escape(word)}\b", lowered)) for word in PROMOTIONAL_WORDS}
    counts = {k: v for k, v in counts.items() if v > 0}
    return {
        "promotional_total": sum(counts.values()),
        "promotional_unique": len(counts),
        "promotional_counts": counts,
    }


def join_title_lines(lines: list[str], start_idx: int) -> str:
    parts = []
    for idx in range(start_idx, min(len(lines), start_idx + 4)):
        line = lines[idx].strip()
        if not line:
            break
        if line in {"1 Version", "2 Versions"} and not parts:
            continue
        if line.startswith(("Keywords:", "Abstract:", "Introduction", "Methods", "Potential Impact", "(/pdf?", "Huilian Sophie Qiu", "Edit")):
            break
        if "/profile?id=" in line:
            break
        parts.append(line)
    return " ".join(parts).strip()


def extract_sections(text: str) -> dict[str, str]:
    labels = ["Keywords", "Abstract", "Introduction", "Methods", "Potential Impact", "Results", "Conclusion"]
    hits = []
    for label in labels:
        m = re.search(rf"(?m)^(?:{re.escape(label)}\s*:?\s*$|{re.escape(label)}\s*:\s*)", text)
        if m:
            hits.append((m.start(), label))
    hits.sort()
    sections = {}
    for idx, (start, label) in enumerate(hits):
        end = hits[idx + 1][0] if idx + 1 < len(hits) else len(text)
        chunk = text[start:end].strip()
        chunk = re.sub(rf"^{re.escape(label)}\s*:?\s*", "", chunk, count=1).strip()
        sections[label.lower().replace(" ", "_")] = chunk
    return sections


def parse_idea_pdf(path: Path) -> dict:
    text = clean_space(pdftotext_text(path))
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    title_idx = 0
    if lines and lines[0].startswith("Title:"):
        title = join_title_lines(lines, 0)
    else:
        title = join_title_lines(lines, title_idx) if lines else path.stem
    title = re.sub(r"^Title:\s*", "", title).strip()
    sections = extract_sections(text)
    keywords = ""
    if "keywords" in sections:
        keywords = sections["keywords"].split("\n", 1)[0].strip()
    abstract = sections.get("abstract", "")
    if not abstract:
        m = re.search(r"Abstract:\s*(.+?)(?=\n(?:Submission Number|Filter by reply type|Keywords|Introduction)\b)", text, re.S)
        if m:
            abstract = clean_space(m.group(1))
    promo = promotional_count(text)
    return {
        "file_name": path.name,
        "file_key": file_key(path),
        "title": title,
        "title_slug": slugify_title(title),
        "keywords": keywords,
        "abstract": abstract,
        "sections": sections,
        "full_text": text,
        **promo,
    }


REVIEW_FIELD_PATTERNS = [
    "Rating",
    "Confidence",
    "Paper Summary",
    "Strengths",
    "Weaknesses",
    "Interdisciplinarity Level",
    "Interdisciplinarity Comments",
    "Feasibility",
    "Feasibility Comments",
    "Novelty",
    "Excitement",
    "Surprise",
    "Surprise Comments",
    "Gender",
    "Your Discipline",
    "Professional Level",
]


def parse_review_block(block: str) -> dict:
    out = {}
    for idx, field in enumerate(REVIEW_FIELD_PATTERNS):
        pattern = rf"{re.escape(field)}:\s*(.+?)(?=\n(?:{'|'.join(re.escape(f) for f in REVIEW_FIELD_PATTERNS[idx+1:])})\:|\nAbout OpenReview|\Z)"
        m = re.search(pattern, block, re.S)
        if m:
            out[field.lower().replace(" ", "_")] = clean_space(m.group(1))
    rating_text = out.get("rating", "")
    rating_num = None
    if rating_text:
        m = re.match(r"(\d+)", rating_text)
        if m:
            rating_num = int(m.group(1))
    out["rating_numeric"] = rating_num
    feas_text = out.get("feasibility", "")
    feas_num = None
    if feas_text:
        m = re.match(r"(\d+)", feas_text)
        if m:
            feas_num = int(m.group(1))
    out["feasibility_numeric"] = feas_num
    for key in ["novelty", "excitement", "surprise", "confidence"]:
        txt = out.get(key, "")
        num = None
        if txt:
            m = re.match(r"(\d+)", txt)
            if m:
                num = int(m.group(1))
        out[f"{key}_numeric"] = num
    return out


def parse_review_pdf(path: Path) -> dict:
    text = clean_space(pdftotext_text(path))
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    title = ""
    submission_number = None
    pdf_link_idx = next((i for i, line in enumerate(lines) if line.startswith("(/pdf?")), None)
    if pdf_link_idx is not None:
        first_title_line = None
        for back in range(pdf_link_idx - 1, -1, -1):
            cand = lines[back]
            if cand.startswith(("Back to Program Chair Console", "Search articles", "OpenReview.net", "Notifications", "Activity", "Tasks")):
                continue
            if "/profile?id=" in cand or cand == "Edit":
                continue
            first_title_line = back
            break
        if first_title_line is not None:
            while first_title_line - 1 >= 0:
                prev = lines[first_title_line - 1]
                if prev in {"2 Versions", "1 Version"}:
                    first_title_line -= 1
                    continue
                if prev.startswith(("Back to Program Chair Console", "Search articles", "OpenReview.net", "Notifications", "Activity", "Tasks")):
                    break
                if prev.startswith(("Keywords:", "Abstract:", "Submission Number:")) or "/profile?id=" in prev or prev == "Edit":
                    break
                first_title_line -= 1
            title = join_title_lines(lines, first_title_line)
    for i, line in enumerate(lines):
        if line.startswith("Submission Number:"):
            m = re.search(r"Submission Number:\s*(\d+)", line)
            if m:
                submission_number = int(m.group(1))
            break

    blocks = re.split(r"(?=Official Review by Reviewer )", text)
    reviews = []
    for block in blocks:
        if "Official Review by Reviewer" not in block:
            continue
        reviewer_match = re.search(r"Official Review by Reviewer\s+([^\s(]+)", block)
        heading_match = re.search(r"\n([^\n]+)\nOfficial Review by Reviewer", block)
        review = {
            "reviewer_id": reviewer_match.group(1) if reviewer_match else "",
            "review_heading": heading_match.group(1).strip() if heading_match else "",
        }
        review.update(parse_review_block(block))
        reviews.append(review)
    return {
        "file_name": path.name,
        "file_key": file_key(path),
        "title": title,
        "submission_number": submission_number,
        "n_reviews": len(reviews),
        "reviews": reviews,
        "full_text": text,
    }


def pair_records(ideas: list[dict], review_docs: list[dict]) -> list[dict]:
    review_by_key = {r["file_key"]: r for r in review_docs}
    pairs = []
    for idea in ideas:
        review_doc = review_by_key.get(idea["file_key"])
        pairs.append(
            {
                "file_key": idea["file_key"],
                "idea_file": idea["file_name"],
                "review_file": review_doc["file_name"] if review_doc else "",
                "idea_title": idea["title"],
                "review_title": review_doc["title"] if review_doc else "",
                "submission_number": review_doc["submission_number"] if review_doc else None,
                "n_reviews": review_doc["n_reviews"] if review_doc else 0,
                "promotional_total": idea["promotional_total"],
                "promotional_unique": idea["promotional_unique"],
            }
        )
    return pairs


def duplicate_groups(ideas: list[dict]) -> list[dict]:
    groups = []
    used = set()
    for i, a in enumerate(ideas):
        if i in used:
            continue
        group = [a]
        for j in range(i + 1, len(ideas)):
            b = ideas[j]
            sim = SequenceMatcher(None, a["title"].lower(), b["title"].lower()).ratio()
            if sim >= 0.82:
                group.append(b)
                used.add(j)
        used.add(i)
        if len(group) > 1:
            group = sorted(group, key=lambda x: x["promotional_total"])
            groups.append(
                {
                    "canonical_title": group[0]["title"],
                    "members": [
                        {
                            "file_name": g["file_name"],
                            "title": g["title"],
                            "promotional_total": g["promotional_total"],
                            "promotional_unique": g["promotional_unique"],
                        }
                        for g in group
                    ],
                }
            )
    return groups


def write_outputs(ideas: list[dict], review_docs: list[dict], pairs: list[dict], dupes: list[dict]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    (OUTPUT_DIR / "idea_pdfs.json").write_text(json.dumps(ideas, indent=2), encoding="utf-8")
    (OUTPUT_DIR / "review_pdfs.json").write_text(json.dumps(review_docs, indent=2), encoding="utf-8")
    (OUTPUT_DIR / "idea_review_pairs.json").write_text(json.dumps(pairs, indent=2), encoding="utf-8")
    (OUTPUT_DIR / "duplicate_idea_groups.json").write_text(json.dumps(dupes, indent=2), encoding="utf-8")

    with (OUTPUT_DIR / "idea_pdfs.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["file_name", "file_key", "title", "title_slug", "keywords", "promotional_total", "promotional_unique"],
        )
        writer.writeheader()
        for row in ideas:
            writer.writerow({k: row.get(k, "") for k in writer.fieldnames})

    review_rows = []
    for doc in review_docs:
        for idx, review in enumerate(doc["reviews"], start=1):
            review_rows.append(
                {
                    "file_name": doc["file_name"],
                    "file_key": doc["file_key"],
                    "title": doc["title"],
                    "submission_number": doc["submission_number"],
                    "review_index": idx,
                    "reviewer_id": review.get("reviewer_id", ""),
                    "review_heading": review.get("review_heading", ""),
                    "rating": review.get("rating", ""),
                    "rating_numeric": review.get("rating_numeric"),
                    "confidence": review.get("confidence", ""),
                    "confidence_numeric": review.get("confidence_numeric"),
                    "feasibility": review.get("feasibility", ""),
                    "feasibility_numeric": review.get("feasibility_numeric"),
                    "novelty": review.get("novelty", ""),
                    "novelty_numeric": review.get("novelty_numeric"),
                    "excitement": review.get("excitement", ""),
                    "excitement_numeric": review.get("excitement_numeric"),
                    "surprise": review.get("surprise", ""),
                    "surprise_numeric": review.get("surprise_numeric"),
                    "interdisciplinarity_level": review.get("interdisciplinarity_level", ""),
                    "interdisciplinarity_comments": review.get("interdisciplinarity_comments", ""),
                    "paper_summary": review.get("paper_summary", ""),
                    "strengths": review.get("strengths", ""),
                    "weaknesses": review.get("weaknesses", ""),
                    "gender": review.get("gender", ""),
                    "your_discipline": review.get("your_discipline", ""),
                    "professional_level": review.get("professional_level", ""),
                }
            )
    with (OUTPUT_DIR / "review_rows.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(review_rows[0].keys()))
        writer.writeheader()
        writer.writerows(review_rows)

    report_lines = [
        "# Gender Selected Ideas and Reviews Parsing",
        "",
        f"- Idea PDFs parsed: {len(ideas)}",
        f"- Review PDFs parsed: {len(review_docs)}",
        f"- Total official reviews parsed: {len(review_rows)}",
        "",
        "## Duplicate / near-duplicate idea groups",
        "",
    ]
    for group in dupes:
        report_lines.append(f"- {group['canonical_title']}")
        for member in group["members"]:
            report_lines.append(
                f"  - {member['file_name']}: promotional_total={member['promotional_total']}, promotional_unique={member['promotional_unique']}"
            )
    (OUTPUT_DIR / "parse_report.md").write_text("\n".join(report_lines), encoding="utf-8")


def main() -> None:
    ideas = [parse_idea_pdf(path) for path in sorted(PDF_DIR.glob("*.pdf"))]
    reviews = [parse_review_pdf(path) for path in sorted(REVIEW_DIR.glob("*.pdf"))]
    pairs = pair_records(ideas, reviews)
    dupes = duplicate_groups(ideas)
    write_outputs(ideas, reviews, pairs, dupes)
    summary = {
        "idea_pdfs": len(ideas),
        "review_pdfs": len(reviews),
        "total_reviews": sum(doc["n_reviews"] for doc in reviews),
        "duplicate_groups": dupes,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
