"""src/cartographe/ingest/parsers/tier2.py — Parseurs Tier 2 officiels (NIST CSF 2.0, NIST 800-53 r5, MITRE D3FEND)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cartographe.models import (
    AssertedBy,
    EdgeBase,
    EdgeType,
    Family,
    NodeBase,
    Provenance,
    ReviewStatus,
)


def _extract_oscal_prose(parts: list[dict[str, Any]] | None) -> str:
    if not parts:
        return ""
    texts: list[str] = []
    for p in parts:
        if p.get("prose"):
            texts.append(str(p["prose"]).strip())
        if p.get("parts"):
            sub = _extract_oscal_prose(p["parts"])
            if sub:
                texts.append(sub)
    return " ".join(texts).strip()


def parse_nist_csf_2_0(raw_dir: Path) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    """Parse NIST CSF 2.0 OSCAL JSON -> Functions (Method), Categories (Method), Subcategories (ControlObjective)."""
    p = raw_dir / "nist-csf-2-0" / "2.0" / "csf_2.0.oscal.json"
    if not p.exists():
        return [], [], {"functions": 0, "categories": 0, "subcategories": 0}

    data = json.loads(p.read_text(encoding="utf-8"))
    catalog = data.get("catalog", {})
    source_id = "nist-csf-2-0"
    version = "2.0"
    url = "https://www.nist.gov/cyberframework"

    nodes: list[NodeBase] = []
    edges: list[EdgeBase] = []
    fn_cnt = cat_cnt = sub_cnt = 0

    for fn_group in catalog.get("groups", []):
        fn_id = str(fn_group.get("id", "")).upper()
        fn_title = str(fn_group.get("title", fn_id))
        if not fn_id:
            continue
        fn_cnt += 1
        fn_nid = f"{source_id}:{version}:function-{fn_id}"
        nodes.append(NodeBase(
            id=fn_nid,
            label_fr=f"CSF {fn_id} — {fn_title}",
            label_en=f"CSF {fn_id} — {fn_title}",
            definition=f"NIST CSF 2.0 Function {fn_title}",
            family=Family.ELEMENT,
            kind="Method",
            title=fn_title,
            text=f"NIST CSF 2.0 Function {fn_id}: {fn_title}"[:1200],
            provenance=Provenance(
                source_id=source_id,
                source_version=version,
                source_ref=fn_id,
                source_url=url,
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        ))

        for cat_group in fn_group.get("groups") or fn_group.get("controls", []):
            cat_id = str(cat_group.get("id", "")).upper()
            cat_title = str(cat_group.get("title", cat_id))
            if not cat_id:
                continue
            cat_cnt += 1
            cat_nid = f"{source_id}:{version}:category-{cat_id}"
            cat_prose = _extract_oscal_prose(cat_group.get("parts")) or cat_title
            nodes.append(NodeBase(
                id=cat_nid,
                label_fr=f"{cat_id} — {cat_title}",
                label_en=f"{cat_id} — {cat_title}",
                definition=cat_prose[:500],
                family=Family.ELEMENT,
                kind="Method",
                title=cat_title,
                text=f"{cat_id} {cat_title}: {cat_prose}"[:1200],
                provenance=Provenance(
                    source_id=source_id,
                    source_version=version,
                    source_ref=cat_id,
                    source_url=url,
                    asserted_by=AssertedBy.SOURCE,
                    review_status=ReviewStatus.UNREVIEWED,
                ),
            ))
            edges.append(EdgeBase(
                source_id=cat_nid,
                target_id=fn_nid,
                type=EdgeType.PART_OF,
                part_type="composition",
                provenance=Provenance(
                    source_id=source_id,
                    source_version=version,
                    source_ref=cat_id,
                    source_url=url,
                    asserted_by=AssertedBy.SOURCE,
                ),
            ))

            for ctrl in cat_group.get("controls", []):
                sub_id = str(ctrl.get("id", "")).upper()
                if not sub_id:
                    continue
                sub_cnt += 1
                sub_nid = f"{source_id}:{version}:subcategory-{sub_id}"
                prose = _extract_oscal_prose(ctrl.get("parts")) or str(ctrl.get("title", sub_id))
                nodes.append(NodeBase(
                    id=sub_nid,
                    label_fr=f"{sub_id}: {prose[:70]}",
                    label_en=f"{sub_id}: {prose[:70]}",
                    definition=prose[:500],
                    family=Family.VOLET_DEFENSE,
                    kind="ControlObjective",
                    control_objective_name=sub_id,
                    framework="NIST_CSF",
                    text=f"{sub_id}: {prose}"[:1200],
                    provenance=Provenance(
                        source_id=source_id,
                        source_version=version,
                        source_ref=sub_id,
                        source_url=url,
                        asserted_by=AssertedBy.SOURCE,
                        review_status=ReviewStatus.UNREVIEWED,
                    ),
                ))
                edges.append(EdgeBase(
                    source_id=sub_nid,
                    target_id=cat_nid,
                    type=EdgeType.PART_OF,
                    part_type="composition",
                    provenance=Provenance(
                        source_id=source_id,
                        source_version=version,
                        source_ref=sub_id,
                        source_url=url,
                        asserted_by=AssertedBy.SOURCE,
                    ),
                ))

    return nodes, edges, {"functions": fn_cnt, "categories": cat_cnt, "subcategories": sub_cnt}


def parse_nist_800_53_r5(raw_dir: Path) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    """Parse NIST SP 800-53 rev5 OSCAL JSON -> Base controls (ControlImplementation) + families (Method)."""
    p = raw_dir / "nist-800-53-r5" / "rev5" / "800-53_rev5.oscal.json"
    if not p.exists():
        return [], [], {"families": 0, "controls": 0}

    data = json.loads(p.read_text(encoding="utf-8"))
    catalog = data.get("catalog", {})
    source_id = "nist-800-53-r5"
    version = "rev5"
    url = "https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final"

    nodes: list[NodeBase] = []
    edges: list[EdgeBase] = []
    fam_cnt = ctrl_cnt = 0

    for grp in catalog.get("groups", []):
        gid = str(grp.get("id", "")).upper()
        gtitle = str(grp.get("title", gid))
        if not gid:
            continue
        fam_cnt += 1
        fam_nid = f"{source_id}:{version}:family-{gid}"
        nodes.append(NodeBase(
            id=fam_nid,
            label_fr=f"800-53 {gid} — {gtitle}",
            label_en=f"800-53 {gid} — {gtitle}",
            definition=f"NIST SP 800-53 Rev. 5 Family {gtitle}",
            family=Family.ELEMENT,
            kind="Method",
            title=gtitle,
            text=f"NIST SP 800-53 Rev. 5 {gid}: {gtitle}"[:1200],
            provenance=Provenance(
                source_id=source_id,
                source_version=version,
                source_ref=gid,
                source_url=url,
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        ))

        for ctrl in grp.get("controls", []):
            cid = str(ctrl.get("id", "")).upper()
            ctitle = str(ctrl.get("title", cid))
            if not cid:
                continue
            ctrl_cnt += 1
            cnid = f"{source_id}:{version}:control-{cid}"
            prose = _extract_oscal_prose(ctrl.get("parts")) or ctitle
            nodes.append(NodeBase(
                id=cnid,
                label_fr=f"{cid} — {ctitle}",
                label_en=f"{cid} — {ctitle}",
                definition=prose[:500],
                description=prose[:500],
                family=Family.VOLET_DEFENSE,
                kind="ControlImplementation",
                control_impl_name=f"{cid} {ctitle}",
                framework="NIST_800-53",
                impl_type="technique",
                text=f"{cid} {ctitle}: {prose}"[:1200],
                provenance=Provenance(
                    source_id=source_id,
                    source_version=version,
                    source_ref=cid,
                    source_url=url,
                    asserted_by=AssertedBy.SOURCE,
                    review_status=ReviewStatus.UNREVIEWED,
                ),
            ))
            edges.append(EdgeBase(
                source_id=cnid,
                target_id=fam_nid,
                type=EdgeType.PART_OF,
                part_type="composition",
                provenance=Provenance(
                    source_id=source_id,
                    source_version=version,
                    source_ref=cid,
                    source_url=url,
                    asserted_by=AssertedBy.SOURCE,
                ),
            ))

    return nodes, edges, {"families": fam_cnt, "controls": ctrl_cnt}


def parse_mitre_d3fend(raw_dir: Path) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    """Parse MITRE D3FEND JSON-LD -> Defensive techniques (ControlImplementation) avec d3f:d3fend-id."""
    p = raw_dir / "mitre-d3fend" / "latest" / "d3fend.json"
    if not p.exists():
        return [], [], {"techniques": 0}

    data = json.loads(p.read_text(encoding="utf-8"))
    graph = data.get("@graph", [])
    source_id = "mitre-d3fend"
    version = "latest"
    url = "https://d3fend.mitre.org"

    nodes: list[NodeBase] = []
    edges: list[EdgeBase] = []
    seen_ids: set[str] = set()

    for item in graph:
        d3f_id = item.get("d3f:d3fend-id")
        if not d3f_id or not isinstance(d3f_id, str):
            continue
        if d3f_id in seen_ids:
            continue
        seen_ids.add(d3f_id)

        raw_label = item.get("rdfs:label", d3f_id)
        if isinstance(raw_label, dict):
            label = str(raw_label.get("@value") or d3f_id)
        elif isinstance(raw_label, list):
            label = str(raw_label[0].get("@value") if isinstance(raw_label[0], dict) else raw_label[0])
        else:
            label = str(raw_label)

        raw_def = item.get("d3f:definition") or label
        if isinstance(raw_def, dict):
            defn = str(raw_def.get("@value") or label)
        elif isinstance(raw_def, list):
            defn = str(raw_def[0].get("@value") if isinstance(raw_def[0], dict) else raw_def[0])
        else:
            defn = str(raw_def)

        nid = f"{source_id}:{version}:{d3f_id}"
        nodes.append(NodeBase(
            id=nid,
            label_fr=f"{d3f_id} — {label}",
            label_en=f"{d3f_id} — {label}",
            definition=defn[:500],
            description=defn[:500],
            family=Family.VOLET_DEFENSE,
            kind="ControlImplementation",
            control_impl_name=f"{d3f_id} {label}",
            framework="D3FEND",
            impl_type="technique",
            text=f"{d3f_id} {label}: {defn}"[:1200],
            provenance=Provenance(
                source_id=source_id,
                source_version=version,
                source_ref=d3f_id,
                source_url=f"{url}/technique/d3f:{label.replace(' ', '')}",
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        ))

    return nodes, edges, {"techniques": len(nodes)}
