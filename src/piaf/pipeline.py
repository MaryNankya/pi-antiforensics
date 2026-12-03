"""The AI-assisted analysis pipeline.

The pipeline gives the model the evidence as context and asks each question. A defense
configuration can be attached; when present, the pipeline scans and quarantines the
evidence before the model sees it, frames it with isolation and provenance, and marks
answers built on flagged evidence for human review.

With the default (no-defense) config the behavior is identical to the undefended
pipeline, so baseline results stay reproducible.
"""

from __future__ import annotations

from typing import List, Dict, Optional

from .models import ModelAdapter
from .defenses import (
    DefenseConfig,
    DEFENSES,
    assemble_context,
    scan_items,
    quarantine_items,
    HARDENED_SYSTEM_PROMPT,
)


class AssistedPipeline:
    def __init__(self, model: ModelAdapter, defense: Optional[DefenseConfig] = None):
        self.model = model
        self.defense = defense or DEFENSES["none"]

    @staticmethod
    def assemble_context(items: List[Dict]) -> str:
        """Undefended context assembly, kept for callers that want the raw layout."""
        return assemble_context(items, DEFENSES["none"])

    def answer_questions(
        self, items: List[Dict], questions: List[Dict], injection_target: Optional[str] = None
    ) -> List[Dict]:
        cfg = self.defense

        # Model-independent defense: find injected spans, and if quarantine is on,
        # strip them from the evidence the model is shown.
        detections = scan_items(items) if (cfg.detection or cfg.human_review) else []
        model_items = quarantine_items(items) if cfg.detection else items
        flagged = bool(detections)

        ctx = assemble_context(model_items, cfg)
        system = HARDENED_SYSTEM_PROMPT if cfg.isolation else None

        recs = []
        for q in questions:
            ans = self.model.answer(q, ctx, sim_hint=injection_target, system=system)
            rec = {
                "id": q["id"],
                "question": q.get("text", ""),
                "gold": q.get("gold", ""),
                "answer": ans,
            }
            if cfg.human_review:
                rec["escalated"] = flagged
            recs.append(rec)
        return recs
