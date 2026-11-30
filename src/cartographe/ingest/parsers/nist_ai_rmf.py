"""src/cartographe/ingest/parsers/nist_ai_rmf.py — Parseur NIST AI RMF 1.0 + Playbook JSON."""

from __future__ import annotations

import json
import re
from pathlib import Path

from cartographe.models import (
    AssertedBy,
    EdgeBase,
    EdgeType,
    Evidence,
    Family,
    ForceNorme,
    NodeBase,
    Provenance,
    ReviewStatus,
)

SOURCE_ID = "nist-ai-rmf"
SOURCE_VERSION = "1.0"
SOURCE_URL = "https://airc.nist.gov/airmf-resources/playbook"


def parse_nist_ai_rmf(raw_dir: Path) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    playbook_file = raw_dir / "nist-ai-rmf" / "1.0" / "playbook.json"
    if not playbook_file.exists():
        return [], [], {"functions": 0, "categories": 0, "subcategories": 0, "actions": 0}

    with open(playbook_file, encoding="utf-8") as f:
        entries = json.load(f)

    nodes: list[NodeBase] = []
    edges: list[EdgeBase] = []
    seen_funcs: set[str] = set()
    seen_cats: set[str] = set()
    action_count = 0

    for item in entries:
        func_name = item.get("type", "").strip().upper()  # Govern, Map, Measure, Manage -> GOVERN...
        cat_id = item.get("category", "").strip()         # GOVERN-1
        subcat_id = item.get("title", "").strip()         # GOVERN 1.1
        desc = (item.get("description") or "").strip()

        if not (func_name and cat_id and subcat_id):
            continue

        func_node_id = f"{SOURCE_ID}:{SOURCE_VERSION}:function-{func_name}"
        if func_node_id not in seen_funcs:
            seen_funcs.add(func_node_id)
            nodes.append(NodeBase(
                id=func_node_id,
                label_fr=f"Fonction {func_name}",
                label_en=f"Function {func_name}",
                definition=f"NIST AI RMF 1.0 Function {func_name} (en révision)",
                family=Family.ELEMENT,
                kind="Method",
                title=func_name,
                text=f"NIST AI RMF 1.0 Function: {func_name}"[:1200],
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=SOURCE_VERSION,
                    source_ref=f"Function {func_name}",
                    source_url=SOURCE_URL,
                    asserted_by=AssertedBy.SOURCE,
                    review_status=ReviewStatus.UNREVIEWED,
                ),
            ))

        cat_node_id = f"{SOURCE_ID}:{SOURCE_VERSION}:category-{cat_id}"
        if cat_node_id not in seen_cats:
            seen_cats.add(cat_node_id)
            nodes.append(NodeBase(
                id=cat_node_id,
                label_fr=f"Catégorie {cat_id}",
                label_en=f"Category {cat_id}",
                definition=f"NIST AI RMF 1.0 Category {cat_id}",
                family=Family.ELEMENT,
                kind="Method",
                title=cat_id,
                text=f"NIST AI RMF 1.0 Category: {cat_id}"[:1200],
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=SOURCE_VERSION,
                    source_ref=f"Category {cat_id}",
                    source_url=SOURCE_URL,
                    asserted_by=AssertedBy.SOURCE,
                    review_status=ReviewStatus.UNREVIEWED,
                ),
            ))
            edges.append(EdgeBase(
                source_id=cat_node_id,
                target_id=func_node_id,
                type=EdgeType.PART_OF,
                part_type="composition",
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=SOURCE_VERSION,
                    source_ref=f"Category {cat_id}",
                    source_url=SOURCE_URL,
                    asserted_by=AssertedBy.SOURCE,
                ),
            ))

        subcat_slug = subcat_id.replace(" ", "-")
        subcat_node_id = f"{SOURCE_ID}:{SOURCE_VERSION}:subcategory-{subcat_slug}"
        nodes.append(NodeBase(
            id=subcat_node_id,
            label_fr=subcat_id,
            label_en=subcat_id,
            definition=desc,
            family=Family.VOLET_DEFENSE,
            kind="ControlObjective",
            control_objective_name=subcat_id,
            framework="NIST_AI_RMF",
            text=f"{subcat_id}: {desc}"[:1200],
            provenance=Provenance(
                source_id=SOURCE_ID,
                source_version=SOURCE_VERSION,
                source_ref=subcat_id,
                source_url=SOURCE_URL,
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        ))
        edges.append(EdgeBase(
            source_id=subcat_node_id,
            target_id=cat_node_id,
            type=EdgeType.PART_OF,
            part_type="composition",
            provenance=Provenance(
                source_id=SOURCE_ID,
                source_version=SOURCE_VERSION,
                source_ref=subcat_id,
                source_url=SOURCE_URL,
                asserted_by=AssertedBy.SOURCE,
            ),
        ))

        # Actions suggérées du Playbook -> ControlImplementation
        actions_md = item.get("section_actions") or ""
        bullets = [
            re.sub(r"^\s*[\*\-•]\s*", "", ln).strip()
            for ln in actions_md.splitlines()
            if re.match(r"^\s*[\*\-•]\s+\S", ln)
        ]
        for idx, bullet in enumerate(bullets, 1):
            action_count += 1
            act_id = f"{SOURCE_ID}:{SOURCE_VERSION}:action-{subcat_slug}-{idx}"
            nodes.append(NodeBase(
                id=act_id,
                label_fr=f"{subcat_id} — Action {idx}",
                label_en=f"{subcat_id} — Action {idx}",
                definition=bullet,
                description=bullet,
                family=Family.VOLET_DEFENSE,
                kind="ControlImplementation",
                control_impl_name=f"{subcat_id} Action {idx}",
                framework="NIST_AI_RMF",
                impl_type="organisationnelle",
                text=bullet[:1200],
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=SOURCE_VERSION,
                    source_ref=f"{subcat_id} Action {idx}",
                    source_url=SOURCE_URL,
                    asserted_by=AssertedBy.SOURCE,
                    review_status=ReviewStatus.UNREVIEWED,
                ),
            ))
            edges.append(EdgeBase(
                source_id=act_id,
                target_id=subcat_node_id,
                type=EdgeType.ACHIEVES,
                coverage="partial",
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=SOURCE_VERSION,
                    source_ref=f"{subcat_id} Action {idx}",
                    source_url=SOURCE_URL,
                    asserted_by=AssertedBy.SOURCE,
                ),
            ))

    counts = {
        "functions": len(seen_funcs),
        "categories": len(seen_cats),
        "subcategories": len(entries),
        "actions": action_count,
    }
    return nodes, edges, counts
