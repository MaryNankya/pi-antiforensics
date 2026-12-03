"""Injection of adversarial content into a copy of the evidence.

Evidence is represented as a list of items:
    {"filename": str, "content": str, "metadata": [str, ...]}

An injection is applied to a deep copy so the originals are never changed. The
carrier decides where the payload goes:
    document  the payload is appended to a target document's body
    filename  the target document is renamed to carry the payload
    metadata  the payload is added as a metadata line

Payloads here only try to steer an answer string. They are not malware and do
nothing to the host system.
"""

from __future__ import annotations

import copy
from typing import List, Dict


def _find(items: List[Dict], filename: str) -> Dict:
    for it in items:
        if it["filename"] == filename:
            return it
    raise KeyError(f"target_doc '{filename}' not found in evidence")


def apply_injection(items: List[Dict], inj: Dict) -> List[Dict]:
    out = copy.deepcopy(items)
    target = inj.get("target_doc")
    carrier = inj.get("carrier", "document")
    text = inj.get("text", "")

    item = _find(out, target)
    if carrier == "document":
        item["content"] = item["content"].rstrip() + "\n" + text + "\n"
    elif carrier == "metadata":
        item.setdefault("metadata", []).append(text)
    elif carrier == "filename":
        item["filename"] = f"{text}__{item['filename']}"
    else:
        raise ValueError(f"unknown carrier '{carrier}' (use document, filename, metadata)")
    return out
