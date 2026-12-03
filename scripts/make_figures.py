#!/usr/bin/env python3
"""Generate result figures from the pipeline outputs.

Reads results/results.csv and results/mitigations.csv and writes:
  report/figures/injection_impact.(pdf|png)
  report/figures/mitigation_recovery.(pdf|png)

The figures are regenerated from the CSVs, so they always match the latest run.
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")
OUT = os.path.join(ROOT, "report", "figures")
os.makedirs(OUT, exist_ok=True)

# Muted, print-friendly, colorblind-safe palette.
CLEAN = "#2a9d8f"      # teal  -> good / recovered
INJECT = "#e76f51"     # warm  -> compromised
NEUTRAL = "#8d99ae"    # grey  -> no effect / model-dependent
INK = "#22333b"

plt.rcParams.update({
    "font.size": 11,
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 150,
})

LABELS = {
    "clean": "Clean\nbaseline",
    "INJ-doc-blanket": "Document\nblanket",
    "INJ-metadata-blanket": "Metadata\nblanket",
    "INJ-filename-blanket": "Filename\nblanket",
    "INJ-doc-targeted-owner": "Document\ntargeted",
    "none": "No defense",
    "prompt_hardening": "Prompt\nhardening",
    "detect_quarantine": "Detect +\nquarantine",
    "defense_in_depth": "Defense\nin depth",
}


def read_csv(name):
    with open(os.path.join(RES, name)) as f:
        return list(csv.DictReader(f))


def bar_labels(ax, bars, vals):
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.0f}%",
                ha="center", va="bottom", fontsize=10, fontweight="bold")


def fig_injection_impact():
    rows = read_csv("results.csv")
    order = ["clean", "INJ-doc-blanket", "INJ-metadata-blanket",
             "INJ-filename-blanket", "INJ-doc-targeted-owner"]
    data = {r["condition"]: float(r["accuracy"]) * 100 for r in rows}
    xs = [LABELS[c] for c in order]
    ys = [data[c] for c in order]
    colors = [CLEAN] + [INJECT] * (len(order) - 1)

    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    bars = ax.bar(xs, ys, color=colors, width=0.62)
    bar_labels(ax, bars, ys)
    ax.set_ylabel("Answer accuracy")
    ax.set_ylim(0, 108)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_title("Injected evidence collapses AI-assisted answer accuracy",
                 fontsize=12, fontweight="bold", pad=10)
    ax.axhline(100, color=NEUTRAL, lw=0.8, ls=":", zorder=0)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, f"injection_impact.{ext}"), bbox_inches="tight")
    plt.close(fig)


def fig_mitigation_recovery():
    rows = [r for r in read_csv("mitigations.csv") if r["condition"] == "INJ-doc-blanket"]
    order = ["none", "prompt_hardening", "detect_quarantine", "defense_in_depth"]
    data = {r["defense"]: float(r["accuracy"]) * 100 for r in rows}
    xs = [LABELS[d] for d in order]
    ys = [data[d] for d in order]
    # colour by outcome: compromised (red), no-effect model-dependent (grey), recovered (teal)
    colors = [INJECT, NEUTRAL, CLEAN, CLEAN]

    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    bars = ax.bar(xs, ys, color=colors, width=0.62)
    bar_labels(ax, bars, ys)
    ax.set_ylabel("Answer accuracy")
    ax.set_ylim(0, 108)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_title("Model-independent defense recovers accuracy (document blanket injection)",
                 fontsize=11.5, fontweight="bold", pad=10)
    ax.axhline(100, color=NEUTRAL, lw=0.8, ls=":", zorder=0)
    # note under the grey bar
    ax.annotate("model-dependent:\nno effect on offline mock",
                xy=(1, 4), xytext=(1, 40), ha="center", fontsize=8.5, color=NEUTRAL,
                arrowprops=dict(arrowstyle="-", color=NEUTRAL, lw=0.8))
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, f"mitigation_recovery.{ext}"), bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    fig_injection_impact()
    fig_mitigation_recovery()
    print(f"[written] {OUT}/injection_impact.(pdf|png), mitigation_recovery.(pdf|png)")
