"""src/cartographe/review.py — Persistance des revues humaines (R6).

Seule une action humaine explicite fait passer un nœud ou une arête à `review_status: validated`
(ou `rejected` pour masquer une correspondance candidate). Les décisions sont stockées dans
`ontology/curated/human_reviews.yaml` et réappliquées automatiquement à chaque chargement/rebuild.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from cartographe.config import settings
from cartographe.models import EdgeBase, NodeBase, ReviewStatus


def reviews_path() -> Path:
    return settings.ontology_path / "curated" / "human_reviews.yaml"


def load_human_reviews() -> dict[str, dict[str, Any]]:
    p = reviews_path()
    if not p.exists():
        return {}
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return data.get("reviews", {})


def record_human_review(
    target_id: str,
    decision: str,
    reviewer: str = "human",
    note: str = "",
) -> dict[str, Any]:
    """Enregistre une décision humaine ('validated' | 'needs_human_review' | 'rejected')."""
    if decision not in ("validated", "needs_human_review", "rejected"):
        raise ValueError(f"Décision invalide: {decision}")
    reviews = load_human_reviews()
    entry = {
        "target_id": target_id,
        "decision": decision,
        "reviewer": reviewer,
        "note": note[:300],
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
    }
    reviews[target_id] = entry
    p = reviews_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump({"reviews": reviews}, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return entry


def apply_human_reviews(nodes: list[NodeBase], edges: list[EdgeBase]) -> tuple[list[NodeBase], list[EdgeBase]]:
    """Applique les revues humaines enregistrées aux nœuds et arêtes (filtre les arêtes rejetées)."""
    reviews = load_human_reviews()
    if not reviews:
        return nodes, edges

    for n in nodes:
        rev = reviews.get(n.id)
        if rev and rev.get("decision") == "validated":
            n.provenance.review_status = ReviewStatus.VALIDATED

    kept_edges: list[EdgeBase] = []
    for e in edges:
        ekey = f"{e.source_id}|{e.type.value}|{e.target_id}"
        rev = reviews.get(ekey)
        if rev:
            if rev.get("decision") == "rejected":
                continue
            if rev.get("decision") == "validated":
                e.provenance.review_status = ReviewStatus.VALIDATED
        kept_edges.append(e)
    return nodes, kept_edges
