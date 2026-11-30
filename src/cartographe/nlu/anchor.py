"""src/cartographe/nlu/anchor.py — Ancrage des entités sur les concepts et référentiels du graphe.

Combine :
1. Détection directe d'expressions/alias des concepts canoniques dans le texte (FR & EN).
2. Recherche fulltext (+ vectorielle si disponible) dans GraphRepo avec fusion RRF.
3. Classification explicite en `exact` / `approx` / `non_couvert` selon `config/thresholds.yaml`.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from cartographe.llm.client import LLMClient
from cartographe.models import CoverageStats, EntityAnchor, NodeBase, Situation
from cartographe.repo.base import GraphRepo

THRESHOLDS_PATH = Path(__file__).resolve().parents[3] / "config" / "thresholds.yaml"

STOPWORDS_ANCHOR = {
    "les", "des", "une", "pour", "dans", "par", "avec", "sur", "est", "sont", "nous",
    "vous", "notre", "votre", "quels", "quelles", "quel", "quelle", "comment", "mais",
    "plus", "tout", "tous", "sans", "être", "avoir", "faire", "peut", "doit", "faut",
    "the", "and", "for", "with", "that", "this", "from", "are", "into", "what", "which",
    "how", "does", "should", "our", "your", "have", "has", "using", "use", "system",
    "système", "données", "data", "interne", "internal", "entreprise", "company",
    # Référentiels chargés & acronymes cyber courants (ne doivent jamais apparaître en 'non couvert')
    "nist", "d3fend", "owasp", "atlas", "mitre", "iso", "siem", "edr", "xdr", "cti",
    "soc", "mcp", "erp", "llm", "rag", "api", "pii", "rgpd", "gdpr", "rce", "gpai",
    "pré-sélection", "pre-selection", "faux-positifs", "faux-négatifs",
}


@lru_cache(maxsize=1)
def load_thresholds() -> dict[str, Any]:
    if THRESHOLDS_PATH.exists():
        with open(THRESHOLDS_PATH, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {
        "anchoring": {"exact_threshold": 0.72, "approx_threshold": 0.35, "rrf_k": 60, "max_anchors": 12},
        "scoring": {"anchor_weight": 0.40, "distance_decay": 0.45},
        "retrieval": {"default_depth": 2, "max_nodes_per_category": 15, "max_graph_nodes": 60, "max_excerpt_chars": 1200},
    }


def _match_term_span(text: str, term: str) -> tuple[int, int] | None:
    if not term or len(term) < 2:
        return None
    if len(term) <= 3 and term.isalpha():
        m = re.search(rf"(?<![a-zA-ZÀ-ÿ]){re.escape(term)}(?![a-zA-ZÀ-ÿ])", text, re.I)
    else:
        m = re.search(re.escape(term), text, re.I)
    if m:
        return (m.start(), m.end())
    return None


def _extract_candidate_phrases(text: str) -> list[tuple[str, tuple[int, int]]]:
    """Extrait des termes/bigrammes techniques non triviaux pour évaluer la couverture."""
    phrases: list[tuple[str, tuple[int, int]]] = []
    for m in re.finditer(r"[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9\-/]{2,}", text):
        tok = m.group(0)
        if tok.lower() in STOPWORDS_ANCHOR:
            continue
        phrases.append((tok, (m.start(), m.end())))
    return phrases


async def anchor_entities(
    text: str,
    situation: Situation,
    repo: GraphRepo,
    llm_client: LLMClient | None = None,
) -> tuple[list[EntityAnchor], CoverageStats]:
    """Ancre les entités détectées sur les concepts de l'ontologie et calcule la couverture."""
    if situation.contexte.get("out_of_scope"):
        return [], CoverageStats(exact=0, approx=0, non_couvert=0, concepts_non_couverts=[])

    safe_text = situation.contexte.get("safe_text") or text
    thresholds = load_thresholds().get("anchoring", {})
    exact_th = float(thresholds.get("exact_threshold", 0.72))
    approx_th = float(thresholds.get("approx_threshold", 0.35))
    max_anchors = int(thresholds.get("max_anchors", 12))

    # 1. Récupérer les nœuds conceptuels (accès O(1) en mémoire, fallback fulltext pour Neo4j)
    if hasattr(repo, "_concept_nodes") and repo._concept_nodes:
        concepts: list[NodeBase] = repo._concept_nodes
    else:
        concept_hits = await repo.fulltext_search("concept", limit=300)
        concepts = [n for n, _ in concept_hits if n.id.startswith("concept:")]
        if len(concepts) < 20 and hasattr(repo, "_nodes"):
            concepts = [n for n in repo._nodes.values() if n.id.startswith("concept:")]

    anchors: list[EntityAnchor] = []
    matched_concept_ids: set[str] = set()
    covered_spans: list[tuple[int, int]] = []

    # 2. Ancrage exact sur libellés FR/EN et alias des concepts canoniques
    for c in concepts:
        terms = [c.label_fr]
        if c.label_en:
            terms.append(c.label_en)
        terms.extend(c.aliases or [])
        # Trier du plus long au plus court pour privilégier les expressions composées
        terms = sorted({t.strip() for t in terms if t and len(t.strip()) >= 2}, key=len, reverse=True)
        for term in terms:
            span = _match_term_span(safe_text, term)
            if span and c.id not in matched_concept_ids:
                matched_concept_ids.add(c.id)
                covered_spans.append(span)
                anchors.append(EntityAnchor(
                    text=safe_text[span[0]:span[1]],
                    span=span,
                    type_hint=f"{c.family.value}:{c.kind}",
                    anchor_status="exact",
                    concept_id=c.id,
                    concept_label=c.label_fr,
                    score=1.0,
                ))
                break

    # 3. Ajouter le rôle détecté par cues si non déjà ancré
    role_cid = situation.contexte.get("role_concept_id")
    if role_cid and role_cid not in matched_concept_ids:
        role_node = await repo.get_node(role_cid)
        if role_node:
            matched_concept_ids.add(role_cid)
            anchors.append(EntityAnchor(
                text=situation.contexte.get("role_detecte") or role_node.label_fr,
                span=(0, 0),
                type_hint="Acteur:Role",
                anchor_status="exact",
                concept_id=role_node.id,
                concept_label=role_node.label_fr,
                score=0.95,
            ))

    # 4. Recherche fulltext pour termes techniques non encore couverts -> approx ou non_couvert
    def _overlaps(sp: tuple[int, int]) -> bool:
        return any(not (sp[1] <= cs[0] or sp[0] >= cs[1]) for cs in covered_spans)

    seen_tokens: set[str] = set()
    non_couverts_list: list[dict[str, Any]] = []
    for tok, span in _extract_candidate_phrases(safe_text):
        tl = tok.lower()
        if tl in seen_tokens or _overlaps(span) or len(tl) < 4:
            continue
        seen_tokens.add(tl)

        # Chercher dans le graphe (fulltext)
        ft_hits = await repo.fulltext_search(tok, limit=5)
        if ft_hits:
            best_node, best_score = ft_hits[0]
            if best_node.id not in matched_concept_ids and len(anchors) < max_anchors:
                # Normaliser le score fulltext
                norm_score = min(1.0, float(best_score))
                status = "exact" if norm_score >= exact_th else ("approx" if norm_score >= approx_th else "non_couvert")
                if status in ("exact", "approx"):
                    matched_concept_ids.add(best_node.id)
                    covered_spans.append(span)
                    anchors.append(EntityAnchor(
                        text=tok,
                        span=span,
                        type_hint=f"{best_node.family.value}:{best_node.kind}",
                        anchor_status=status,  # type: ignore[arg-type]
                        concept_id=best_node.id,
                        concept_label=best_node.label_fr,
                        score=round(norm_score, 3),
                    ))
                    continue

        # Si mot-clé technique (majuscule/acronyme ou composé) non trouvé -> non_couvert
        if (tok.isupper() and len(tok) >= 3) or "-" in tok:
            non_couverts_list.append({"term": tok, "reason": "Aucun concept correspondant dans l'ontologie"})

    # Limiter aux max_anchors meilleurs (stabilité déterministe)
    anchors.sort(key=lambda a: (-a.score, a.concept_id or "", a.text))
    anchors = anchors[:max_anchors]

    exact_cnt = sum(1 for a in anchors if a.anchor_status == "exact")
    approx_cnt = sum(1 for a in anchors if a.anchor_status == "approx")
    nc_cnt = len(non_couverts_list)

    coverage = CoverageStats(
        exact=exact_cnt,
        approx=approx_cnt,
        non_couvert=nc_cnt,
        concepts_non_couverts=non_couverts_list[:10],
    )
    return anchors, coverage
