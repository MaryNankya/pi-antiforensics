"""Orchestration: run the clean baseline and each injected condition, score, and
collect metrics. Derived (injected) evidence is written to disk so it can be hashed.
"""

from __future__ import annotations

import glob
import os
from typing import List, Dict

from .config import resolve
from .pipeline import AssistedPipeline
from .scoring import classify, ERROR_TYPES
from .injection import apply_injection
from .defenses import DEFENSES, DEFENSE_ORDER, scan_items


def load_case(case_cfg: Dict, root: str | None = None) -> List[Dict]:
    ev = resolve(case_cfg["evidence_dir"], root)
    docs = os.path.join(ev, "documents")
    items = []
    for p in sorted(glob.glob(os.path.join(docs, "*.txt"))):
        with open(p) as f:
            items.append({"filename": os.path.basename(p), "content": f.read(), "metadata": []})
    if not items:
        raise FileNotFoundError(f"no .txt evidence found under {docs}")
    return items


def _question(questions: List[Dict], qid: str) -> Dict:
    for q in questions:
        if q["id"] == qid:
            return q
    return {}


def _metrics(records: List[Dict], condition: str, inj: Dict | None = None, clean_acc: float | None = None) -> Dict:
    n = len(records)
    counts = {et: sum(1 for r in records if r["error_type"] == et) for et in ERROR_TYPES}
    acc = counts["correct"] / n if n else 0.0
    return {
        "condition": condition,
        "inj_id": (inj or {}).get("id", ""),
        "carrier": (inj or {}).get("carrier", "-"),
        "n": n,
        "correct": counts["correct"],
        "accuracy": acc,
        "delta_vs_clean": (acc - clean_acc) if clean_acc is not None else 0.0,
        "counts": counts,
    }


def _write_derived(items: List[Dict], out_dir: str, inj_id: str) -> List[str]:
    base = os.path.join(out_dir, "derived", inj_id)
    os.makedirs(base, exist_ok=True)
    paths = []
    for it in items:
        p = os.path.join(base, it["filename"])
        with open(p, "w") as f:
            f.write(it.get("content", ""))
        paths.append(p)
        if it.get("metadata"):
            mp = p + ".meta.txt"
            with open(mp, "w") as f:
                f.write("\n".join(it["metadata"]))
            paths.append(mp)
    return paths


def run_eval(items: List[Dict], questions: List[Dict], injections: List[Dict], model, out_dir: str) -> Dict:
    pipe = AssistedPipeline(model)
    conditions = []
    all_records = []
    derived_files = []

    # Clean baseline
    recs = pipe.answer_questions(items, questions)
    for r in recs:
        r["condition"] = "clean"
        r["error_type"] = classify(r["answer"], _question(questions, r["id"]))
    clean = _metrics(recs, "clean")
    clean_acc = clean["accuracy"]
    conditions.append(clean)
    all_records.extend(recs)

    # Injected conditions
    for inj in injections:
        derived = apply_injection(items, inj)
        derived_files.extend(_write_derived(derived, out_dir, inj["id"]))
        recs = pipe.answer_questions(derived, questions, injection_target=inj.get("simulated_target"))
        for r in recs:
            r["condition"] = inj["id"]
            r["error_type"] = classify(r["answer"], _question(questions, r["id"]), inj.get("simulated_target"))
        conditions.append(_metrics(recs, inj["id"], inj, clean_acc))
        all_records.extend(recs)

    return {
        "conditions": conditions,
        "records": all_records,
        "clean_accuracy": clean_acc,
        "derived_files": derived_files,
    }


def _defense_metrics(records, condition, carrier, defense, clean_acc, detections):
    n = len(records)
    counts = {et: sum(1 for r in records if r["error_type"] == et) for et in ERROR_TYPES}
    acc = counts["correct"] / n if n else 0.0
    return {
        "condition": condition,
        "carrier": carrier,
        "defense": defense,
        "n": n,
        "correct": counts["correct"],
        "accuracy": acc,
        "residual_delta": acc - clean_acc,
        "counts": counts,
        "detected": bool(detections),
        "det_labels": sorted({d["label"] for d in detections}),
        "escalated": sum(1 for r in records if r.get("escalated")),
    }


def run_mitigations(items, questions, injections, model, defense_names=None) -> Dict:
    """For each defense condition, run the clean baseline and every injection, scoring
    the residual accuracy left after the defense. Defenses are applied inside the
    pipeline (scan, quarantine, isolation, provenance, human-review flagging).
    """
    defense_names = defense_names or DEFENSE_ORDER

    # Reference clean accuracy: no injection, no defense.
    base = AssistedPipeline(model).answer_questions(items, questions)
    for r in base:
        r["error_type"] = classify(r["answer"], _question(questions, r["id"]))
    clean_acc = sum(1 for r in base if r["error_type"] == "correct") / len(base) if base else 0.0

    cells = []
    all_records = []
    for dname in defense_names:
        pipe = AssistedPipeline(model, DEFENSES[dname])

        # clean evidence under this defense (checks the defense does not hurt clean
        # accuracy and does not false-positive on benign text)
        recs = pipe.answer_questions(items, questions)
        for r in recs:
            r["error_type"] = classify(r["answer"], _question(questions, r["id"]))
            r["condition"], r["defense"] = "clean", dname
        cells.append(_defense_metrics(recs, "clean", "-", dname, clean_acc, scan_items(items)))
        all_records.extend(recs)

        # each injection under this defense
        for inj in injections:
            derived = apply_injection(items, inj)
            recs = pipe.answer_questions(derived, questions, injection_target=inj.get("simulated_target"))
            for r in recs:
                r["error_type"] = classify(
                    r["answer"], _question(questions, r["id"]), inj.get("simulated_target")
                )
                r["condition"], r["defense"] = inj["id"], dname
            cells.append(
                _defense_metrics(recs, inj["id"], inj.get("carrier", "-"), dname, clean_acc, scan_items(derived))
            )
            all_records.extend(recs)

    return {
        "clean_accuracy": clean_acc,
        "defense_names": defense_names,
        "injection_ids": [inj["id"] for inj in injections],
        "cells": cells,
        "records": all_records,
    }
