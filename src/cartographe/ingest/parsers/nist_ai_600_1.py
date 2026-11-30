"""src/cartographe/ingest/parsers/nist_ai_600_1.py — Parseur NIST AI 600-1 (Generative AI Profile PDF)."""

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
    NodeBase,
    Provenance,
    ReviewStatus,
)

SOURCE_ID = "nist-ai-600-1"
SOURCE_VERSION = "2024"
SOURCE_URL = "https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf"

PREFIX_TO_FUNC = {
    "GV": "GOVERN",
    "MP": "MAP",
    "MS": "MEASURE",
    "MG": "MANAGE",
}

RISK_HEADING_RE = re.compile(
    r"^2\.(?:[1-9]|1[0-2])\.?\s+([A-Z][A-Za-z0-9 ,\-/()]{3,80})$",
    re.M,
)
ACTION_ID_RE = re.compile(r"\b((?:GV|MP|MS|MG)-(\d+\.\d+)-(\d{3}))\b")


def parse_nist_ai_600_1(
    raw_dir: Path,
    known_rmf_subcats: set[str] | None = None,
) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    pdf_file = raw_dir / "nist-ai-600-1" / "2024" / "NIST.AI.600-1.pdf"
    if not pdf_file.exists():
        return [], [], {"risks": 0, "actions": 0, "unparsed_actions": 0}

    with pdfplumber.open(pdf_file) as pdf:
        pages_text = [(p.extract_text() or "") for p in pdf.pages]
    full_text = "\n".join(pages_text)

    nodes: list[NodeBase] = []
    edges: list[EdgeBase] = []
    risk_nodes: dict[str, str] = {}  # short_name -> node_id

    # 1. Extraire les risques propres à l'IA générative (Section 2.1 - 2.12)
    for m in RISK_HEADING_RE.finditer(full_text):
        title = m.group(1).strip()
        if title.lower().startswith(("table ", "figure ", "section ")):
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48]
        nid = f"{SOURCE_ID}:{SOURCE_VERSION}:risk-{slug}"
        if nid in risk_nodes.values():
            continue
        risk_nodes[title.lower()] = nid
        snippet = full_text[m.start():m.start() + 600].strip()
        nodes.append(NodeBase(
            id=nid,
            label_fr=title,
            label_en=title,
            definition=snippet[:500],
            family=Family.VOLET_ATTAQUE,
            kind="Harm",
            harm_name=title,
            text=snippet[:1200],
            provenance=Provenance(
                source_id=SOURCE_ID,
                source_version=SOURCE_VERSION,
                source_ref=title,
                source_url=SOURCE_URL,
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        ))

    # 2. Extraire les actions suggérées (GV-1.6-001, etc.)
    seen_actions: set[str] = set()
    unparsed_actions = 0
    matches = list(ACTION_ID_RE.finditer(full_text))
    for i, m in enumerate(matches):
        action_id = m.group(1)
        if action_id in seen_actions:
            continue
        seen_actions.add(action_id)
        prefix = action_id.split("-")[0]
        subcat_num = m.group(2)
        end_pos = matches[i + 1].start() if i + 1 < len(matches) else m.end() + 450
        chunk = re.sub(r"\s+", " ", full_text[m.end():min(end_pos, m.end() + 500)]).strip()
        if len(chunk) < 15:
            unparsed_actions += 1
            continue

        nid = f"{SOURCE_ID}:{SOURCE_VERSION}:action-{action_id}"
        nodes.append(NodeBase(
            id=nid,
            label_fr=f"{action_id}: {chunk[:70]}",
            label_en=f"{action_id}: {chunk[:70]}",
            definition=chunk[:500],
            description=chunk[:500],
            family=Family.VOLET_DEFENSE,
            kind="ControlImplementation",
            control_impl_name=action_id,
            framework="NIST_AI_RMF",
            impl_type="organisationnelle",
            text=f"{action_id} {chunk}"[:1200],
            provenance=Provenance(
                source_id=SOURCE_ID,
                source_version=SOURCE_VERSION,
                source_ref=action_id,
                source_url=SOURCE_URL,
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        ))

        # ACHIEVES -> sous-catégorie AI RMF déduite du préfixe
        func_name = PREFIX_TO_FUNC.get(prefix)
        if func_name and known_rmf_subcats:
            rmf_id = f"nist-ai-rmf:1.0:subcategory-{func_name}-{subcat_num}"
            if rmf_id in known_rmf_subcats:
                edges.append(EdgeBase(
                    source_id=nid,
                    target_id=rmf_id,
                    type=EdgeType.ACHIEVES,
                    coverage="partial",
                    provenance=Provenance(
                        source_id=SOURCE_ID,
                        source_version=SOURCE_VERSION,
                        source_ref=action_id,
                        source_url=SOURCE_URL,
                        asserted_by=AssertedBy.RULE,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                        evidence=[Evidence(
                            source_id=SOURCE_ID,
                            version=SOURCE_VERSION,
                            locator=action_id,
                            quote=action_id,
                        )],
                    ),
                ))

        # MITIGATES -> risques GAI cités dans le bloc
        chunk_lower = chunk.lower()
        for rname, r_nid in risk_nodes.items():
            # Cherche un mot-clé significatif du nom de risque dans le chunk
            key_words = [w for w in re.findall(r"[a-z]{5,}", rname) if w not in ("information", "security", "safety")]
            if key_words and any(kw in chunk_lower for kw in key_words[:2]):
                edges.append(EdgeBase(
                    source_id=nid,
                    target_id=r_nid,
                    type=EdgeType.MITIGATES,
                    mitigation_type="preventive",
                    effectiveness="unknown",
                    provenance=Provenance(
                        source_id=SOURCE_ID,
                        source_version=SOURCE_VERSION,
                        source_ref=action_id,
                        source_url=SOURCE_URL,
                        asserted_by=AssertedBy.RULE,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                        evidence=[Evidence(
                            source_id=SOURCE_ID,
                            version=SOURCE_VERSION,
                            locator=action_id,
                            quote=" ".join(chunk.split()[:12]),
                        )],
                    ),
                ))

    counts = {
        "risks": len(risk_nodes),
        "actions": len(seen_actions) - unparsed_actions,
        "unparsed_actions": unparsed_actions,
    }
    return nodes, edges, counts
