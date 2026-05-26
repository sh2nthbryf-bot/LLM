#!/usr/bin/env python3
"""Social theory diversity and computing integration for the gender OSS corpus."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

from parse_gender_ideas import load_all


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
OUTPUT_DIR = ROOT / "analysis_output" / "gender"


SOCIAL_THEORY_FAMILIES = {
    "gender_feminist_theory": [r"\bgender studies\b", r"\bfeminist\b", r"\bintersectional\b", r"\bcare ethics\b", r"\bgender theory\b"],
    "sociology_of_work_labor": [r"\bdigital labor\b", r"\bemotional labor\b", r"\bsociology of work\b", r"\binvisible labor\b", r"\bsecond shift\b", r"\blabor economics\b"],
    "organizational_theory": [r"\borganizational\b", r"\bteam\b", r"\bcommunity management\b", r"\bmaintainer\b", r"\bgovernance\b", r"\bmentorship\b"],
    "social_network_theory": [r"\bbrokerage\b", r"\bcentrality\b", r"\bnetwork\b", r"\bstructural holes\b", r"\bhomophily\b", r"\bsponsorship\b"],
    "sts_postcolonial": [r"\bSTS\b", r"\bscience and technology studies\b", r"\bpostcolonial\b", r"\bsoftware studies\b", r"\bdigital anthropology\b", r"\binfrastructure\b"],
    "critical_inequality_theory": [r"\binequalit(y|ies)\b", r"\bmarginalized\b", r"\bjustice\b", r"\bbias\b", r"\bequity\b", r"\bexclusion\b", r"\bcolonial\b"],
    "social_psychology_identity": [r"\bidentity\b", r"\bself-censorship\b", r"\bpsychological safety\b", r"\bmotivation\b", r"\bconfidence\b", r"\bbelonging\b"],
}


COMPUTING_FAMILIES = {
    "nlp_llm_semantics": [r"\bNLP\b", r"\btransformer", r"\bembedding", r"\bsentiment", r"\btoxicity", r"\bpoliteness", r"\bhedging", r"\btranslation-aware", r"\bmultilingual"],
    "repo_mining_scientometrics": [r"\bGitHub\b", r"\bissue", r"\bPR\b", r"\bcitation", r"\bstars\b", r"\bforks\b", r"\brepo", r"\bOpenAlex\b"],
    "network_graph_ml": [r"\bnetwork\b", r"\bgraph\b", r"\bcentrality\b", r"\bcommunity detection\b", r"\bbipartite\b", r"\bGNN\b", r"\bgraph neural network\b"],
    "causal_statistical_modeling": [r"\bdifference-in-differences\b", r"\bsynthetic control\b", r"\bevent study\b", r"\bcausal\b", r"\bhazard\b", r"\bsurvival analysis\b", r"\bcausal forests\b"],
    "hci_bots_tools": [r"\bplugin\b", r"\bbot\b", r"\bdashboard\b", r"\bIDE\b", r"\bUI\b", r"\bprototype\b", r"\btelemetry\b", r"\bplatform\b"],
    "simulation_optimization": [r"\bsimulation\b", r"\breinforcement learning\b", r"\binteger programming\b", r"\boptimization\b", r"\bagent-based\b"],
    "vision_affective_computing": [r"\baffective computing\b", r"\beye-tracking\b", r"\bpupil", r"\bmultimodal\b", r"\bemotion classification\b"],
}


INTEGRATION_PATTERNS = [
    r"\b(use|apply|deploy|build).*(to test|to evaluate|to identify|to quantify|to detect|to estimate)\b",
    r"\b(link|combine|integrate|operationalize).*(gender|care|gatekeeping|governance|labor|identity|inequality).*(with|through).*(NLP|graph|bot|dashboard|causal|simulation|plugin|classification)\b",
    r"\bA/B test\b",
    r"\bfield trial\b",
    r"\bquasi-experimental\b",
    r"\bdifference-in-differences\b",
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
            rows.append({
                "round": round_name,
                "idea_index": idx,
                "title": item.get("title", ""),
                "theory_families": theory_hits,
                "computing_families": computing_hits,
                "integration_score": score,
                "integration_label": label,
            })
        n = len(items)
        theory_presence = sum(1 for r in rows if r["round"] == round_name and r["theory_families"])
        computing_presence = sum(1 for r in rows if r["round"] == round_name and r["computing_families"])
        integrated_presence = sum(1 for r in rows if r["round"] == round_name and r["integration_score"] > 0)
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
            "top_theory_computing_pairs": [{"theory": t, "computing": c, "count": n} for (t, c), n in pair_counter.most_common(15)],
        }

    (OUTPUT_DIR / "social_theory_computing_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (OUTPUT_DIR / "social_theory_diagnostics.json").write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")
    with (OUTPUT_DIR / "social_theory_computing_rows.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["round", "idea_index", "title", "theory_families", "computing_families", "integration_score", "integration_label"])
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "theory_families": " | ".join(row["theory_families"]), "computing_families": " | ".join(row["computing_families"])})
    report = ["# Gender OSS Social Theory Diversity and Computing Integration", ""]
    for round_name, stats in summary.items():
        report.extend([
            f"## {round_name}",
            f"- Ideas: {stats['n']}",
            f"- Any social theory family: {stats['theory_presence_count']} ({stats['theory_presence_rate']:.1%})",
            f"- Any computing family: {stats['computing_presence_count']} ({stats['computing_presence_rate']:.1%})",
            f"- Any theory+computing co-presence: {stats['integrated_count']} ({stats['integrated_rate']:.1%})",
            f"- Explicit theory-computing integration: {stats['explicit_integration_count']} ({stats['explicit_integration_rate']:.1%})",
            ""
        ])
    (OUTPUT_DIR / "social_theory_computing_report.md").write_text("\n".join(report), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
