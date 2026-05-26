#!/usr/bin/env python3
"""Fetch domain-core candidate papers from OpenAlex."""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
PIPELINE_DIR = ROOT / "domain_core_pipeline"
DEFAULT_CONFIG = PIPELINE_DIR / "domain_config.json"
DEFAULT_OUTPUT = PIPELINE_DIR / "outputs"
OPENALEX = "https://api.openalex.org"


def request_json(url: str, params: dict | None = None, pause_s: float = 0.1) -> dict:
    if params:
        url = f"{url}?{urllib.parse.urlencode(params, doseq=True)}"
    with urllib.request.urlopen(url) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    time.sleep(pause_s)
    return payload


def load_config(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def invert_abstract(index: dict | None) -> str:
    if not index:
        return ""
    size = 1 + max(max(positions) for positions in index.values())
    tokens = [""] * size
    for token, positions in index.items():
        for pos in positions:
            tokens[pos] = token
    return " ".join(tokens)


def choose_concept(query: str, mailto: str | None) -> dict:
    params = {"search": query, "per-page": 10}
    if mailto:
        params["mailto"] = mailto
    payload = request_json(f"{OPENALEX}/concepts", params)
    results = payload.get("results", [])
    if not results:
        raise RuntimeError(f"No concept found for query: {query}")

    lowered = query.strip().lower()
    for result in results:
        if result.get("display_name", "").strip().lower() == lowered:
            return result
    return results[0]


def fetch_works_for_concept(concept_id: str, per_page: int, sort: str, mailto: str | None, from_year: int | None = None) -> list[dict]:
    params = {
        "filter": f"concepts.id:{concept_id}",
        "sort": sort,
        "per-page": per_page,
    }
    if from_year is not None:
        params["filter"] = f"{params['filter']},from_publication_date:{from_year}-01-01"
    if mailto:
        params["mailto"] = mailto
    payload = request_json(f"{OPENALEX}/works", params)
    return payload.get("results", [])


def normalize_work(domain_slug: str, domain_label: str, concept: dict, work: dict, bucket: str) -> dict:
    best = work.get("best_oa_location") or {}
    primary = work.get("primary_location") or {}
    open_access = work.get("open_access") or {}
    concepts = [item.get("display_name") for item in work.get("concepts", [])[:8] if item.get("display_name")]
    authors = [
        authorship.get("author", {}).get("display_name")
        for authorship in work.get("authorships", [])[:8]
        if authorship.get("author", {}).get("display_name")
    ]
    return {
        "domain_slug": domain_slug,
        "domain_label": domain_label,
        "domain_concept_id": concept.get("id", "").rsplit("/", 1)[-1],
        "domain_concept_name": concept.get("display_name"),
        "bucket": bucket,
        "openalex_id": work.get("id"),
        "title": work.get("display_name") or work.get("title"),
        "doi": work.get("doi"),
        "publication_year": work.get("publication_year"),
        "cited_by_count": work.get("cited_by_count", 0),
        "is_oa": bool(open_access.get("is_oa")),
        "oa_status": open_access.get("oa_status"),
        "oa_url": open_access.get("oa_url") or best.get("pdf_url") or best.get("landing_page_url"),
        "pdf_url": best.get("pdf_url") or primary.get("pdf_url"),
        "landing_page_url": best.get("landing_page_url") or primary.get("landing_page_url"),
        "abstract": invert_abstract(work.get("abstract_inverted_index")),
        "authors": authors,
        "concepts": concepts,
        "source": (best.get("source") or primary.get("source") or {}).get("display_name"),
        "raw": work,
    }


def dedupe(records: list[dict]) -> list[dict]:
    seen: set[str] = set()
    deduped: list[dict] = []
    for record in records:
        key = record["openalex_id"] or record["doi"] or record["title"]
        if not key or key in seen:
            continue
        seen.add(key)
        deduped.append(record)
    return deduped


def filter_records(records: list[dict], must_match_text: list[str] | None) -> list[dict]:
    if not must_match_text:
        return records
    lowered_terms = [term.lower() for term in must_match_text]
    kept = []
    for record in records:
        haystack = " ".join(
            [
                record.get("title", "") or "",
                record.get("abstract", "") or "",
                " ".join(record.get("concepts", [])),
            ]
        ).lower()
        if any(term in haystack for term in lowered_terms):
            kept.append(record)
    return kept


def write_outputs(records: list[dict], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    json_path = output_dir / "domain_core_manifest.json"
    csv_path = output_dir / "domain_core_manifest.csv"

    json_path.write_text(json.dumps(records, indent=2), encoding="utf-8")

    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "domain_slug",
                "domain_label",
                "domain_concept_id",
                "domain_concept_name",
                "bucket",
                "openalex_id",
                "title",
                "doi",
                "publication_year",
                "cited_by_count",
                "is_oa",
                "oa_status",
                "oa_url",
                "pdf_url",
                "landing_page_url",
                "source",
                "authors",
                "concepts",
                "abstract",
            ],
        )
        writer.writeheader()
        for record in records:
            row = dict(record)
            row["authors"] = " | ".join(record["authors"])
            row["concepts"] = " | ".join(record["concepts"])
            row.pop("raw", None)
            writer.writerow(row)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--mailto", type=str, default=None)
    args = parser.parse_args()

    config = load_config(args.config)
    all_records: list[dict] = []
    domain_summary: list[dict] = []

    for domain in config["domains"]:
        concept = choose_concept(domain["concept_query"], args.mailto)
        concept_id = concept["id"].rsplit("/", 1)[-1]

        classic = fetch_works_for_concept(
            concept_id,
            per_page=domain.get("top_cited_n", 10),
            sort="cited_by_count:desc",
            mailto=args.mailto,
        )
        recent = fetch_works_for_concept(
            concept_id,
            per_page=domain.get("recent_n", 8),
            sort="cited_by_count:desc",
            mailto=args.mailto,
            from_year=domain.get("recent_from_year"),
        )

        records = [
            normalize_work(domain["slug"], domain["label"], concept, work, "classic")
            for work in classic
        ] + [
            normalize_work(domain["slug"], domain["label"], concept, work, "recent")
            for work in recent
        ]
        records = dedupe(records)
        records = filter_records(records, domain.get("must_match_text"))
        all_records.extend(records)
        domain_summary.append(
            {
                "domain_slug": domain["slug"],
                "domain_label": domain["label"],
                "concept_name": concept.get("display_name"),
                "concept_id": concept_id,
                "paper_count": len(records),
                "oa_count": sum(1 for record in records if record["is_oa"]),
            }
        )

    write_outputs(all_records, args.output_dir)
    (args.output_dir / "domain_summary.json").write_text(
        json.dumps(domain_summary, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(domain_summary, indent=2))


if __name__ == "__main__":
    main()
