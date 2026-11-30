"""src/cartographe/retrieve/score.py — Fonction de score déterministe sans saturation (§5.4).

Propriétés garanties :
- Déterminisme absolu (tie-breaking sur node.id).
- Monotonie stricte par rapport à la qualité d'ancrage et à la proximité dans le graphe.
- Normalisation rationnelle continue dans [0.0, 1.0) : supprime le plafonnement à 1.0
  qui provoquait des égalités artificielles tranchées par ordre alphabétique.
- Alignement strict des obligations AI Act sur (rôle × qualification indicative).
"""

from __future__ import annotations

import re
from typing import Any

from cartographe.models import AssertedBy, ForceNorme, NodeBase, ReviewStatus
from cartographe.nlu.anchor import load_thresholds

# Sous-techniques / reconnaissance générique dépriorisées devant les menaces IA applicables
_GENERIC_RECON_RE = re.compile(
    r"\b(active scanning|enumerate hosted|gather |search victim|search open|acquire infrastructure|stage capabilities|phishing for information|develop capabilities)\b",
    re.I,
)
_CONCRETE_AI_THREAT_RE = re.compile(
    r"\b(prompt injection|indirect|tool misuse|excessive agency|agentic|mcp|rag|poison|exfiltrat|jailbreak|hallucinat|confabulat|harmful bias|discriminat|sensitive information|supply chain|model inversion|data leakage|data privacy|privilege|hijack|rogue agent)\b",
    re.I,
)


def compute_score(
    node: NodeBase,
    anchor_score: float,
    hops: int,
    edge_types_along_path: list[str] | None = None,
    lexical_overlap: float = 0.0,
    thresholds: dict[str, Any] | None = None,
    role_match: int = 0,  # +1 = rôle ciblé, -1 = autre rôle exclusivement, 0 = neutre
    role_label: str | None = None,
    qualification_hint: str | None = None,
    requested_refs: set[str] | None = None,
) -> float:
    """Calcule un score de pertinence déterministe et continu dans [0.0, 1.0)."""
    cfg = (thresholds or load_thresholds()).get("scoring", {})
    decay = float(cfg.get("distance_decay", 0.45))
    edge_weights: dict[str, float] = cfg.get("edge_weights", {})
    force_weights: dict[str, float] = cfg.get("force_weights", {})

    # 1. Composante distance (décroissance strictement monotone avec les sauts)
    dist_factor = 1.0 / (1.0 + decay * max(0, hops))

    # 2. Poids moyen des arêtes du chemin
    if edge_types_along_path:
        path_weight = sum(float(edge_weights.get(et, 0.70)) for et in edge_types_along_path) / len(edge_types_along_path)
    else:
        path_weight = 1.0

    # 3. Qualité d'ancrage + chevauchement lexical direct (fort levier discriminant)
    base = max(0.0, min(1.0, anchor_score)) * dist_factor * path_weight
    lex_boost = 0.42 * max(0.0, min(1.0, lexical_overlap))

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

    src_id = node.provenance.source_id
    sref = node.provenance.source_ref or ""
    label_blob = f"{node.label_fr} {node.label_en or ''} {sref}".strip()
    domain_adj = 0.0

    # 6. Bonus explicite si l'utilisateur a nommé ce référentiel dans sa requête
    if requested_refs and src_id in requested_refs:
        domain_adj += 0.32

    # 7. Alignement strict AI Act selon (Rôle × Qualification)
    if src_id == "ai-act":
        m_art = re.search(r"Art\.\s*(\d+)", sref)
        art_i = int(m_art.group(1)) if m_art else 0
        role_low = (role_label or "").lower()
        q = (qualification_hint or "unknown").lower()

        # Articles purement institutionnels / procéduraux / Bureau IA / mandataires (jamais prioritaires)
        is_institutional = (
            art_i in (1, 2, 3, 22, 23, 24, 25)
            or (28 <= art_i <= 49)
            or (56 <= art_i <= 71)
            or (74 <= art_i <= 112)
        )
        # Chapeau de liste à puces tronqué ("Les fournisseurs...:" ou "élaborent, tiennent...")
        lbl_clean = (node.label_fr or "").strip()
        is_fragment = lbl_clean.endswith(":") or bool(re.search(r"Art\.\s*\d+\(\d+\):\s*[a-zà-ÿ]", lbl_clean))
        is_ai_office_mention = "bureau de l’ia" in lbl_clean.lower() or "bureau de l'ia" in lbl_clean.lower()

        if is_institutional or is_ai_office_mention:
            domain_adj -= 0.55
        else:
            if q == "prohibited":
                domain_adj += 0.50 if art_i == 5 else -0.10
            elif q == "gpai":
                domain_adj += 0.48 if art_i in (53, 54, 55) else -0.25
            elif q == "high_risk_annex_iii":
                if "deploy" in role_low or "déploy" in role_low:
                    if art_i in (26, 27):
                        domain_adj += 0.52
                    elif art_i in (4, 14, 50, 72, 73):
                        domain_adj += 0.28
                    elif art_i in (9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 53, 55):
                        domain_adj -= 0.35
                else:
                    # Fournisseur ou rôle non précisé sur système haut risque
                    if art_i in (9, 10, 11, 12, 13, 14, 15, 16, 17):
                        domain_adj += 0.45
                    elif art_i in (6, 8, 72, 73):
                        domain_adj += 0.25
                    elif art_i in (26, 27, 53, 55):
                        domain_adj -= 0.30
            elif q in ("limited_transparency", "minimal", "unknown"):
                if "deploy" in role_low or "déploy" in role_low:
                    if art_i in (4, 50):
                        domain_adj += 0.55
                    elif art_i == 26:
                        domain_adj += 0.22
                    elif art_i in (8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 53, 54, 55):
                        domain_adj -= 0.48
                else:
                    if art_i in (4, 50):
                        domain_adj += 0.42
                    elif art_i in (9, 13, 14, 15, 26):
                        domain_adj += 0.10
                    elif art_i in (16, 17, 18, 19, 20, 21, 53, 54, 55):
                        domain_adj -= 0.35

        if node.kind == "Norm":
            domain_adj += 0.08
        elif node.kind == "Provision":
            domain_adj -= 0.04
        if is_fragment:
            domain_adj -= 0.24
        if role_match > 0:
            domain_adj += 0.18
        elif role_match < 0:
            domain_adj -= 0.22

    # 8. Priorité aux menaces concrètes & mitigations OWASP/ATLAS/NIST/D3FEND devant le bruit générique
    if node.kind == "Incident":
        domain_adj -= 0.30
    elif node.kind == "Tactic":
        domain_adj -= 0.26

    if src_id == "owasp-agentic-2026":
        domain_adj += 0.34
    elif src_id in ("owasp-llm-2026", "owasp-llm-2025"):
        domain_adj += 0.28
    elif src_id == "nist-ai-600-1" and node.kind in ("Harm", "Vulnerability", "RiskScenario", "Technique"):
        domain_adj += 0.36 if (qualification_hint or "").lower() == "high_risk_annex_iii" else 0.22
    elif src_id == "mitre-d3fend":
        domain_adj += 0.14
    elif src_id == "iso-42001":
        # Prioriser les contrôles IA concrets (Annexe A) devant les clauses génériques 4.x / 5.x
        if re.search(r"\bA\.\d+", sref):
            domain_adj += 0.18
        elif re.search(r"Clause\s+[45]\.", sref):
            domain_adj -= 0.12

    if _GENERIC_RECON_RE.search(label_blob) or sref in ("Technique AML.T0002.001", "Technique AML.T0006", "Technique AML.T0006.000"):
        domain_adj -= 0.32
    elif _CONCRETE_AI_THREAT_RE.search(label_blob):
        domain_adj += 0.24

    # 9. Normalisation rationnelle continue strictement monotone dans [0.0, 1.0) — zéro saturation !
    raw = max(0.0, base + lex_boost + prov_bonus + force_bonus + domain_adj)
    normalized = raw / (raw + 0.85)
    return round(normalized, 4)
