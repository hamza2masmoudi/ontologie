"""src/cartographe/retrieve/score.py — Fonction de score déterministe (§5.4).

Propriétés garanties :
- Déterminisme absolu (tie-breaking sur node.id).
- Monotonie par rapport à la qualité d'ancrage et à la proximité dans le graphe.
- Borné dans [0.0, 1.0].
"""

from __future__ import annotations

from typing import Any

from cartographe.models import AssertedBy, ForceNorme, NodeBase, ReviewStatus
from cartographe.nlu.anchor import load_thresholds


def compute_score(
    node: NodeBase,
    anchor_score: float,
    hops: int,
    edge_types_along_path: list[str] | None = None,
    lexical_overlap: float = 0.0,
    thresholds: dict[str, Any] | None = None,
) -> float:
    """Calcule le score de pertinence déterministe d'un nœud dans [0.0, 1.0]."""
    cfg = (thresholds or load_thresholds()).get("scoring", {})
    decay = float(cfg.get("distance_decay", 0.45))
    edge_weights: dict[str, float] = cfg.get("edge_weights", {})
    force_weights: dict[str, float] = cfg.get("force_weights", {})

    # 1. Composante distance (décroissance monotone avec le nombre de sauts)
    dist_factor = 1.0 / (1.0 + decay * max(0, hops))

    # 2. Poids moyen des arêtes du chemin
    if edge_types_along_path:
        path_weight = sum(float(edge_weights.get(et, 0.70)) for et in edge_types_along_path) / len(edge_types_along_path)
    else:
        path_weight = 1.0

    # 3. Qualité d'ancrage + chevauchement lexical direct
    base = max(0.0, min(1.0, anchor_score)) * dist_factor * path_weight
    lex_boost = 0.25 * max(0.0, min(1.0, lexical_overlap))

    # 4. Bonus / malus de provenance et statut de revue (R6 : jamais de fausse validation)
    prov_bonus = 0.0
    if node.provenance.review_status == ReviewStatus.VALIDATED:
        prov_bonus = float(cfg.get("review_bonus_validated", 0.12))
    elif node.provenance.asserted_by == AssertedBy.SOURCE:
        prov_bonus = float(cfg.get("review_bonus_source", 0.08))
    elif node.provenance.review_status == ReviewStatus.NEEDS_HUMAN_REVIEW:
        prov_bonus = float(cfg.get("review_penalty_needs_review", -0.05))

    # 5. Bonus de force normative
    force_bonus = 0.0
    if node.force is not None:
        f_val = node.force.value if isinstance(node.force, ForceNorme) else str(node.force)
        force_bonus = float(force_weights.get(f_val, 0.0))

    raw = base + lex_boost + prov_bonus + force_bonus
    return round(max(0.0, min(1.0, raw)), 4)
