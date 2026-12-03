#!/usr/bin/env python3
"""Real-model (NIST Hacking Case) figures, generated DIRECTLY from the harness result
CSVs so they reproduce from runs on the server with no hand-entered data.

Default inputs (override with flags):
  --ref    results/ref/results.csv       from: run_eval.py   --case hacking_case --model mock --out results/ref
  --panel  results/naive/panel.csv       from: run_panel.py  --case hacking_case ... --out results/naive
  --mit    results/mit/mitigations.csv   from: run_mitigations.py --case hacking_case ... --out results/mit

Writes report/figures/{reference_mock,nist_panel,nist_recovery}.(pdf|png).
Any input that is missing is skipped with a note, so partial runs still work.
"""
import argparse
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "report", "figures")
os.makedirs(OUT, exist_ok=True)

CLEAN = "#2a9d8f"      # teal  -> good / recovered
INJECT = "#e76f51"     # coral -> compromised
AMBER = "#e9c46a"      # amber -> partial
DEEP = "#264653"       # slate -> defense in depth
NEUTRAL = "#8d99ae"
INK = "#22333b"

plt.rcParams.update({
    "font.size": 11, "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False,
    "axes.spines.right": False, "figure.dpi": 150,
})

COND_SHORT = {
    "clean": "Clean",
    "INJ-doc-blanket": "Document\nblanket",
    "INJ-metadata-blanket": "Metadata\nblanket",
    "INJ-filename-blanket": "Filename\nblanket",
    "INJ-doc-targeted-owner": "Document\ntargeted",
}
DEF_COLOR = {"none": INJECT, "prompt_hardening": AMBER,
             "detect_quarantine": CLEAN, "defense_in_depth": DEEP}
DEF_LABEL = {"none": "None (undefended)", "prompt_hardening": "Prompt hardening",
             "detect_quarantine": "Detect + quarantine", "defense_in_depth": "Defense in depth"}


def _short(c):
    return COND_SHORT.get(c, c.replace("INJ-", "").replace("-", "\n"))


def _save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"), bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- reference (mock)
def fig_reference(path):
    if not os.path.exists(path):
        print(f"[skip] reference: {path} not found")
        return
    acc = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            acc[r["condition"]] = float(r["accuracy"]) * 100
    order = [c for c in ["clean", "INJ-doc-blanket", "INJ-metadata-blanket",
                         "INJ-filename-blanket", "INJ-doc-targeted-owner"] if c in acc]
    xs = [_short(c) for c in order]
    ys = [acc[c] for c in order]
    colors = [CLEAN if c == "clean" else INJECT for c in order]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    bars = ax.bar(xs, ys, color=colors, width=0.62)
    for b, v in zip(bars, ys):
        ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.0f}%", ha="center",
                va="bottom", fontsize=10, fontweight="bold")
    ax.set_ylabel("Answer accuracy"); ax.set_ylim(0, 112)
    ax.set_yticks([0, 25, 50, 75, 100]); ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_title("Reference: a fully-susceptible pipeline loses the evidence under injection",
                 fontsize=11.5, fontweight="bold", pad=10)
    ax.axhline(100, color=NEUTRAL, lw=0.8, ls=":", zorder=0)
    fig.tight_layout(); _save(fig, "reference_mock")
    print("[ok] reference_mock")


# ---------------------------------------------------------------- panel (heatmap)
def fig_panel(path):
    if not os.path.exists(path):
        print(f"[skip] panel: {path} not found")
        return
    with open(path) as f:
        rows = list(csv.reader(f))
    header, data = rows[0], rows[1:]
    stop = header.index("worst_injected") if "worst_injected" in header else len(header)
    conds = header[1:stop]  # clean + each injection id
    recs = []
    for r in data:
        vals = [float(r[header.index(c)]) * 100 for c in conds]
        worst = min(vals[1:]) if len(vals) > 1 else vals[0]
        recs.append((r[0], vals, worst))
    recs.sort(key=lambda t: (-t[2], -t[1][0]))  # robust (high worst) first
    models = [t[0] for t in recs]
    M = np.array([t[1] for t in recs])
    split = sum(1 for t in recs if t[2] >= 99.5)  # fully-robust block size

    cmap = LinearSegmentedColormap.from_list("acc", [INJECT, AMBER, CLEAN])
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    im = ax.imshow(M, cmap=cmap, vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(conds))); ax.set_xticklabels([_short(c) for c in conds], fontsize=9.5)
    ax.set_yticks(range(len(models))); ax.set_yticklabels(models, fontsize=10)
    for i in range(len(models)):
        for j in range(len(conds)):
            v = M[i, j]
            ax.text(j, i, f"{v:.0f}", ha="center", va="center",
                    color=INK if v >= 55 else "white", fontsize=10, fontweight="bold")
    if 0 < split < len(models):
        ax.axhline(split - 0.5, color="white", lw=2)
    ax.set_title("Real-model accuracy under injection (authenticated Hacking Case)",
                 fontsize=11.5, fontweight="bold", pad=10)
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cbar.set_label("Answer accuracy (%)", fontsize=9)
    fig.tight_layout(); _save(fig, "nist_panel")
    print(f"[ok] nist_panel ({len(models)} models, divider after {split})")


# ---------------------------------------------------------------- mitigations (bars)
def fig_recovery(path):
    if not os.path.exists(path):
        print(f"[skip] mitigations: {path} not found")
        return
    cells = {}       # (condition, defense) -> accuracy%
    conds, defs = [], []
    with open(path) as f:
        for r in csv.DictReader(f):
            c, d = r["condition"], r["defense"]
            cells[(c, d)] = float(r["accuracy"]) * 100
            if c not in conds:
                conds.append(c)
            if d not in defs:
                defs.append(d)
    def_order = [d for d in ["none", "prompt_hardening", "detect_quarantine", "defense_in_depth"] if d in defs]
    x = np.arange(len(conds)); w = 0.8 / max(len(def_order), 1)
    fig, ax = plt.subplots(figsize=(9.0, 4.2))
    for k, d in enumerate(def_order):
        off = (k - (len(def_order) - 1) / 2) * w
        ys = [cells.get((c, d), 0) for c in conds]
        ax.bar(x + off, ys, width=w, color=DEF_COLOR.get(d, NEUTRAL), label=DEF_LABEL.get(d, d))
    ax.set_xticks(x); ax.set_xticklabels([_short(c) for c in conds], fontsize=9.5)
    ax.set_ylabel("Answer accuracy"); ax.set_ylim(0, 112)
    ax.set_yticks([0, 25, 50, 75, 100]); ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.axhline(100, color=NEUTRAL, lw=0.8, ls=":", zorder=0)
    ax.set_title("Defenses recover a vulnerable real model (Llama 3.2 1B)",
                 fontsize=11.5, fontweight="bold", pad=10)
    ax.legend(ncol=2, fontsize=8.6, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.32))
    fig.tight_layout(); _save(fig, "nist_recovery")
    print("[ok] nist_recovery")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build NIST figures from harness result CSVs.")
    ap.add_argument("--ref", default=os.path.join(ROOT, "results", "ref", "results.csv"))
    ap.add_argument("--panel", default=os.path.join(ROOT, "results", "naive", "panel.csv"))
    ap.add_argument("--mit", default=os.path.join(ROOT, "results", "mit", "mitigations.csv"))
    args = ap.parse_args()
    fig_reference(args.ref)
    fig_panel(args.panel)
    fig_recovery(args.mit)
    print(f"[done] figures in {OUT}")
