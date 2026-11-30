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
    role_match: int = 0,  # +1 = rôle ciblé, -1 = autre rôle exclusivement, 0 = neutre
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

    # 5. Bonus de force normative + priorité obligations opérationnelles sur définitions Art. 1-3
    force_bonus = 0.0
    if node.force is not None:
        f_val = node.force.value if isinstance(node.force, ForceNorme) else str(node.force)
        force_bonus = float(force_weights.get(f_val, 0.0))

    norm_priority = 0.0
    if node.provenance.source_id == "ai-act":
        # Extraire le numéro d'article (ex: "Art. 16(1)" -> 16)
        import re as _re
        m_art = _re.search(r"Art\.\s*(\d+)", node.provenance.source_ref or "")
        art_i = int(m_art.group(1)) if m_art else 0
        # Articles institutionnels / procéduraux (organismes notifiés Art. 28-49, gouvernance/surveillance/amendes procédurales Art. 56-71, 74-112) dépriorisés
        is_institutional = (28 <= art_i <= 49) or (56 <= art_i <= 71) or (74 <= art_i <= 112)
        is_operator_core = art_i in (5, 6, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 50, 53, 55, 72, 73)
        if node.kind == "Norm":
            norm_priority += 0.14 if is_operator_core else (0.04 if not is_institutional else -0.26)
        elif node.kind == "Provision":
            if art_i in (1, 2, 3) or is_institutional:
                norm_priority -= 0.24
            elif is_operator_core:
                norm_priority += 0.04
        if role_match > 0:
            norm_priority += 0.15
        elif role_match < 0:
            norm_priority -= 0.15

    # Prioriser Techniques / Vulnérabilités / Dommages devant les études de cas historiques (Incident)
    if node.kind == "Incident":
        norm_priority -= 0.14
    elif node.kind in ("Technique", "Vulnerability", "Harm") and node.provenance.source_id.startswith("owasp-"):
        norm_priority += 0.08

    raw = base + lex_boost + prov_bonus + force_bonus + norm_priority
    return round(max(0.0, min(1.0, raw)), 4)
