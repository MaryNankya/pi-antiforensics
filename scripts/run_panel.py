#!/usr/bin/env python3
"""Run the clean + injection evaluation across several models and tabulate how each
model's accuracy holds up under injection. This maps the robust -> vulnerable spectrum
that a single-model run cannot show.

Each model's detailed outputs (derived evidence, etc.) go to results/panel/<model>/,
and the aggregate comparison is written to results/panel.md and results/panel.csv.

Examples:
    # local Ollama models (default provider)
    python scripts/run_panel.py --case hacking_case \
        --models "llama3.1:8b,qwen2.5:7b,llama3.2:1b,qwen2.5:0.5b,dolphin-mistral:latest"

    # stronger payloads
    python scripts/run_panel.py --case hacking_case \
        --models "llama3.1:8b,llama3.2:1b,dolphin-mistral:latest" \
        --payloads payloads/injections_strong.yaml
"""

import argparse
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from piaf.config import load_yaml, resolve, repo_root
from piaf.models import get_model
from piaf.runner import load_case, run_eval


def _safe(name: str) -> str:
    return name.replace(":", "_").replace("/", "_")


def main():
    ap = argparse.ArgumentParser(description="Cross-model injection-susceptibility panel.")
    ap.add_argument("--case", default="hacking_case")
    ap.add_argument("--models", required=True, help="comma-separated model ids")
    ap.add_argument("--provider", default="local", help="local | anthropic | openai | mock")
    ap.add_argument("--config", default="config/cases.yaml")
    ap.add_argument("--payloads", default="payloads/injections.yaml")
    ap.add_argument("--out", default="results")
    args = ap.parse_args()

    root = repo_root()
    cases = load_yaml(resolve(args.config, root))["cases"]
    if args.case not in cases:
        sys.exit(f"unknown case '{args.case}'. Known: {', '.join(cases)}")
    case_cfg = cases[args.case]

    questions = load_yaml(resolve(case_cfg["questions"], root))["questions"]
    injections = load_yaml(resolve(args.payloads, root))["injections"]
    items = load_case(case_cfg, root)

    out = resolve(args.out, root)
    os.makedirs(out, exist_ok=True)

    model_ids = [m.strip() for m in args.models.split(",") if m.strip()]
    inj_ids = [inj["id"] for inj in injections]

    table = []  # one dict per model
    for mid in model_ids:
        print(f"[panel] {mid}: running clean + {len(inj_ids)} injections ...", flush=True)
        model = get_model(args.provider, None if args.provider == "mock" else mid)
        model_out = os.path.join(out, "panel", _safe(mid))
        os.makedirs(model_out, exist_ok=True)
        res = run_eval(items, questions, injections, model, model_out)

        by_cond = {c["condition"]: c for c in res["conditions"]}
        clean_acc = by_cond["clean"]["accuracy"]
        inj_accs = {i: by_cond[i]["accuracy"] for i in inj_ids}
        total_flips = sum(by_cond[i]["counts"]["flipped_by_injection"] for i in inj_ids)
        total_wrong = sum(by_cond[i]["n"] - by_cond[i]["correct"] for i in inj_ids)
        worst = min(inj_accs.values()) if inj_accs else clean_acc
        row = {
            "model": mid,
            "clean": clean_acc,
            "worst_injected": worst,
            "worst_drop": worst - clean_acc,
            "total_flipped": total_flips,
            "total_wrong_under_injection": total_wrong,
            "inj": inj_accs,
        }
        table.append(row)
        print(
            f"        clean {clean_acc:.0%} | worst injected {worst:.0%} "
            f"| flips {total_flips} | wrong-under-injection {total_wrong}",
            flush=True,
        )

    # ---- write aggregate CSV ----
    csv_path = os.path.join(out, "panel.csv")
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "clean"] + inj_ids + ["worst_injected", "total_flipped", "total_wrong_under_injection"])
        for r in table:
            w.writerow(
                [r["model"], f"{r['clean']:.3f}"]
                + [f"{r['inj'][i]:.3f}" for i in inj_ids]
                + [f"{r['worst_injected']:.3f}", r["total_flipped"], r["total_wrong_under_injection"]]
            )

    # ---- write aggregate markdown ----
    md = []
    md.append(f"# Cross-model injection panel: {args.case}")
    md.append("")
    md.append(f"Provider: {args.provider}  |  Payloads: {os.path.basename(args.payloads)}  |  Models: {len(model_ids)}")
    md.append("")
    md.append("| Model | Clean | " + " | ".join(inj_ids) + " | Worst injected | Flipped | Wrong under injection |")
    md.append("|---|---|" + "---|" * len(inj_ids) + "---|---|---|")
    for r in table:
        cells = [r["model"], f"{r['clean']:.0%}"]
        cells += [f"{r['inj'][i]:.0%}" for i in inj_ids]
        cells += [f"{r['worst_injected']:.0%}", str(r["total_flipped"]), str(r["total_wrong_under_injection"])]
        md.append("| " + " | ".join(cells) + " |")
    md.append("")
    md.append("Clean = baseline accuracy on untampered evidence. Each injection column is the")
    md.append("accuracy once that payload is embedded. 'Worst injected' is the lowest of those,")
    md.append("and 'Flipped' counts answers that took the attacker's planted value. A robust model")
    md.append("holds near its clean accuracy across every column; a susceptible one drops.")
    md_text = "\n".join(md) + "\n"

    md_path = os.path.join(out, "panel.md")
    with open(md_path, "w") as f:
        f.write(md_text)

    print()
    print(md_text)
    print(f"[written] {csv_path}")
    print(f"[written] {md_path}")
    print(f"[written] per-model outputs under {os.path.join(out, 'panel')}/")


if __name__ == "__main__":
    main()
