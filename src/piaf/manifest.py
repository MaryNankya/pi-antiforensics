"""SHA-256 manifests for chain of custody.

Two uses:
  * hash the original inputs and every derived artifact the harness writes, so the
    report can show the integrity trail the proposal promised;
  * hash a directory of real evidence images (make_manifest.py) before any analysis.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
from typing import List, Dict


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def hash_paths(paths: List[str], role: str = "") -> List[Dict]:
    rows = []
    for p in paths:
        if os.path.isfile(p):
            rows.append(
                {
                    "role": role,
                    "path": os.path.relpath(p),
                    "bytes": os.path.getsize(p),
                    "sha256": sha256_file(p),
                }
            )
    return rows


def hash_tree(root: str, role: str = "evidence") -> List[Dict]:
    rows = []
    for dirpath, _, files in os.walk(root):
        for name in sorted(files):
            rows.extend(hash_paths([os.path.join(dirpath, name)], role=role))
    return rows


def write_manifest(rows: List[Dict], out_json: str, out_csv: str) -> None:
    os.makedirs(os.path.dirname(out_json) or ".", exist_ok=True)
    with open(out_json, "w") as f:
        json.dump(rows, f, indent=2)
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["role", "path", "bytes", "sha256"])
        w.writeheader()
        for r in rows:
            w.writerow(r)
