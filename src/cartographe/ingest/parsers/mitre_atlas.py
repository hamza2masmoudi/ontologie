"""src/cartographe/ingest/parsers/mitre_atlas.py — Parseur MITRE ATLAS format v6 YAML."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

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

SOURCE_ID = "mitre-atlas"
SOURCE_URL = "https://atlas.mitre.org"

# Table explicite plateforme ATLAS -> concept SystemeIA (conforme ontology/mapping/mitre-atlas.yaml)
PLATFORM_CONCEPT_MAP: dict[str, str] = {
    "AI Predictive": "concept:SystemeIA:Model:Predictif",
    "Predictive AI": "concept:SystemeIA:Model:Predictif",
    "Generative AI": "concept:SystemeIA:Model:Generatif",
    "Agentic AI": "concept:SystemeIA:Agent",
    "Enterprise": "concept:SystemeIA:AISystem",
}


def parse_mitre_atlas(
    raw_dir: Path,
    known_concept_ids: set[str] | None = None,
) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    atlas_file = raw_dir / "mitre-atlas" / "latest" / "ATLAS-latest.yaml"
    if not atlas_file.exists():
        return [], [], {"tactics": 0, "techniques": 0, "mitigations": 0, "case_studies": 0}

    with open(atlas_file, encoding="utf-8") as f:
        data: dict[str, Any] = yaml.safe_load(f)

    version = str(data.get("collection", {}).get("version", "latest"))
    nodes: list[NodeBase] = []
    edges: list[EdgeBase] = []
    id_lookup: dict[str, str] = {}

    # 1. Tactics
    raw_tactics = data.get("tactics", {})
    tactics = list(raw_tactics.values()) if isinstance(raw_tactics, dict) else raw_tactics
    for tac in tactics:
        tid = tac["id"]
        nid = f"{SOURCE_ID}:{version}:tactic-{tid}"
        id_lookup[tid] = nid
        desc = (tac.get("description") or tac.get("name") or "").strip()
        nodes.append(NodeBase(
            id=nid,
            label_fr=tac["name"],
            label_en=tac["name"],
            definition=desc,
            family=Family.VOLET_ATTAQUE,
            kind="Tactic",
            tactic_name=tac["name"],
            text=f"{tac['name']}: {desc}"[:1200],
            provenance=Provenance(
                source_id=SOURCE_ID,
                source_version=version,
                source_ref=f"Tactic {tid}",
                source_url=f"{SOURCE_URL}/tactics/{tid}",
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        ))

    # 2. Techniques (+ subtechniques)
    raw_techniques = data.get("techniques", {})
    techniques = list(raw_techniques.values()) if isinstance(raw_techniques, dict) else raw_techniques
    for tech in techniques:
        tid = tech["id"]
        nid = f"{SOURCE_ID}:{version}:technique-{tid}"
        id_lookup[tid] = nid
        desc = (tech.get("description") or tech.get("name") or "").strip()
        platforms = tech.get("platforms") or []
        is_sub = bool(tech.get("subtechnique-of") or "." in tid)
        nodes.append(NodeBase(
            id=nid,
            label_fr=tech["name"],
            label_en=tech["name"],
            definition=desc,
            family=Family.VOLET_ATTAQUE,
            kind="Technique",
            technique_name=tech["name"],
            platforms=platforms if isinstance(platforms, list) else [str(platforms)],
            is_subtechnique=is_sub,
            text=f"{tech['name']}: {desc}"[:1200],
            provenance=Provenance(
                source_id=SOURCE_ID,
                source_version=version,
                source_ref=f"Technique {tid}",
                source_url=f"{SOURCE_URL}/techniques/{tid}",
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        ))

    # Subtechnique -> parent PART_OF, Technique -> Tactic ACHIEVES_TACTIC, platforms -> TARGETS
    for tech in techniques:
        tid = tech["id"]
        nid = id_lookup[tid]
        parent_id = tech.get("subtechnique-of")
        if parent_id and parent_id in id_lookup:
            edges.append(EdgeBase(
                source_id=nid,
                target_id=id_lookup[parent_id],
                type=EdgeType.PART_OF,
                part_type="subpart",
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=version,
                    source_ref=f"Technique {tid}",
                    source_url=f"{SOURCE_URL}/techniques/{tid}",
                    asserted_by=AssertedBy.SOURCE,
                ),
            ))
        for tac_ref in tech.get("tactics", []) or []:
            if tac_ref in id_lookup:
                edges.append(EdgeBase(
                    source_id=nid,
                    target_id=id_lookup[tac_ref],
                    type=EdgeType.ACHIEVES_TACTIC,
                    provenance=Provenance(
                        source_id=SOURCE_ID,
                        source_version=version,
                        source_ref=f"Technique {tid}",
                        source_url=f"{SOURCE_URL}/techniques/{tid}",
                        asserted_by=AssertedBy.SOURCE,
                    ),
                ))
        if known_concept_ids:
            for plat in tech.get("platforms", []) or []:
                concept_id = PLATFORM_CONCEPT_MAP.get(plat)
                if concept_id and concept_id in known_concept_ids:
                    edges.append(EdgeBase(
                        source_id=nid,
                        target_id=concept_id,
                        type=EdgeType.TARGETS,
                        targeting_method="inferred_from_platform",
                        provenance=Provenance(
                            source_id=SOURCE_ID,
                            source_version=version,
                            source_ref=f"Technique {tid}",
                            source_url=f"{SOURCE_URL}/techniques/{tid}",
                            asserted_by=AssertedBy.RULE,
                            review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                            evidence=[Evidence(
                                source_id=SOURCE_ID,
                                version="latest",
                                locator=f"Technique {tid}.platforms",
                                quote=str(plat)[:60],
                            )],
                        ),
                    ))

    # 3. Mitigations
    raw_mitigations = data.get("mitigations", {})
    mitigations = list(raw_mitigations.values()) if isinstance(raw_mitigations, dict) else raw_mitigations
    for mit in mitigations:
        mid = mit["id"]
        nid = f"{SOURCE_ID}:{version}:mitigation-{mid}"
        id_lookup[mid] = nid
        desc = (mit.get("description") or mit.get("name") or "").strip()
        nodes.append(NodeBase(
            id=nid,
            label_fr=mit["name"],
            label_en=mit["name"],
            definition=desc,
            description=desc,
            family=Family.VOLET_DEFENSE,
            kind="ControlImplementation",
            control_impl_name=mit["name"],
            framework="ATLAS",
            impl_type="technique",
            text=f"{mit['name']}: {desc}"[:1200],
            provenance=Provenance(
                source_id=SOURCE_ID,
                source_version=version,
                source_ref=f"Mitigation {mid}",
                source_url=f"{SOURCE_URL}/mitigations/{mid}",
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        ))

    # 4. Case studies -> Incident + INSTANCE_OF
    raw_cases = data.get("case-studies", {})
    cases = list(raw_cases.values()) if isinstance(raw_cases, dict) else raw_cases
    for cs in cases:
        cid = cs["id"]
        nid = f"{SOURCE_ID}:{version}:case-study-{cid}"
        id_lookup[cid] = nid
        summary = (cs.get("summary") or cs.get("description") or cs.get("name") or "").strip()
        nodes.append(NodeBase(
            id=nid,
            label_fr=cs["name"],
            label_en=cs["name"],
            definition=summary,
            family=Family.VOLET_ATTAQUE,
            kind="Incident",
            incident_name=cs["name"],
            incident_date=str(cs.get("incident-date") or cs.get("start-date") or ""),
            source_case_study="ATLAS",
            text=f"{cs['name']}: {summary}"[:1200],
            provenance=Provenance(
                source_id=SOURCE_ID,
                source_version=version,
                source_ref=f"Case Study {cid}",
                source_url=f"{SOURCE_URL}/studies/{cid}",
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        ))
        for step in cs.get("procedure", []) or []:
            tech_ref = step.get("technique")
            if tech_ref and tech_ref in id_lookup:
                edges.append(EdgeBase(
                    source_id=nid,
                    target_id=id_lookup[tech_ref],
                    type=EdgeType.INSTANCE_OF,
                    case_study_id=cid,
                    provenance=Provenance(
                        source_id=SOURCE_ID,
                        source_version=version,
                        source_ref=f"Case Study {cid}",
                        source_url=f"{SOURCE_URL}/studies/{cid}",
                        asserted_by=AssertedBy.SOURCE,
                    ),
                ))

    # 5. Relationships (v6 dict-of-dicts or list; explicit table; unknown types ignored & counted)
    raw_rels = data.get("relationships", {})
    rel_list: list[dict[str, Any]] = []
    if isinstance(raw_rels, dict):
        for _src, rmap in raw_rels.items():
            if isinstance(rmap, dict):
                for _rt, items in rmap.items():
                    if isinstance(items, list):
                        rel_list.extend(items)
    elif isinstance(raw_rels, list):
        rel_list = raw_rels

    unknown_rels: set[str] = set()
    for rel in rel_list:
        rtype = rel.get("relationship-type") or rel.get("type")
        src_ref = rel.get("source-ref") or rel.get("source")
        tgt_ref = rel.get("target-ref") or rel.get("target")
        if rtype == "mitigates" and src_ref in id_lookup and tgt_ref in id_lookup:
            edges.append(EdgeBase(
                source_id=id_lookup[src_ref],
                target_id=id_lookup[tgt_ref],
                type=EdgeType.MITIGATES,
                mitigation_type="preventive",
                effectiveness="unknown",
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=version,
                    source_ref=f"{src_ref}->{tgt_ref}",
                    source_url=SOURCE_URL,
                    asserted_by=AssertedBy.SOURCE,
                ),
            ))
        elif rtype in ("subtechnique-of", "specializes") and src_ref in id_lookup and tgt_ref in id_lookup:
            edges.append(EdgeBase(
                source_id=id_lookup[src_ref],
                target_id=id_lookup[tgt_ref],
                type=EdgeType.PART_OF,
                part_type="subpart",
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=version,
                    source_ref=f"{src_ref}->{tgt_ref}",
                    source_url=SOURCE_URL,
                    asserted_by=AssertedBy.SOURCE,
                ),
            ))
        elif rtype == "achieves" and src_ref in id_lookup and tgt_ref in id_lookup:
            edges.append(EdgeBase(
                source_id=id_lookup[src_ref],
                target_id=id_lookup[tgt_ref],
                type=EdgeType.ACHIEVES_TACTIC,
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=version,
                    source_ref=f"{src_ref}->{tgt_ref}",
                    source_url=SOURCE_URL,
                    asserted_by=AssertedBy.SOURCE,
                ),
            ))
        elif rtype == "employs" and src_ref in id_lookup and tgt_ref in id_lookup:
            edges.append(EdgeBase(
                source_id=id_lookup[src_ref],
                target_id=id_lookup[tgt_ref],
                type=EdgeType.INSTANCE_OF,
                case_study_id=src_ref,
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=version,
                    source_ref=f"{src_ref}->{tgt_ref}",
                    source_url=SOURCE_URL,
                    asserted_by=AssertedBy.SOURCE,
                ),
            ))
        elif rtype:
            unknown_rels.add(str(rtype))

    counts = {
        "tactics": len(tactics),
        "techniques": len(techniques),
        "mitigations": len(mitigations),
        "case_studies": len(cases),
        "unknown_relationship_types": len(unknown_rels),
    }
    return nodes, edges, counts
