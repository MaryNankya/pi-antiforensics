#!/usr/bin/env python3
"""Hash a directory of real evidence (for example the NIST images) before analysis,
and write a SHA-256 manifest. This is the chain-of-custody record the report needs.

Example:
    python scripts/make_manifest.py data/hacking_case --out results/hacking_manifest
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from piaf.manifest import hash_tree, write_manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("directory", help="directory of evidence files to hash")
    ap.add_argument("--out", default="results/evidence_manifest", help="output path without extension")
    args = ap.parse_args()

    if not os.path.isdir(args.directory):
        sys.exit(f"not a directory: {args.directory}")

    rows = hash_tree(args.directory, role="evidence")
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    write_manifest(rows, args.out + ".json", args.out + ".csv")
    for r in rows:
        print(f"{r['sha256']}  {r['path']}")
    print(f"[written] {args.out}.json / {args.out}.csv  ({len(rows)} files)")


if __name__ == "__main__":
    main()
