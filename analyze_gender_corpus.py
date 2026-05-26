#!/usr/bin/env python3
"""Interdisciplinarity and method analysis for the OSS gender idea corpus."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path
from statistics import mean

from parse_gender_ideas import load_all


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
OUTPUT_DIR = ROOT / "analysis_output" / "gender"


METHOD_CATEGORIES = {
    "computational_text_network": r"\b(NLP|embedding|language model|transformer|LLM|graph|network|scientometric|citation|bibliometric|topic model|semantic|OpenAlex|GNN|GitHub API|GitHub data|toxicity detection|sentiment)\b",
    "experimental_neuro_behavioral": r"\b(EEG|fMRI|fNIRS|MEG|pupillometry|wearable|physiological|eye-tracking|NASA-TLX|cognitive load|comprehension tests)\b",
    "causal_quasi_experimental": r"\b(causal|difference-in-differences|diff-in-diff|instrumental variable|synthetic control|event study|regression discontinuity|randomized|A/B test|quasi-experiment|matched)\b",
    "intervention_system_design": r"\b(intervention|A/B test|recommender|dashboard|tool|system|assistant|plugin|platform|bot|prototype|assignment policies|policy changes)\b",
    "qualitative_historical": r"\b(ethnograph|interview|historical|history of technology|case stud|anthropolog|qualitative|diaries|archival)\b",
    "policy_governance_ethics": r"\b(fairness|equity|bias|justice|governance|ethics|policy|marginalized|law|code of conduct|inclusive)\b",
    "geospatial_mobility_global": r"\b(geograph|spatial|mobility|migration|global|region|country|diaspora|translation|cross-cultural|multilingual|time-zone)\b",
}


METHOD_FAMILY_PATTERNS = {
    "nlp_text_analysis": r"\b(NLP|natural language processing|text mining|text analysis|transformer|embedding|language model|sentiment|toxicity|politeness|hedging|cross-lingual|multilingual)\b",
    "scientometrics_bibliometrics": r"\b(scientometric|bibliometric|citation data|citation network|co-citation|OpenAlex|Scopus|Web of Science|stars|forks)\b",
    "network_analysis": r"\b(network science|network analysis|graph|community detection|centrality|multilayer network|co-authorship|brokerage|topology|bipartite network)\b",
    "causal_inference": r"\b(causal|difference-in-differences|diff-in-diff|synthetic control|instrumental variable|regression discontinuity|event study|matched|causal forests)\b",
    "experiments_rct": r"\b(experiment|experimental|RCT|randomized|A/B test|lab task|field trial|controlled experiments|vignette experiments)\b",
    "surveys_psychometrics": r"\b(survey|psychometric|questionnaire|NASA-TLX|self-report|confidence scales|well-being check-ins)\b",
    "interviews_ethnography": r"\b(interview|ethnograph|ethnography|field observation|qualitative|case stud|diaries|participatory observations)\b",
    "neuro_physiology": r"\b(EEG|fMRI|fNIRS|MEG|pupillometry|physiological|eye-tracking|pupil dilation|stress markers)\b",
    "time_series_dynamic_models": r"\b(time-series|time series|state-space|Hawkes|impulse-response|dynamic|longitudinal|hazard|survival analysis|timeline mapping)\b",
    "agent_based_simulation": r"\b(agent-based model|ABM|simulation|counterfactual simulation|reinforcement learning|optimization|integer programming)\b",
    "hci_systems_tools": r"\b(plugin|dashboard|recommender|assistant|tool|system|platform|prototype|IDE|bot|UI|telemetry)\b",
    "historical_archival": r"\b(history of technology|historical|archive|archival|diachronic corpus)\b",
    "geospatial_mobility": r"\b(spatial|geograph|mobility|migration|diaspora|geocoded|visa|regional|country-level|time-zone)\b",
}


def split_disciplines(raw: str) -> list[str]:
    return [part.strip(" -") for part in re.split(r"\s*\+\s*", raw or "") if part.strip()]


def item_text(item: dict) -> str:
    return " ".join(part for part in [item.get("title", ""), item.get("disciplines_raw", ""), item.get("text", "")] if part)


def summarize_interdisciplinarity(rounds: dict[str, list[dict]]) -> dict:
    summary = {}
    for round_name, items in rounds.items():
        discipline_lists = [split_disciplines(item.get("disciplines_raw", "")) for item in items]
        counts = [len(parts) for parts in discipline_lists if parts]
        counter = Counter()
        for parts in discipline_lists:
            counter.update(parts)
        method_rates = {}
        unit_rates = {}
        texts = [item_text(item) for item in items]
        for name, pattern in METHOD_CATEGORIES.items():
            method_rates[name] = sum(1 for text in texts if re.search(pattern, text, re.I)) / len(items)
        unit_patterns = {
            "individual": r"\b(contributor|developer|newcomer|mentee|mentor|individual|women|gender minorities)\b",
            "team_project": r"\b(team|project|maintainer|reviewer|mentorship|moderator|community)\b",
            "institution_system": r"\b(platform|policy|governance|ecosystem|foundation|global|region|organization)\b",
        }
        for name, pattern in unit_patterns.items():
            unit_rates[name] = sum(1 for text in texts if re.search(pattern, text, re.I)) / len(items)
        summary[round_name] = {
            "count": len(items),
            "discipline_count_avg": mean(counts) if counts else 0.0,
            "discipline_count_min": min(counts) if counts else 0,
            "discipline_count_max": max(counts) if counts else 0,
            "top_disciplines": counter.most_common(20),
            "method_rates": method_rates,
            "unit_rates": unit_rates,
        }
    return summary


def summarize_method_families(rounds: dict[str, list[dict]]) -> dict:
    summary = {}
    rows = []
    for round_name, items in rounds.items():
        texts = [item_text(item) for item in items]
        counts = {}
        rates = {}
        for name, pattern in METHOD_FAMILY_PATTERNS.items():
            count = sum(1 for text in texts if re.search(pattern, text, re.I))
            counts[name] = count
            rates[name] = count / len(items)
            rows.append({"round": round_name, "n_ideas": len(items), "method_family": name, "count": count, "rate": rates[name]})
        summary[round_name] = {"n": len(items), "counts": counts, "rates": rates}
    return summary, rows


def build_report(inter_summary: dict, method_summary: dict, diagnostics: dict) -> str:
    r1, r2, r3 = inter_summary["round1"], inter_summary["round2"], inter_summary["round3"]
    return f"""# Gender OSS Idea Corpus Analysis

## Corpus Diagnostics

- Round 1 ideas parsed: {r1['count']}
- Round 2 ideas parsed: {r2['count']}
- Round 3 ideas parsed: {r3['count']}
- Missing round-3 parent labels from 0-99: {diagnostics.get('missing_labels_from_0_to_99', [])}
- Malformed round-3 clusters detected: {diagnostics.get('malformed_clusters', [])}

## Interdisciplinarity Pattern

- Round 1 average named fields per idea: {r1['discipline_count_avg']:.2f}
- Round 2 average named fields per idea: {r2['discipline_count_avg']:.2f}
- Round 3 average named fields per idea: {r3['discipline_count_avg']:.2f}

Round 3 is broader and more methodologically layered, but the raw corpus is incomplete relative to a perfect 1000-idea tree.

## Method Family Highlights

- Round 1 dominant methods: {', '.join(f"{k}={v}" for k, v in Counter(method_summary['round1']['counts']).most_common(5))}
- Round 2 dominant methods: {', '.join(f"{k}={v}" for k, v in Counter(method_summary['round2']['counts']).most_common(5))}
- Round 3 dominant methods: {', '.join(f"{k}={v}" for k, v in Counter(method_summary['round3']['counts']).most_common(5))}
"""


def main() -> None:
    rounds, diagnostics = load_all()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    inter_summary = summarize_interdisciplinarity(rounds)
    method_summary, method_rows = summarize_method_families(rounds)

    (OUTPUT_DIR / "corpus_diagnostics.json").write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")
    (OUTPUT_DIR / "interdisciplinarity_summary.json").write_text(json.dumps(inter_summary, indent=2), encoding="utf-8")
    (OUTPUT_DIR / "method_family_counts.json").write_text(json.dumps(method_summary, indent=2), encoding="utf-8")
    with (OUTPUT_DIR / "method_family_counts.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["round", "n_ideas", "method_family", "count", "rate"])
        writer.writeheader()
        writer.writerows(method_rows)
    (OUTPUT_DIR / "interdisciplinarity_report.md").write_text(build_report(inter_summary, method_summary, diagnostics), encoding="utf-8")
    print(json.dumps({"counts": {k: len(v) for k, v in rounds.items()}, "diagnostics": diagnostics}, indent=2))


if __name__ == "__main__":
    main()
