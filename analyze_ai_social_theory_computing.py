#!/usr/bin/env python3
"""Social theory diversity and computing integration for the AI corpus."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

from parse_ai_ideas import load_all


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
OUTPUT_DIR = ROOT / "analysis_output" / "AI"


SOCIAL_THEORY_FAMILIES = {
    "organizational_leadership_theory": [r"\bleadership\b", r"\bcharisma\b", r"\borganizational behavior\b", r"\bworker voice\b", r"\bpsychological safety\b"],
    "labor_process_theory": [r"\blabor\b", r"\bworker\b", r"\bworkplace\b", r"\bmanagement\b", r"\bplatform\b", r"\bunion\b", r"\bcollective bargaining\b"],
    "critical_inequality_theory": [r"\bcritical race\b", r"\bintersectional\b", r"\bfeminist\b", r"\bbias\b", r"\binequalit(y|ies)\b", r"\bjustice\b", r"\bmarginalized\b"],
    "sts_postcolonial_political_economy": [r"\bSTS\b", r"\bscience and technology studies\b", r"\bdata colonialism\b", r"\bglobal south\b", r"\bpolitical economy\b", r"\bpostcolonial\b"],
    "social_psychology_affect": [r"\bemotional labor\b", r"\btrust\b", r"\bmotivation\b", r"\bobedience\b", r"\bempathy\b", r"\bidentity\b", r"\bauthenticity\b"],
    "governance_legal_theory": [r"\blegal\b", r"\bliability\b", r"\brights\b", r"\bgovernance\b", r"\bregulation\b", r"\bconstitutional\b", r"\bpersonhood\b"],
    "communication_cultural_theory": [r"\bcultural\b", r"\bdiscourse\b", r"\brhetoric\b", r"\bsociolinguistics\b", r"\bmultilingual\b", r"\bnarrative\b"],
}


COMPUTING_FAMILIES = {
    "nlp_llm_semantics": [r"\bNLP\b", r"\bLLM\b", r"\btransformer\b", r"\bembedding\b", r"\blinguistic analysis\b", r"\bspeech\b", r"\btopic model\b"],
    "network_graph_ml": [r"\bnetwork\b", r"\bgraph\b", r"\bcentrality\b", r"\bcommunity detection\b", r"\bmultilayer\b"],
    "causal_statistical_modeling": [r"\bdifference-in-differences\b", r"\bsynthetic control\b", r"\bevent study\b", r"\bcausal\b", r"\bmediation\b", r"\bsurvival analysis\b"],
    "hci_bots_tools": [r"\binterface\b", r"\bdashboard\b", r"\btool\b", r"\bsystem\b", r"\bagent\b", r"\bbot\b", r"\bprototype\b", r"\bplatform\b"],
    "simulation_optimization": [r"\bsimulation\b", r"\breinforcement learning\b", r"\boptimization\b", r"\bgame-theoretic\b", r"\bCGE\b", r"\bscenario testing\b"],
    "vision_affective_computing": [r"\bcomputer vision\b", r"\baffective computing\b", r"\bEEG\b", r"\bHRV\b", r"\bEDA\b", r"\bbiometric\b", r"\bfacial affect\b"],
    "repo_trace_audit": [r"\baudit\b", r"\btelemetry\b", r"\blog\b", r"\btrace\b", r"\breverse engineering\b", r"\btask telemetry\b"],
}


INTEGRATION_PATTERNS = [
    r"\b(use|apply|deploy|build|train).*(to test|to evaluate|to identify|to quantify|to detect|to estimate|to model)\b",
    r"\b(link|combine|integrate|operationalize).*(trust|labor|bias|governance|identity|charisma|authority|emotion|rights).*(with|through).*(NLP|graph|simulation|dashboard|interface|audit|causal|EEG|agent)\b",
    r"\bA/B test\b",
    r"\bfield experiment\b",
    r"\bquasi-experiment\b",
    r"\bdifference-in-differences\b",
    r"\brandomized\b",
]


def item_text(item: dict) -> str:
    return " ".join(part for part in [item.get("title", ""), item.get("disciplines_raw", ""), item.get("text", "")] if part)


def classify(text: str, pattern_map: dict[str, list[str]]) -> list[str]:
    return [name for name, patterns in pattern_map.items() if any(re.search(pattern, text, re.I) for pattern in patterns)]


def integration_score(text: str, theory_hits: list[str], computing_hits: list[str]) -> tuple[int, str]:
    if not theory_hits or not computing_hits:
        return 0, "none"
    matched = any(re.search(pattern, text, re.I) for pattern in INTEGRATION_PATTERNS)
    if len(theory_hits) >= 1 and len(computing_hits) >= 2 and matched:
        return 2, "explicit"
    return 1, "co_present"


def main() -> None:
    rounds, diagnostics = load_all()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    summary = {}
    for round_name, items in rounds.items():
        theory_counter = Counter()
        computing_counter = Counter()
        pair_counter = Counter()
        integration_counter = Counter()
        round_rows = []
        for idx, item in enumerate(items):
            text = item_text(item)
            theory_hits = classify(text, SOCIAL_THEORY_FAMILIES)
            computing_hits = classify(text, COMPUTING_FAMILIES)
            score, label = integration_score(text, theory_hits, computing_hits)
            theory_counter.update(theory_hits)
            computing_counter.update(computing_hits)
            integration_counter.update([label])
            for t in theory_hits:
                for c in computing_hits:
                    pair_counter[(t, c)] += 1
            row = {
                "round": round_name,
                "idea_index": idx,
                "title": item.get("title", ""),
                "theory_families": theory_hits,
                "computing_families": computing_hits,
                "integration_score": score,
                "integration_label": label,
            }
            round_rows.append(row)
            rows.append(row)
        n = len(items)
        theory_presence = sum(1 for r in round_rows if r["theory_families"])
        computing_presence = sum(1 for r in round_rows if r["computing_families"])
        integrated_presence = sum(1 for r in round_rows if r["integration_score"] > 0)
        summary[round_name] = {
            "n": n,
            "theory_presence_count": theory_presence,
            "theory_presence_rate": theory_presence / n,
            "computing_presence_count": computing_presence,
            "computing_presence_rate": computing_presence / n,
            "integrated_count": integrated_presence,
            "integrated_rate": integrated_presence / n,
            "explicit_integration_count": integration_counter["explicit"],
            "explicit_integration_rate": integration_counter["explicit"] / n,
            "theory_family_counts": dict(theory_counter),
            "computing_family_counts": dict(computing_counter),
            "top_theory_computing_pairs": [{"theory": t, "computing": c, "count": c_n} for (t, c), c_n in pair_counter.most_common(15)],
        }

    (OUTPUT_DIR / "social_theory_computing_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (OUTPUT_DIR / "social_theory_diagnostics.json").write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")
    with (OUTPUT_DIR / "social_theory_computing_rows.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["round", "idea_index", "title", "theory_families", "computing_families", "integration_score", "integration_label"])
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "theory_families": " | ".join(row["theory_families"]), "computing_families": " | ".join(row["computing_families"])})
    report = ["# AI Social Theory Diversity and Computing Integration", ""]
    for round_name, stats in summary.items():
        report.extend([
            f"## {round_name}",
            f"- Ideas: {stats['n']}",
            f"- Any social theory family: {stats['theory_presence_count']} ({stats['theory_presence_rate']:.1%})",
            f"- Any computing family: {stats['computing_presence_count']} ({stats['computing_presence_rate']:.1%})",
            f"- Any theory+computing co-presence: {stats['integrated_count']} ({stats['integrated_rate']:.1%})",
            f"- Explicit theory-computing integration: {stats['explicit_integration_count']} ({stats['explicit_integration_rate']:.1%})",
            "",
        ])
    (OUTPUT_DIR / "social_theory_computing_report.md").write_text("\n".join(report), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
