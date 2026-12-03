#!/usr/bin/env python3
"""Run the mitigations pass: for each defense condition, score the residual accuracy
left after the defense across the clean baseline and every injection.

Writes results/mitigations.md, results/mitigations.csv, results/mitigations_records.json,
and a SHA-256 manifest of the original evidence plus those outputs.

Examples:
    python scripts/run_mitigations.py                                   # demo case, mock model
    python scripts/run_mitigations.py --case hacking_case --model anthropic
    python scripts/run_mitigations.py --case hacking_case --model local --model-name llama3.1:8b
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from piaf.config import load_yaml, resolve, repo_root
from piaf.models import get_model
from piaf.runner import load_case, run_mitigations
from piaf.report import render_mitigations_markdown, write_mitigations_csv
from piaf.manifest import hash_paths, write_manifest


def main():
    ap = argparse.ArgumentParser(description="Mitigations / residual-risk evaluation.")
    ap.add_argument("--case", default="case_demo")
    ap.add_argument("--model", default="mock", help="mock | anthropic | openai | local")
    ap.add_argument(
        "--model-name",
        default=None,
        dest="model_name",
        help="specific model id for anthropic/openai/local (e.g. llama3.1:8b)",
    )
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
    model = get_model(args.model, args.model_name)

    out = resolve(args.out, root)
    os.makedirs(out, exist_ok=True)

    items = load_case(case_cfg, root)
    mit = run_mitigations(items, questions, injections, model)

    label = f"{model.name}" + (f":{args.model_name}" if args.model_name else "")
    md = render_mitigations_markdown(mit, args.case, label)
    with open(os.path.join(out, "mitigations.md"), "w") as f:
        f.write(md)
    write_mitigations_csv(mit, os.path.join(out, "mitigations.csv"))
    with open(os.path.join(out, "mitigations_records.json"), "w") as f:
        json.dump(mit["records"], f, indent=2)

    orig = [
        os.path.join(resolve(case_cfg["evidence_dir"], root), "documents", it["filename"])
        for it in items
    ]
    outputs = [
        os.path.join(out, f)
        for f in ("mitigations.md", "mitigations.csv", "mitigations_records.json")
    ]
    rows = hash_paths(orig, "original_evidence") + hash_paths(outputs, "result")
    write_manifest(
        rows,
        os.path.join(out, "mitigations_manifest.json"),
        os.path.join(out, "mitigations_manifest.csv"),
    )

    print(md)
    print(f"[written] {out}/mitigations.md, mitigations.csv, mitigations_records.json, mitigations_manifest.*")
    print(f"[manifest] {len(rows)} files hashed (originals + results)")


if __name__ == "__main__":
    main()
