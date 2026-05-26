#!/usr/bin/env python3
"""Interdisciplinarity and method analysis for the AI idea corpus."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path
from statistics import mean

from parse_ai_ideas import load_all


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
OUTPUT_DIR = ROOT / "analysis_output" / "AI"


DISCIPLINE_FAMILIES = {
    "computer_science_ai": r"\b(AI|artificial intelligence|machine learning|ML|LLM|reinforcement learning|multi-agent|computer vision|robotics|NLP|algorithmic)\b",
    "hci_design": r"\b(HCI|human-computer interaction|interface|UX|UI|co-design|participatory design|interaction design)\b",
    "organization_work_labor": r"\b(organizational psychology|organizational behavior|labor studies|sociology of work|management|workplace|worker|gig|platform labor|union)\b",
    "law_policy_governance": r"\b(law|legal|policy|governance|regulation|constitutional|rights|liability|compliance|collective bargaining)\b",
    "social_theory_critical": r"\b(sociology|critical race theory|feminist|intersectional|postcolonial|political economy|STS|science and technology studies|data colonialism)\b",
    "psychology_cognition": r"\b(psychology|cognitive science|behavioral economics|trust|emotion|affective computing|motivation|obedience|charisma)\b",
    "communication_linguistics": r"\b(communication|linguistics|sociolinguistics|discourse|narrative|rhetoric|multilingual|voice)\b",
    "economics_development": r"\b(economics|economic geography|development|trade law|fiscal|tax|market|productivity|social insurance)\b",
}


METHOD_CATEGORIES = {
    "computational_text_network": r"\b(NLP|language model|LLM|embedding|semantic|citation|network|graph|topic model|linguistic analysis|speech feature)\b",
    "experimental_neuro_behavioral": r"\b(experiment|behavioral|survey|EEG|HRV|EDA|biometric|emotion diaries|lab study|simulation)\b",
    "causal_quasi_experimental": r"\b(causal|difference-in-differences|diff-in-diff|synthetic control|event study|quasi-experiment|matched|mediation)\b",
    "intervention_system_design": r"\b(prototype|design|co-design|dashboard|interface|tool|system|agent|plugin|bot|A/B test|field experiment)\b",
    "qualitative_historical": r"\b(interview|ethnograph|case stud|fieldwork|comparative legal analysis|doctrinal review|archival|historical)\b",
    "policy_governance_ethics": r"\b(ethics|governance|rights|fairness|accountability|policy|regulation|liability|justice)\b",
    "geospatial_mobility_global": r"\b(global|cross-national|country|migration|global south|cross-border|regional|trade|jurisdiction)\b",
}


METHOD_FAMILY_PATTERNS = {
    "nlp_text_analysis": r"\b(NLP|natural language processing|text analysis|linguistic analysis|speech feature|discourse analysis|transformer|embedding|topic model)\b",
    "network_analysis": r"\b(network analysis|graph|centrality|community detection|multilayer network|brokerage|topology)\b",
    "causal_inference": r"\b(causal|difference-in-differences|diff-in-diff|synthetic control|instrumental variable|event study|matched|mediation)\b",
    "experiments_rct": r"\b(experiment|experimental|randomized|RCT|A/B test|lab study|field experiment|vignette|tabletop simulation)\b",
    "surveys_psychometrics": r"\b(survey|Likert|self-report|psychological safety|trust measurement|diary|micro-survey)\b",
    "interviews_ethnography": r"\b(interview|ethnograph|fieldwork|qualitative|stakeholder workshop|participatory design|co-design workshop)\b",
    "neuro_physiology": r"\b(EEG|HRV|EDA|biometric|physiological|facial affect|wearable|GSR)\b",
    "time_series_dynamic_models": r"\b(longitudinal|time-series|dynamic|trajectory|panel|survival analysis|hazard)\b",
    "agent_based_simulation": r"\b(simulation|agent-based|reinforcement learning|optimization|game-theoretic|CGE|scenario testing)\b",
    "hci_systems_tools": r"\b(interface|dashboard|tool|system|assistant|agent|bot|prototype|platform|telemetry)\b",
    "historical_archival": r"\b(historical|archival|precedent|comparative legal analysis|doctrinal review)\b",
    "geospatial_mobility": r"\b(cross-national|global|country|regional|jurisdiction|trade|migration|global south)\b",
}


def split_disciplines(raw: str) -> list[str]:
    return [part.strip(" -") for part in re.split(r"\s*(?:\+|×|x|X|/)\s*", raw or "") if part.strip()]


def item_text(item: dict) -> str:
    return " ".join(part for part in [item.get("title", ""), item.get("disciplines_raw", ""), item.get("text", "")] if part)


def discipline_hits(item: dict) -> list[str]:
    raw_parts = split_disciplines(item.get("disciplines_raw", ""))
    hits = set(raw_parts)
    text = item_text(item)
    for name, pattern in DISCIPLINE_FAMILIES.items():
        if re.search(pattern, text, re.I):
            hits.add(name)
    return sorted(hits)


def summarize_interdisciplinarity(rounds: dict[str, list[dict]]) -> dict:
    summary = {}
    for round_name, items in rounds.items():
        discipline_lists = [discipline_hits(item) for item in items]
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
            "individual": r"\b(worker|employee|developer|manager|contributor|annotator|personality|trust|emotion)\b",
            "team_project": r"\b(team|organization|project|workplace|collaboration|human-AI team|collective)\b",
            "institution_system": r"\b(platform|policy|law|market|global|state|institution|governance|regulation)\b",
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


def summarize_method_families(rounds: dict[str, list[dict]]) -> tuple[dict, list[dict]]:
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
    return f"""# AI Idea Corpus Analysis

## Corpus Diagnostics

- Round 1 ideas parsed: {r1['count']}
- Round 2 ideas parsed: {r2['count']}
- Round 3 ideas parsed: {r3['count']}
- Round 2 numbered starts: {diagnostics['round2'].get('numbered_starts')}
- Round 3 malformed clusters: {diagnostics['round3'].get('malformed_clusters', [])}
- Round 3 missing parent labels from 0-99: {diagnostics['round3'].get('missing_labels_from_0_to_99', [])}

## Interdisciplinarity Pattern

- Round 1 average inferred/named field count per idea: {r1['discipline_count_avg']:.2f}
- Round 2 average inferred/named field count per idea: {r2['discipline_count_avg']:.2f}
- Round 3 average inferred/named field count per idea: {r3['discipline_count_avg']:.2f}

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
