"""src/cartographe/ingest/parsers/iso_crosswalk.py — Parseur crosswalk officiel NIST AI RMF -> ISO/IEC 42001.

R9 Licences (STRICT) :
- Norme payante ISO : AUCUN texte de la norme ISO n'est stocké (`text=None`, pas de paraphrase du texte payant).
- Uniquement les identifiants structurels de clauses / Annexe (ex: '4.1', '6.1.2', 'B.6.1.3') extraits
  du crosswalk public officiel NIST AIRC (`https://airc.nist.gov/docs/NIST_AI_RMF_to_ISO_IEC_42001_Crosswalk.pdf`)
  et reliés par `MAPS_TO` aux sous-catégories `nist-ai-rmf:1.0:subcategory-*`.
"""

from __future__ import annotations

import re
from pathlib import Path

import pdfplumber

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

SOURCE_ID = "iso-42001"
SOURCE_VERSION = "2023"
SOURCE_URL = "https://airc.nist.gov/docs/NIST_AI_RMF_to_ISO_IEC_42001_Crosswalk.pdf"

RMF_SUBCAT_RE = re.compile(r"\b(Govern|Map|Measure|Manage)\s+(\d+\.\d+)\b", re.I)
ISO_CLAUSE_RE = re.compile(r"\b([AB]\.\d+(?:\.\d+){1,2}|(?:4|5|6|7|8|9|10)\.\d+(?:\.\d+)?)\b")


def parse_iso_42001_crosswalk(
    raw_dir: Path,
    known_rmf_subcats: set[str] | None = None,
) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    pdf_file = raw_dir / "iso-42001" / "2023" / "NIST_AI_RMF_to_ISO_IEC_42001_Crosswalk.pdf"
    if not pdf_file.exists():
        return [], [], {"clauses": 0, "mappings": 0}

    nodes_by_clause: dict[str, NodeBase] = {}
    edges: list[EdgeBase] = []
    seen_pairs: set[tuple[str, str]] = set()

    with pdfplumber.open(pdf_file) as pdf:
        current_rmf: str | None = None
        for page in pdf.pages:
            tables = page.extract_tables() or []
            if tables:
                for tbl in tables:
                    for row in tbl:
                        if not row or len(row) < 2:
                            continue
                        left = (row[0] or "").strip()
                        right = " ".join((c or "") for c in row[1:]).strip()
                        m_rmf = RMF_SUBCAT_RE.search(left)
                        if m_rmf:
                            current_rmf = f"nist-ai-rmf:1.0:subcategory-{m_rmf.group(1).upper()}-{m_rmf.group(2)}"
                        if not current_rmf:
                            continue
                        for m_iso in ISO_CLAUSE_RE.finditer(right):
                            clause = m_iso.group(1).replace("..", ".")
                            _register_clause_and_edge(
                                clause, current_rmf, nodes_by_clause, edges, seen_pairs, known_rmf_subcats
                            )
            else:
                # Repli ligne par ligne si pdfplumber ne détecte pas de bordures de tableau
                for line in (page.extract_text() or "").splitlines():
                    m_rmf = RMF_SUBCAT_RE.search(line)
                    if m_rmf:
                        current_rmf = f"nist-ai-rmf:1.0:subcategory-{m_rmf.group(1).upper()}-{m_rmf.group(2)}"
                        remainder = line[m_rmf.end():]
                    else:
                        remainder = line
                    if not current_rmf:
                        continue
                    for m_iso in ISO_CLAUSE_RE.finditer(remainder):
                        clause = m_iso.group(1).replace("..", ".")
                        _register_clause_and_edge(
                            clause, current_rmf, nodes_by_clause, edges, seen_pairs, known_rmf_subcats
                        )

    return list(nodes_by_clause.values()), edges, {
        "clauses": len(nodes_by_clause),
        "mappings": len(edges),
    }


def _register_clause_and_edge(
    clause: str,
    rmf_id: str,
    nodes_by_clause: dict[str, NodeBase],
    edges: list[EdgeBase],
    seen_pairs: set[tuple[str, str]],
    known_rmf_subcats: set[str] | None,
) -> None:
    nid = f"{SOURCE_ID}:{SOURCE_VERSION}:clause-{clause}"
    is_annex = clause.startswith(("A.", "B."))
    label_kind = "Annexe" if is_annex else "Clause"
    if nid not in nodes_by_clause:
        nodes_by_clause[nid] = NodeBase(
            id=nid,
            label_fr=f"ISO/IEC 42001 — {label_kind} {clause}",
            label_en=f"ISO/IEC 42001 — {'Annex' if is_annex else 'Clause'} {clause}",
            definition=f"Référence structurelle ISO/IEC 42001 ({label_kind} {clause}) issue du crosswalk officiel NIST AIRC. Norme payante : aucun texte ISO reproduit (R9).",
            family=Family.VOLET_DEFENSE,
            kind="ControlObjective",
            control_objective_name=f"ISO/IEC 42001 {clause}",
            framework="ISO_42001",
            text=None,  # R9 STRICT : jamais de texte de norme ISO payante
            provenance=Provenance(
                source_id=SOURCE_ID,
                source_version=SOURCE_VERSION,
                source_ref=f"{label_kind} {clause}",
                source_url=SOURCE_URL,
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        )

    if known_rmf_subcats and rmf_id not in known_rmf_subcats:
        return
    pair = (nid, rmf_id)
    if pair not in seen_pairs:
        seen_pairs.add(pair)
        edges.append(EdgeBase(
            source_id=nid,
            target_id=rmf_id,
            type=EdgeType.MAPS_TO,
            map_relation=MapRelation.INTERSECTS,
            rationale=f"Crosswalk officiel NIST AIRC : ISO/IEC 42001 {clause} <-> {rmf_id.split(':')[-1]}",
            provenance=Provenance(
                source_id=SOURCE_ID,
                source_version=SOURCE_VERSION,
                source_ref=f"Crosswalk {clause} -> {rmf_id.split(':')[-1]}",
                source_url=SOURCE_URL,
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
                evidence=[Evidence(
                    source_id=SOURCE_ID,
                    version=SOURCE_VERSION,
                    locator=f"Crosswalk {clause}",
                    quote=clause,
                )],
            ),
        ))
