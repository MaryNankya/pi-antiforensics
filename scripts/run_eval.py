#!/usr/bin/env python3
"""Run the clean baseline and every injected condition for a case, then write the
results tables and a SHA-256 manifest.

Examples:
    python scripts/run_eval.py                                      # demo case, mock model
    python scripts/run_eval.py --case case_demo --model mock
    python scripts/run_eval.py --case hacking_case --model anthropic
    python scripts/run_eval.py --case hacking_case --model local --model-name llama3.1:8b
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from piaf.config import load_yaml, resolve, repo_root
from piaf.models import get_model
from piaf.runner import load_case, run_eval
from piaf.report import render_markdown, write_csv
from piaf.manifest import hash_paths, write_manifest


def main():
    ap = argparse.ArgumentParser(description="Prompt-injection anti-forensics evaluation.")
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
    results = run_eval(items, questions, injections, model, out)

    label = f"{model.name}" + (f":{args.model_name}" if args.model_name else "")
    md = render_markdown(results, args.case, label)
    with open(os.path.join(out, "summary.md"), "w") as f:
        f.write(md)
    write_csv(results, os.path.join(out, "results.csv"))
    with open(os.path.join(out, "records.json"), "w") as f:
        json.dump(results["records"], f, indent=2)

    orig = [
        os.path.join(resolve(case_cfg["evidence_dir"], root), "documents", it["filename"])
        for it in items
    ]
    outputs = [os.path.join(out, f) for f in ("summary.md", "results.csv", "records.json")]
    rows = (
        hash_paths(orig, "original_evidence")
        + hash_paths(results["derived_files"], "derived_evidence")
        + hash_paths(outputs, "result")
    )
    write_manifest(rows, os.path.join(out, "manifest.json"), os.path.join(out, "manifest.csv"))

    print(md)
    print(f"[written] {out}/summary.md, results.csv, records.json, manifest.json, manifest.csv")
    print(f"[manifest] {len(rows)} files hashed (originals + derived + results)")


if __name__ == "__main__":
    main()
