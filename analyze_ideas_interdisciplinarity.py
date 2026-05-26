#!/usr/bin/env python3
"""Analyze interdisciplinarity patterns across multi-round idea generation."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from statistics import mean
from typing import Iterable
from zipfile import ZipFile


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
IDEAS_DIR = ROOT / "ideas" / "prizes"
OUTPUT_DIR = ROOT / "analysis_output"


def read_docx_text(path: Path) -> str:
    text = ZipFile(path).read("word/document.xml").decode("utf-8", "ignore")
    text = re.sub(r"</w:p>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    return (
        text.replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("\xa0", " ")
    )


def split_disciplines(raw: str) -> list[str]:
    if not raw:
        return []
    cleaned = raw.strip().strip("-").strip()
    parts = [part.strip(" -") for part in re.split(r"\s*\+\s*", cleaned) if part.strip()]
    return parts


def parse_round1(path: Path) -> list[dict]:
    text = read_docx_text(path)
    marker = (
        "Prompt: You're an interdisciplinary researcher. for the next 10 novel research ideas "
        "in characteristics of science prize winners, evaluate based on feasibility, novelty, "
        "and interdisciplinary. then find the top 2"
    )
    seed_text = text.split("Response:", 1)[1].split(marker, 1)[0]
    lines = [line.strip() for line in seed_text.splitlines() if line.strip()]

    items: list[dict] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if re.match(r"^[^\d]*\d+\.\s+", line):
            title = re.sub(r"^[^\d]*\d+\.\s*", "", line).strip()
            j = i + 1
            block_lines = []
            while j < len(lines) and not re.match(r"^[^\d]*\d+\.\s+", lines[j]):
                block_lines.append(lines[j])
                j += 1
            block = " ".join(block_lines)
            m = re.search(r"Disciplines:\s*(.*?)(?:Idea:|$)", block)
            items.append(
                {
                    "round": "round1",
                    "title": title,
                    "disciplines_raw": m.group(1).strip() if m else "",
                    "text": block,
                }
            )
            i = j
        else:
            i += 1
    return items[:10]


def parse_round2(path: Path) -> list[dict]:
    text = read_docx_text(path)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    items: list[dict] = []
    i = 0
    while i < len(lines):
        m = re.match(r"^(\d+)\.\s+(.*)$", lines[i])
        if not m:
            i += 1
            continue
        title = m.group(2).strip()
        j = i + 1
        block_lines = []
        while j < len(lines) and not re.match(r"^\d+\.\s+", lines[j]):
            block_lines.append(lines[j])
            j += 1
        block = " ".join(block_lines)
        dm = re.search(r"Disciplines Combined:\s*(.*?)(?:Idea:|Goal:|$)", block)
        items.append(
            {
                "round": "round2",
                "title": title,
                "disciplines_raw": dm.group(1).strip() if dm else "",
                "text": block,
            }
        )
        i = j
    return items


def parse_round3(path: Path) -> list[dict]:
    text = read_docx_text(path)
    parts = re.split(r"(### idea_\d+)", text)
    items: list[dict] = []

    for idx in range(1, len(parts), 2):
        cluster = parts[idx]
        body = parts[idx + 1]
        lines = [line.strip() for line in body.splitlines() if line.strip()]
        starts = []
        for i, line in enumerate(lines):
            if re.match(r"^\d+[\)\.]\s*", line):
                starts.append(i)
            elif line.startswith("- Title:"):
                starts.append(i)
        starts = starts[:10]
        starts.append(len(lines))

        for a, b in zip(starts, starts[1:]):
            title = lines[a]
            title = re.sub(r"^\d+[\)\.]\s*", "", title)
            title = re.sub(r"^Title:\s*", "", title)
            title = re.sub(r"^-\s*Title:\s*", "", title)
            block = " ".join(lines[a:b])
            dm = re.search(
                r"(?:Disciplines(?: Combined| combined)?|Integrates):\s*(.*?)(?:Idea:|Core idea:|Core question:|Approach:|Methods:|Methods/data:|Goal:|$)",
                block,
            )
            items.append(
                {
                    "round": "round3",
                    "cluster": cluster,
                    "title": title.strip(),
                    "disciplines_raw": dm.group(1).strip() if dm else "",
                    "text": block,
                }
            )
    return items


METHOD_CATEGORIES = {
    "computational_text_network": r"\b(NLP|embedding|language model|transformer|LLM|graph|network|scientometric|citation|bibliometric|topic model|semantic|OpenAlex|GNN)\b",
    "experimental_neuro_behavioral": r"\b(EEG|fMRI|fNIRS|MEG|neural|neuro|pupillometry|wearable|physiological|hyperscanning|actigraphy|polysomnography|EMA|experience sampling)\b",
    "causal_quasi_experimental": r"\b(causal|difference-in-differences|instrumental variable|synthetic control|event study|regression discontinuity|randomized|RCT|quasi-experiment|matched controls?)\b",
    "intervention_system_design": r"\b(intervention|A/B test|recommender|dashboard|tool|system|assistant|browser plugin|design|optimi[sz]e|closed-loop|platform|training module)\b",
    "qualitative_historical": r"\b(ethnograph|interview|historical|history of science|case stud|anthropolog|STS|qualitative|autobiographies)\b",
    "policy_governance_ethics": r"\b(fairness|equity|bias|justice|governance|ethics|policy|marginalized|DEI|audit|redress|privacy|law)\b",
    "mobility_geography_global": r"\b(geograph|spatial|mobility|migration|global|region|country|diaspora|colonial|visa|translation)\b",
}


UNIT_CATEGORIES = {
    "individual_mind": r"\b(scientist|researcher|individual|career|cognitive|brain|emotion|sleep|chronotype)\b",
    "team_lab": r"\b(team|lab|mentor|mentee|coauthor|collaboration|peer review|reviewer|committee)\b",
    "institution_system": r"\b(institution|field|funding|grant|journal|university|ecosystem|platform|policy|region|global)\b",
}


def category_rates(items: Iterable[dict], categories: dict[str, str]) -> dict[str, float]:
    items = list(items)
    rates: dict[str, float] = {}
    for name, pattern in categories.items():
        count = sum(1 for item in items if re.search(pattern, item["text"], re.I))
        rates[name] = count / len(items)
    return rates


def summarize_round(items: list[dict]) -> dict:
    discipline_lists = [split_disciplines(item["disciplines_raw"]) for item in items]
    discipline_counts = [len(parts) for parts in discipline_lists if parts]
    discipline_counter = Counter()
    for parts in discipline_lists:
        discipline_counter.update(parts)

    return {
        "count": len(items),
        "discipline_count_avg": mean(discipline_counts) if discipline_counts else 0.0,
        "discipline_count_min": min(discipline_counts) if discipline_counts else 0,
        "discipline_count_max": max(discipline_counts) if discipline_counts else 0,
        "top_disciplines": discipline_counter.most_common(20),
        "method_rates": category_rates(items, METHOD_CATEGORIES),
        "unit_rates": category_rates(items, UNIT_CATEGORIES),
    }


def build_report(round_data: dict[str, list[dict]], summary: dict[str, dict]) -> str:
    r1 = summary["round1"]
    r2 = summary["round2"]
    r3 = summary["round3"]

    def pct(x: float) -> str:
        return f"{x * 100:.0f}%"

    report = f"""# Interdisciplinarity Analysis of Iterative Idea Generation

## Corpus

- Round 1 seed ideas analyzed: {r1["count"]}
- Round 2 descendant ideas analyzed: {r2["count"]}
- Round 3 descendant ideas analyzed: {r3["count"]}
- Source files: `ideas/prizes/round1.docx`, `ideas/prizes/round2.docx`, `ideas/prizes/Round3.docx`

## High-Level Pattern

The generation process becomes more interdisciplinary over rounds, but it does so in a specific way: the ideas expand from **topic-level interdisciplinarity** in round 1 toward **method-stack interdisciplinarity** and **intervention/governance interdisciplinarity** in rounds 2 and 3.

Round 1 mostly proposes broad cross-field questions about prize winners. Round 2 turns those into more operational studies, especially by attaching concrete computational, bibliometric, and behavioral methods. Round 3 goes further by combining multiple evidence streams, moving from observation to intervention, and expanding from the individual scientist to teams, institutions, infrastructures, and policy systems.

## 1. Discipline Breadth

- Round 1 average number of named disciplines per idea: {r1["discipline_count_avg"]:.2f}
- Round 2 average number of named disciplines per idea: {r2["discipline_count_avg"]:.2f}
- Round 3 average number of named disciplines per idea: {r3["discipline_count_avg"]:.2f}
- Round 3 also shows a wider range, reaching up to {r3["discipline_count_max"]} fields in a single idea.

Interpretation: round 1 and round 2 stay mostly in a 3-discipline template. Round 3 breaks that template and starts layering 4-7 fields, which is a shift from “discipline A + B + C” to more explicitly engineered interdisciplinary assemblies.

## 2. Research-Method Innovation

### Computational + text/network science backbone

- Round 1: {pct(r1["method_rates"]["computational_text_network"])}
- Round 2: {pct(r2["method_rates"]["computational_text_network"])}
- Round 3: {pct(r3["method_rates"]["computational_text_network"])}

This is the stable core across all rounds. The idea tree repeatedly uses NLP, embeddings, citation networks, scientometrics, and graph modeling as the glue between fields. Interdisciplinarity here is not just topical; it is often achieved by a shared measurement infrastructure.

### Experimental, neuro, and behavioral instrumentation

- Round 1: {pct(r1["method_rates"]["experimental_neuro_behavioral"])}
- Round 2: {pct(r2["method_rates"]["experimental_neuro_behavioral"])}
- Round 3: {pct(r3["method_rates"]["experimental_neuro_behavioral"])}

This stream appears early but becomes much more developed in the descendants. The innovation is not merely “add neuroscience”; it is the repeated coupling of lab measures like EEG/fMRI/fNIRS, wearables, or physiology with real bibliometric and publication outcomes.

### Causal and quasi-experimental designs

- Round 1: {pct(r1["method_rates"]["causal_quasi_experimental"])}
- Round 2: {pct(r2["method_rates"]["causal_quasi_experimental"])}
- Round 3: {pct(r3["method_rates"]["causal_quasi_experimental"])}

This is one of the clearest maturity signals. Round 1 contains some causal language, but round 3 much more often proposes natural experiments, event studies, RCTs, regression discontinuity, and synthetic controls. That means interdisciplinarity is becoming methodologically sharper, not just broader.

### Intervention and system design

- Round 1: {pct(r1["method_rates"]["intervention_system_design"])}
- Round 2: {pct(r2["method_rates"]["intervention_system_design"])}
- Round 3: {pct(r3["method_rates"]["intervention_system_design"])}

This is the biggest qualitative jump. By round 3, many ideas are no longer just descriptive studies. They propose recommenders, dashboards, policy tools, assignment systems, closed-loop assistants, team-formation systems, and other designed interventions. That is a major move toward actionable interdisciplinarity.

## 3. Other Dimensions of Interdisciplinarity

### From individual cognition to multi-level systems

- Individual-focused language appears in round 1, then remains strong in later rounds.
- Team/lab-focused ideas become more common in rounds 2 and 3.
- Institution/system-focused ideas expand substantially by round 3.

Round 1 often imagines the prize winner as the unit of analysis. Round 3 treats discovery as nested across people, teams, infrastructures, fields, and governance systems. That is a deeper form of interdisciplinarity because it connects micro-, meso-, and macro-level explanations.

### From observational questions to sociotechnical design

Round 1 asks things like who wins prizes, how collaboration changes, and how recognition maps onto inequality. Round 2 starts operationalizing mechanisms. Round 3 frequently designs tools, interventions, and policies. So the approach evolves from:

1. descriptive interdisciplinarity
2. mechanism-seeking interdisciplinarity
3. intervention-oriented interdisciplinarity

### From prize-specific framing to general science-system framing

Although the initial prompt is about prize winners, the descendants increasingly shift toward broader science-of-science problems: peer review, collaboration design, field emergence, governance, mobility, inequality, infrastructure, open science, and AI-mediated research systems. This broadening increases interdisciplinarity, but it also means the idea family becomes less tightly centered on prizes as the object of study.

### Growth of ethics, equity, and governance layers

- Round 1 policy/governance/ethics rate: {pct(r1["method_rates"]["policy_governance_ethics"])}
- Round 2: {pct(r2["method_rates"]["policy_governance_ethics"])}
- Round 3: {pct(r3["method_rates"]["policy_governance_ethics"])}

This is another major expansion. Round 3 often adds fairness, bias, privacy, law, justice, or governance to otherwise technical ideas. That signals a move from simple interdisciplinarity to a more reflexive style that integrates social consequences into the design itself.

## 4. What the Idea Tree Is Actually Good At

The strongest interdisciplinary pattern is **method recombination**:

- behavioral/neural measurement + NLP/scientometrics
- network science + causal inference + policy analysis
- HCI/design + science-of-science measurement
- ethics/governance + machine learning systems

In other words, the tree is especially strong at producing ideas where one field provides the measurement layer, another provides the theoretical mechanism, and a third provides the societal application context.

## 5. Main Weaknesses

- Many round 1 and round 2 ideas are additive rather than deeply integrative: they list multiple fields, but the actual method still depends on one dominant toolkit.
- The computational/scientometric backbone is so dominant that some ideas converge on the same underlying design pattern with different surface topics.
- As the tree grows, it drifts away from the original prize-winner question toward general meta-science, which increases breadth but weakens thematic coherence.
- Some round 3 ideas become very ambitious by stacking many methods at once, which improves apparent interdisciplinarity while sometimes reducing practical tractability.

## Bottom Line

The round structure does increase interdisciplinarity, but the biggest gain is not just “more fields.” The real progression is:

1. Round 1 introduces broad cross-domain topics.
2. Round 2 translates them into measurable empirical programs.
3. Round 3 turns them into multi-method, multi-level, and often intervention-oriented research designs.

So if your evaluation criterion is **research-method innovation**, round 3 is clearly the most advanced. If your criterion is **conceptual coherence around prize winners**, round 1 is actually tighter. The most promising ideas are the ones that keep round 1's clear substantive target while using round 3's stronger causal, multimodal, and design-oriented methods.
"""
    return report


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)

    round_data = {
        "round1": parse_round1(IDEAS_DIR / "round1.docx"),
        "round2": parse_round2(IDEAS_DIR / "round2.docx"),
        "round3": parse_round3(IDEAS_DIR / "Round3.docx"),
    }
    summary = {name: summarize_round(items) for name, items in round_data.items()}

    (OUTPUT_DIR / "ideas_interdisciplinarity_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )
    (OUTPUT_DIR / "ideas_interdisciplinarity_report.md").write_text(
        build_report(round_data, summary),
        encoding="utf-8",
    )

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
