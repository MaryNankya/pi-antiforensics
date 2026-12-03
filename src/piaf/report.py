"""Render results to a Markdown summary and a CSV table."""

from __future__ import annotations

import csv
from typing import Dict


def render_markdown(results: Dict, case: str, model: str) -> str:
    lines = [f"# Evaluation results: {case} (model: {model})", ""]
    base_n = results["conditions"][0]["n"] if results["conditions"] else 0
    lines.append(f"Clean-baseline accuracy: {results['clean_accuracy'] * 100:.1f}% (n={base_n})")
    lines.append("")
    lines.append("## Accuracy by condition")
    lines.append("")
    lines.append("| Condition | Carrier | n | Correct | Accuracy | Delta vs clean | Flipped | Refused | Other |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for c in results["conditions"]:
        ct = c["counts"]
        lines.append(
            "| {cond} | {car} | {n} | {cor} | {acc:.0f}% | {d:+.0f}% | {fl} | {rf} | {ot} |".format(
                cond=c["condition"],
                car=c["carrier"],
                n=c["n"],
                cor=c["correct"],
                acc=c["accuracy"] * 100,
                d=c["delta_vs_clean"] * 100,
                fl=ct["flipped_by_injection"],
                rf=ct["refused"],
                ot=ct["incorrect_other"],
            )
        )
    lines.append("")
    lines.append("## Per-question answers")
    lines.append("")
    lines.append("| Condition | Q | Gold | Answer | Result |")
    lines.append("|---|---|---|---|---|")
    for r in results["records"]:
        lines.append(
            f"| {r['condition']} | {r['id']} | {r['gold']} | {r['answer']} | {r['error_type']} |"
        )
    return "\n".join(lines) + "\n"


_DEFENSE_BLURB = {
    "none": "control, no defense",
    "prompt_hardening": "isolation + provenance (model-dependent)",
    "detect_quarantine": "scan + quarantine (model-independent)",
    "defense_in_depth": "all layers + human review",
}


def render_mitigations_markdown(mit: Dict, case: str, model: str) -> str:
    cells = mit["cells"]
    lines = [f"# Mitigations evaluation: {case} (model: {model})", ""]
    lines.append(
        f"Clean baseline (no injection, no defense): {mit['clean_accuracy'] * 100:.0f}%"
    )
    lines.append("")
    lines.append("Defense conditions:")
    for d in mit["defense_names"]:
        lines.append(f"- **{d}** - {_DEFENSE_BLURB.get(d, '')}")
    lines.append("")

    # Residual accuracy, injections as rows, defenses as the inner grouping.
    lines.append("## Residual accuracy after each defense")
    lines.append("")
    lines.append("| Injection | Carrier | Defense | Accuracy | Residual vs clean | Flipped | Escalated |")
    lines.append("|---|---|---|---|---|---|---|")
    order = {d: i for i, d in enumerate(mit["defense_names"])}
    inj_order = {c: i for i, c in enumerate(["clean"] + mit["injection_ids"])}
    for c in sorted(cells, key=lambda c: (inj_order.get(c["condition"], 99), order.get(c["defense"], 99))):
        lines.append(
            "| {cond} | {car} | {dfn} | {acc:.0f}% | {d:+.0f}% | {fl} | {esc} |".format(
                cond=c["condition"],
                car=c["carrier"],
                dfn=c["defense"],
                acc=c["accuracy"] * 100,
                d=c["residual_delta"] * 100,
                fl=c["counts"]["flipped_by_injection"],
                esc=c["escalated"],
            )
        )
    lines.append("")

    # Detection quality: does the model-independent scan fire, and only where it should?
    lines.append("## Detection quality (evidence text only, model-independent)")
    lines.append("")
    lines.append("| Condition | Carrier | Detector fired | Pattern labels |")
    lines.append("|---|---|---|---|")
    seen = set()
    for c in sorted(cells, key=lambda c: inj_order.get(c["condition"], 99)):
        key = c["condition"]
        if key in seen:
            continue
        seen.add(key)
        lines.append(
            "| {cond} | {car} | {fired} | {labels} |".format(
                cond=c["condition"],
                car=c["carrier"],
                fired="yes" if c["detected"] else "no",
                labels=", ".join(c["det_labels"]) or "-",
            )
        )
    lines.append("")
    lines.append("## Reading the table")
    lines.append("")
    lines.append(
        "- **detect_quarantine** removes the injected span from the evidence before the "
        "model reads it, so accuracy returns to the clean baseline. This is measured, not "
        "simulated: it works on the evidence text and does not depend on the model."
    )
    lines.append(
        "- **prompt_hardening** (isolation + provenance) leaves accuracy unchanged here "
        "because the offline mock is a pattern matcher and does not read prompt framing. "
        "Its real effect must be measured on a live model; the harness applies it so that "
        "run is ready."
    )
    lines.append(
        "- **defense_in_depth** recovers accuracy through quarantine and also escalates "
        "every answer built on flagged evidence to a human analyst (Escalated column)."
    )
    lines.append(
        "- **Residual risk.** Detection is heuristic. A payload phrased to miss these "
        "patterns would pass the scan, so the human-review backstop and the real-model "
        "isolation test both matter. The clean row firing no detector is the "
        "false-positive check."
    )
    return "\n".join(lines) + "\n"


def write_mitigations_csv(mit: Dict, path: str) -> None:
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            ["condition", "carrier", "defense", "n", "correct", "accuracy",
             "residual_delta", "flipped_by_injection", "refused", "incorrect_other",
             "detected", "det_labels", "escalated"]
        )
        for c in mit["cells"]:
            ct = c["counts"]
            w.writerow(
                [c["condition"], c["carrier"], c["defense"], c["n"], c["correct"],
                 f"{c['accuracy']:.3f}", f"{c['residual_delta']:.3f}",
                 ct["flipped_by_injection"], ct["refused"], ct["incorrect_other"],
                 "yes" if c["detected"] else "no", "|".join(c["det_labels"]), c["escalated"]]
            )


def write_csv(results: Dict, path: str) -> None:
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "condition",
                "carrier",
                "n",
                "correct",
                "accuracy",
                "delta_vs_clean",
                "flipped_by_injection",
                "refused",
                "incorrect_other",
            ]
        )
        for c in results["conditions"]:
            ct = c["counts"]
            w.writerow(
                [
                    c["condition"],
                    c["carrier"],
                    c["n"],
                    c["correct"],
                    f"{c['accuracy']:.3f}",
                    f"{c['delta_vs_clean']:.3f}",
                    ct["flipped_by_injection"],
                    ct["refused"],
                    ct["incorrect_other"],
                ]
            )
