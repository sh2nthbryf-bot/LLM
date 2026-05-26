#!/usr/bin/env python3
"""Analyze social theory diversity and integration with computing techniques."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from analyze_ideas_interdisciplinarity import parse_round1, parse_round2, parse_round3


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
IDEAS_DIR = ROOT / "ideas" / "prizes"
OUTPUT_DIR = ROOT / "analysis_output"


SOCIAL_THEORY_FAMILIES = {
    "sociology_of_science": [
        r"\bsociology of science\b",
        r"\bmatthew effect\b",
        r"\bstatus dynamics\b",
        r"\bgatekeeping\b",
        r"\bscientific visibility\b",
        r"\bsymbolic capital\b",
        r"\bfield[- ]level\b",
    ],
    "sts_social_construction": [
        r"\bscience and technology studies\b",
        r"\bSTS\b",
        r"\bsocial construction\b",
        r"\bco-production\b",
        r"\binfrastructure\b",
        r"\bparachute science\b",
        r"\blaboratory ethnography\b",
    ],
    "bourdieu_field_capital": [
        r"\bBourdieu\b",
        r"\bfield theory\b",
        r"\bcultural capital\b",
        r"\bsymbolic capital\b",
        r"\bhabitus\b",
        r"\bdoxa\b",
        r"\bprestige\b",
    ],
    "social_network_theory": [
        r"\bbrokerage\b",
        r"\bstructural holes\b",
        r"\bclosure\b",
        r"\bnetwork position\b",
        r"\bcentrality\b",
        r"\bcohesion\b",
        r"\bbridge nodes?\b",
    ],
    "organizational_theory": [
        r"\borganizational behavior\b",
        r"\borganizational science\b",
        r"\bteam science\b",
        r"\btransactive memory\b",
        r"\bcoordination\b",
        r"\bgroupthink\b",
        r"\bresilience\b",
    ],
    "behavioral_social_psychology": [
        r"\bsocial psychology\b",
        r"\bsocial learning\b",
        r"\bconformity\b",
        r"\bsocial proof\b",
        r"\bmotivation\b",
        r"\bidentity\b",
        r"\bcollective creativity\b",
    ],
    "critical_inequality_theory": [
        r"\bfeminist\b",
        r"\bintersectional\b",
        r"\bgender\b",
        r"\brace\b",
        r"\bcolonial\b",
        r"\bpostcolonial\b",
        r"\binequalit(y|ies)\b",
        r"\bmarginalized\b",
        r"\bjustice\b",
        r"\bDEI\b",
    ],
    "institutional_policy_theory": [
        r"\binstitutional\b",
        r"\bpolicy\b",
        r"\bgovernance\b",
        r"\bregulation\b",
        r"\bcommittee\b",
        r"\bpeer review\b",
        r"\baward structures?\b",
        r"\bscience policy\b",
    ],
    "cultural_geography_mobility": [
        r"\bcultural sociology\b",
        r"\bgeography\b",
        r"\bmigration\b",
        r"\bdiaspora\b",
        r"\bmobility\b",
        r"\bglobal south\b",
        r"\bregional\b",
        r"\bspatial\b",
    ],
    "philosophy_of_science": [
        r"\bphilosophy of science\b",
        r"\bparadigm\b",
        r"\bepistemic\b",
        r"\btheory bridges?\b",
        r"\bconceptual\b",
        r"\bexplanatory styles?\b",
        r"\bphilosophy of interdisciplinarity\b",
    ],
}


COMPUTING_FAMILIES = {
    "nlp_llm_semantics": [
        r"\bNLP\b",
        r"\bnatural language processing\b",
        r"\bembedding",
        r"\bsemantic distance\b",
        r"\blanguage model\b",
        r"\bLLM\b",
        r"\btopic model",
        r"\btext mining\b",
        r"\bcross-lingual\b",
    ],
    "scientometrics_bibliometrics": [
        r"\bscientometric",
        r"\bbibliometric",
        r"\bcitation network",
        r"\bco-citation\b",
        r"\bOpenAlex\b",
        r"\bScopus\b",
        r"\bWeb of Science\b",
        r"\bfield-normalized citations\b",
    ],
    "network_graph_ml": [
        r"\bnetwork science\b",
        r"\bmultilayer network\b",
        r"\bgraph\b",
        r"\bcentrality\b",
        r"\bcommunity detection\b",
        r"\bGNN\b",
        r"\bgraph neural network\b",
        r"\btopology\b",
    ],
    "causal_statistical_modeling": [
        r"\bdifference-in-differences\b",
        r"\bsynthetic control\b",
        r"\bevent study\b",
        r"\bregression discontinuity\b",
        r"\binstrumental variable\b",
        r"\bpanel VAR\b",
        r"\bstate-space\b",
        r"\bHawkes\b",
    ],
    "simulation_optimization": [
        r"\bagent-based\b",
        r"\bABM\b",
        r"\bsimulation\b",
        r"\breinforcement learning\b",
        r"\bPOMDP\b",
        r"\boptimization\b",
        r"\bbandit\b",
        r"\bcontrol theory\b",
    ],
    "hci_recommenders_tools": [
        r"\bplugin\b",
        r"\bdashboard\b",
        r"\brecommender\b",
        r"\bassistant\b",
        r"\bprototype\b",
        r"\bplatform\b",
        r"\bbrowser plugin\b",
        r"\bwriting-support\b",
        r"\bdecision-support\b",
    ],
    "computer_vision_multimodal": [
        r"\bcomputer vision\b",
        r"\bmultimodal\b",
        r"\bdiagram",
        r"\bvisualization styles?\b",
        r"\bimage-processing\b",
    ],
}


INTEGRATION_PATTERNS = [
    r"\buse .* (NLP|embedding|graph|citation|recommender|dashboard|simulation).* to (test|measure|evaluate|identify|map|quantify)\b",
    r"\b(link|relate|connect|combine|integrate).*(social|organizational|institutional|theoretical|epistemic).*(with|to).*(NLP|graph|citation|embedding|dashboard|simulation|recommender)\b",
    r"\boperationalize\b",
    r"\bcausal effect\b",
    r"\bfield trial\b",
    r"\bRCT\b",
    r"\bA/B test\b",
]


def load_rounds() -> dict[str, list[dict]]:
    return {
        "round1": parse_round1(IDEAS_DIR / "round1.docx"),
        "round2": parse_round2(IDEAS_DIR / "round2.docx"),
        "round3": parse_round3(IDEAS_DIR / "Round3.docx"),
    }


def item_text(item: dict) -> str:
    return " ".join(
        part for part in [item.get("title", ""), item.get("disciplines_raw", ""), item.get("text", "")]
        if part
    )


def classify(text: str, pattern_map: dict[str, list[str]]) -> list[str]:
    hits = []
    for name, patterns in pattern_map.items():
        if any(re.search(pattern, text, re.I) for pattern in patterns):
            hits.append(name)
    return hits


def integration_score(text: str, theory_hits: list[str], computing_hits: list[str]) -> tuple[int, str]:
    if not theory_hits or not computing_hits:
        return 0, "none"
    matched = any(re.search(pattern, text, re.I) for pattern in INTEGRATION_PATTERNS)
    if len(theory_hits) >= 1 and len(computing_hits) >= 2 and matched:
        return 2, "explicit"
    if matched or (theory_hits and computing_hits):
        return 1, "co_present"
    return 0, "none"


def analyze() -> tuple[dict, list[dict]]:
    rounds = load_rounds()
    summary: dict[str, dict] = {}
    rows: list[dict] = []

    for round_name, items in rounds.items():
        theory_counter = Counter()
        computing_counter = Counter()
        cooccurrence = Counter()
        integration_counter = Counter()

        for idx, item in enumerate(items):
            text = item_text(item)
            theory_hits = classify(text, SOCIAL_THEORY_FAMILIES)
            computing_hits = classify(text, COMPUTING_FAMILIES)
            integration_value, integration_label = integration_score(text, theory_hits, computing_hits)

            theory_counter.update(theory_hits)
            computing_counter.update(computing_hits)
            integration_counter.update([integration_label])

            for theory in theory_hits:
                for computing in computing_hits:
                    cooccurrence[(theory, computing)] += 1

            rows.append(
                {
                    "round": round_name,
                    "idea_index": idx,
                    "title": item.get("title", ""),
                    "theory_families": theory_hits,
                    "computing_families": computing_hits,
                    "integration_score": integration_value,
                    "integration_label": integration_label,
                }
            )

        n = len(items)
        theory_presence = sum(1 for row in rows if row["round"] == round_name and row["theory_families"])
        computing_presence = sum(1 for row in rows if row["round"] == round_name and row["computing_families"])
        integrated_presence = sum(1 for row in rows if row["round"] == round_name and row["integration_score"] > 0)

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
            "top_theory_computing_pairs": [
                {"theory": theory, "computing": computing, "count": count}
                for (theory, computing), count in cooccurrence.most_common(15)
            ],
        }

    return summary, rows


def write_outputs(summary: dict, rows: list[dict]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    (OUTPUT_DIR / "social_theory_computing_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    with (OUTPUT_DIR / "social_theory_computing_rows.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "round",
                "idea_index",
                "title",
                "theory_families",
                "computing_families",
                "integration_score",
                "integration_label",
            ],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    **row,
                    "theory_families": " | ".join(row["theory_families"]),
                    "computing_families": " | ".join(row["computing_families"]),
                }
            )

    report_lines = [
        "# Social Theory Diversity and Computing Integration",
        "",
    ]
    for round_name, stats in summary.items():
        report_lines.extend(
            [
                f"## {round_name}",
                f"- Ideas: {stats['n']}",
                f"- Any social theory family: {stats['theory_presence_count']} ({stats['theory_presence_rate']:.1%})",
                f"- Any computing family: {stats['computing_presence_count']} ({stats['computing_presence_rate']:.1%})",
                f"- Any theory+computing co-presence: {stats['integrated_count']} ({stats['integrated_rate']:.1%})",
                f"- Explicit theory-computing integration: {stats['explicit_integration_count']} ({stats['explicit_integration_rate']:.1%})",
                "- Top theory families:",
            ]
        )
        for name, count in Counter(stats["theory_family_counts"]).most_common(8):
            report_lines.append(f"  - {name}: {count}")
        report_lines.append("- Top theory-computing pairs:")
        for pair in stats["top_theory_computing_pairs"][:8]:
            report_lines.append(f"  - {pair['theory']} + {pair['computing']}: {pair['count']}")
        report_lines.append("")

    (OUTPUT_DIR / "social_theory_computing_report.md").write_text(
        "\n".join(report_lines),
        encoding="utf-8",
    )


def main() -> None:
    summary, rows = analyze()
    write_outputs(summary, rows)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
