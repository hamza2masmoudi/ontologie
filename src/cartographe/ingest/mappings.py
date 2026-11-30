"""src/cartographe/ingest/mappings.py — Correspondances inter-référentiels (natives + candidates).

- Natives : références explicites MITRE ATLAS (AML.Txxxx) trouvées dans les fichiers bruts OWASP 2025.
- Candidates : rapprochements lexicaux inter-référentiels (top-k, asserted_by=rule,
  review_status=needs_human_review, map_relation=to_qualify, avec preuve littérale R4).
- Contrainte dure : jamais de MAPS_TO intra-référentiel.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path

from cartographe.models import (
    AssertedBy,
    EdgeBase,
    EdgeType,
    Evidence,
    Family,
    MapRelation,
    NodeBase,
    Provenance,
    ReviewStatus,
)

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "into", "can", "may",
    "use", "using", "used", "such", "when", "where", "which", "their", "them", "they",
    "have", "has", "not", "but", "all", "any", "more", "most", "also", "other", "than",
    "les", "des", "une", "pour", "dans", "par", "avec", "sur", "est", "sont", "qui",
    "que", "aux", "une", "action", "mitigation", "section", "nist", "owasp", "atlas",
}

ATLAS_REF_RE = re.compile(r"\b(AML\.T\d{4}(?:\.\d{3})?)\b")


def _tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-zA-ZÀ-ÿ0-9]{3,}", text.lower())
    return [t for t in tokens if t not in STOPWORDS and not t.isdigit()]


def extract_native_owasp_atlas_mappings(
    raw_dir: Path,
    nodes_by_id: dict[str, NodeBase],
) -> list[EdgeBase]:
    """Extrait les références explicites AML.Txxxx présentes dans les fichiers markdown OWASP LLM 2025."""
    edges: list[EdgeBase] = []
    owasp_dir = raw_dir / "owasp-llm-2025" / "2025"
    if not owasp_dir.exists():
        return edges

    # Indexer les nœuds ATLAS par ID local (AML.Txxxx)
    atlas_by_code: dict[str, NodeBase] = {}
    for nid, node in nodes_by_id.items():
        if node.provenance.source_id == "mitre-atlas" and node.kind == "Technique":
            m = ATLAS_REF_RE.search(nid)
            if m:
                atlas_by_code[m.group(1)] = node

    seen_pairs: set[tuple[str, str]] = set()
    for md_file in sorted(owasp_dir.glob("LLM*.md")):
        content = md_file.read_text(encoding="utf-8")
        m_hdr = re.search(r"^##\s+(LLM\d{2}:2025)\s+", content, re.M)
        if not m_hdr:
            continue
        eid = m_hdr.group(1)
        owasp_nid = f"owasp-llm-2025:2025:{eid}"
        if owasp_nid not in nodes_by_id:
            continue

        for m in ATLAS_REF_RE.finditer(content):
            code = m.group(1)
            target = atlas_by_code.get(code)
            if not target:
                continue
            pair = (owasp_nid, target.id)
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            edges.append(EdgeBase(
                source_id=owasp_nid,
                target_id=target.id,
                type=EdgeType.MAPS_TO,
                map_relation=MapRelation.INTERSECTS,
                rationale=f"Référence explicite {code} citée dans {eid}",
                provenance=Provenance(
                    source_id="owasp-llm-2025",
                    source_version="2025",
                    source_ref=f"{eid} -> {code}",
                    source_url="https://genai.owasp.org/resource/owasp-genai-llm-top-10-2025/",
                    asserted_by=AssertedBy.SOURCE,
                    confidence=0.95,
                    review_status=ReviewStatus.UNREVIEWED,
                    evidence=[Evidence(
                        source_id="owasp-llm-2025",
                        version="2025",
                        locator=eid,
                        quote=code,
                    )],
                ),
            ))
    return edges


def generate_candidate_mappings(
    nodes: list[NodeBase],
    top_k: int = 3,
    min_score: float = 0.22,
) -> list[EdgeBase]:
    """Génère des correspondances candidates inter-référentiels par similarité cosinus TF-IDF.

    Cible les nœuds OWASP (LLM 2025/2026, Agentic 2026) et NIST AI 600-1 / 100-2 vers
    MITRE ATLAS et NIST AI RMF, uniquement entre familles compatibles et référentiels distincts.
    """
    eligible = [
        n for n in nodes
        if not n.id.startswith("concept:")
        and n.family in (Family.ELEMENT, Family.VOLET_ATTAQUE, Family.VOLET_DEFENSE)
        and n.kind in ("Norm", "Technique", "Vulnerability", "Harm", "ControlObjective", "ControlImplementation")
    ]
    if len(eligible) < 2:
        return []

    # Construire TF-IDF léger
    docs_tokens: dict[str, Counter[str]] = {}
    df: Counter[str] = Counter()
    for n in eligible:
        txt = f"{n.label_en or n.label_fr} {n.definition or ''} {(n.text or '')[:300]}"
        toks = _tokenize(txt)
        c = Counter(toks)
        docs_tokens[n.id] = c
        for t in c:
            df[t] += 1

    n_docs = len(eligible)
    vecs: dict[str, dict[str, float]] = {}
    norms: dict[str, float] = {}
    for nid, c in docs_tokens.items():
        v = {t: cnt * math.log((n_docs + 1) / (df[t] + 1)) for t, cnt in c.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs[nid] = v
        norms[nid] = norm

    # Sources prioritaires à relier (OWASP + NIST 100-2 + NIST 600-1 risques + NIST AI RMF subcats + AI Act Norms clés)
    anchor_sources = {"owasp-llm-2025", "owasp-llm-2026", "owasp-agentic-2026", "nist-ai-100-2"}
    anchors = [
        n for n in eligible
        if n.provenance.source_id in anchor_sources
        or (n.provenance.source_id == "nist-ai-600-1" and n.kind == "Harm")
        or (n.provenance.source_id == "nist-ai-rmf" and n.kind == "ControlObjective")
        or (n.provenance.source_id == "ai-act" and n.kind == "Norm")
    ]

    edges: list[EdgeBase] = []
    seen_pairs: set[tuple[str, str]] = set()

    for src in anchors:
        v_src = vecs[src.id]
        if not v_src:
            continue
        scored: list[tuple[float, NodeBase]] = []
        for tgt in eligible:
            # Contrainte dure : jamais intra-référentiel
            if tgt.provenance.source_id == src.provenance.source_id:
                continue
            # Compatibilité : Attaque<->Attaque, Défense<->Défense, ou Element:Norm -> VoletDefense
            compatible = (
                (src.family == tgt.family and src.family in (Family.VOLET_ATTAQUE, Family.VOLET_DEFENSE))
                or (src.family == Family.ELEMENT and src.kind == "Norm" and tgt.family == Family.VOLET_DEFENSE)
            )
            if not compatible:
                continue
            v_tgt = vecs[tgt.id]
            dot = sum(val * v_tgt.get(tok, 0.0) for tok, val in v_src.items())
            if dot <= 0:
                continue
            sim = dot / (norms[src.id] * norms[tgt.id])
            th = 0.28 if src.family == Family.ELEMENT else min_score
            if sim >= th:
                scored.append((sim, tgt))

        scored.sort(key=lambda x: (-x[0], x[1].id))
        limit_k = 2 if src.family == Family.ELEMENT else top_k
        for sim, tgt in scored[:limit_k]:
            pair = (src.id, tgt.id)
            if pair in seen_pairs or (tgt.id, src.id) in seen_pairs:
                continue
            seen_pairs.add(pair)
            quote = " ".join((src.label_en or src.label_fr).split()[:10])
            edges.append(EdgeBase(
                source_id=src.id,
                target_id=tgt.id,
                type=EdgeType.MAPS_TO,
                map_relation=MapRelation.TO_QUALIFY,
                rationale=f"Similarité lexicale TF-IDF ({sim:.2f}) entre {src.provenance.source_id} et {tgt.provenance.source_id}",
                provenance=Provenance(
                    source_id=src.provenance.source_id,
                    source_version=src.provenance.source_version,
                    source_ref=f"{src.provenance.source_ref} ~ {tgt.provenance.source_ref}",
                    source_url=src.provenance.source_url,
                    asserted_by=AssertedBy.RULE,
                    confidence=round(min(sim, 0.85), 3),
                    review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                    evidence=[Evidence(
                        source_id=src.provenance.source_id,
                        version=src.provenance.source_version,
                        locator=src.provenance.source_ref,
                        quote=quote,
                    )],
                ),
            ))

    return edges
