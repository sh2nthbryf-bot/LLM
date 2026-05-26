#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


ROOT = Path("/Users/sophieqiu/Documents/New project 2")
OUT = ROOT / "analysis_output" / "visualizations" / "domain_core_metrics_by_round.pdf"

DATA = {
    "Prizes": ROOT / "domain_core_pipeline" / "outputs" / "idea_domain_similarity_summary.json",
    "Gender-OSS": ROOT / "domain_core_pipeline" / "gender_outputs" / "idea_domain_similarity_summary.json",
    "AI-Work": ROOT / "domain_core_pipeline" / "ai_outputs" / "idea_domain_similarity_summary.json",
}

ROUND_KEYS = ["round1", "round2", "round3"]
ROUND_LABELS = ["Round 1", "Round 2", "Round 3"]
METRICS = [
    ("avg_top1", "Top-1\nanchor", colors.HexColor("#1f4e79")),
    ("avg_top2_mean", "Top-2\nblend", colors.HexColor("#3d7ea6")),
    ("avg_balance_entropy", "Balance", colors.HexColor("#d97b2d")),
]


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def draw_panel(c: canvas.Canvas, label: str, summary: dict, left: float, top: float) -> None:
    width = 520
    height = 175
    c.setStrokeColor(colors.HexColor("#cfd8e3"))
    c.rect(left, top - height, width, height, stroke=1, fill=0)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(left + 8, top - 16, label)

    group_x = [150, 300, 450]
    base_y = top - 130
    chart_h = 82
    axis_top = base_y + chart_h
    max_heights = {"avg_top1": 0.14, "avg_top2_mean": 0.11, "avg_balance_entropy": 1.0}

    # Left axis for top-1 and top-2 metrics
    left_axis_x = left + 38
    c.setStrokeColor(colors.HexColor("#6b7280"))
    c.line(left_axis_x, base_y, left_axis_x, axis_top)
    for tick, label_txt in [(0.0, "0.00"), (0.07, "0.07"), (0.14, "0.14")]:
        y = base_y + (tick / 0.14) * chart_h
        c.line(left_axis_x - 3, y, left_axis_x, y)
        c.setFont("Helvetica", 7)
        c.setFillColor(colors.black)
        c.drawRightString(left_axis_x - 6, y - 2, label_txt)
    c.saveState()
    c.translate(left + 16, base_y + 24)
    c.rotate(90)
    c.setFont("Helvetica", 8)
    c.drawString(0, 0, "Top-1 / Top-2")
    c.restoreState()

    # Right axis for balance
    right_axis_x = left + width - 34
    c.setStrokeColor(colors.HexColor("#6b7280"))
    c.line(right_axis_x, base_y, right_axis_x, axis_top)
    for tick, label_txt in [(0.82, "0.82"), (0.88, "0.88"), (0.94, "0.94")]:
        y = base_y + ((tick - 0.82) / 0.12) * chart_h
        c.line(right_axis_x, y, right_axis_x + 3, y)
        c.setFont("Helvetica", 7)
        c.setFillColor(colors.black)
        c.drawString(right_axis_x + 6, y - 2, label_txt)
    c.saveState()
    c.translate(left + width - 12, base_y + 28)
    c.rotate(90)
    c.setFont("Helvetica", 8)
    c.drawString(0, 0, "Balance")
    c.restoreState()

    for gx, round_key, round_label in zip(group_x, ROUND_KEYS, ROUND_LABELS):
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 8)
        c.drawCentredString(gx, base_y - 18, round_label)
        offsets = [-28, 0, 28]
        for off, (metric_key, metric_label, col) in zip(offsets, METRICS):
            val = summary[round_key][metric_key]
            if metric_key == "avg_balance_entropy":
                bar_h = ((val - 0.82) / 0.12) * chart_h
            else:
                bar_h = (val / max_heights[metric_key]) * chart_h
            c.setFillColor(col)
            c.rect(gx + off, base_y, 16, bar_h, fill=1, stroke=0)
            c.setFillColor(colors.black)
            c.setFont("Helvetica", 7)
            c.drawCentredString(gx + off + 8, base_y + bar_h + 5, f"{val:.03f}")

    # Baseline
    c.setStrokeColor(colors.HexColor("#6b7280"))
    c.line(left_axis_x, base_y, right_axis_x, base_y)

    legend_x = left + 220
    legend_y = top - 18
    for idx, (_, metric_label, col) in enumerate(METRICS):
        x = legend_x + idx * 82
        c.setFillColor(col)
        c.rect(x, legend_y - 8, 10, 10, fill=1, stroke=0)
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 8)
        c.drawString(x + 14, legend_y - 6, metric_label.replace("\n", " "))


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    summaries = {name: load(path) for name, path in DATA.items()}

    c = canvas.Canvas(str(OUT), pagesize=letter)
    W, H = letter
    c.setTitle("Domain Core Metrics by Round")
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(W / 2, H - 28, "Domain-Core Metrics Across Rounds")
    c.setFont("Helvetica", 10)
    c.drawCentredString(W / 2, H - 43, "Top-1 anchoring, top-2 blend, and balance for each corpus")

    tops = [H - 72, H - 280, H - 488]
    for top, (label, summary) in zip(tops, summaries.items()):
        draw_panel(c, label, summary, 42, top)

    c.save()
    print(OUT)


if __name__ == "__main__":
    main()
