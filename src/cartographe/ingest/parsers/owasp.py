"""src/cartographe/ingest/parsers/owasp.py — Parseur OWASP LLM (2025, 2026) et Agentic (2026)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pdfplumber
import yaml

from cartographe.config import settings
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


def _load_owasp_kinds(curated_path: Path | None = None) -> dict[str, dict[str, Any]]:
    path = curated_path or (settings.ontology_path / "curated" / "owasp_kinds.yaml")
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    out: dict[str, dict[str, Any]] = {}
    for ed in data.get("owasp_editions", []):
        for entry in ed.get("entries", []):
            out[entry["id"]] = entry
    return out


def _kind_for_entry(entry_id: str, title: str, curated: dict[str, dict[str, Any]]) -> str:
    if entry_id in curated:
        pk = curated[entry_id].get("primary_kind", "VoletAttaque:Technique")
        return pk.split(":")[-1]
    t = title.lower()
    if any(w in t for w in ("agency", "weakness", "handling", "leakage", "exposure")):
        return "Vulnerability"
    if any(w in t for w in ("misinformation", "consumption", "disclosure", "harm")):
        return "Harm"
    return "Technique"


def parse_owasp_2025(raw_dir: Path) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    base = raw_dir / "owasp-llm-2025" / "2025"
    if not base.exists():
        return [], [], {"entries": 0, "mitigations": 0}

    curated = _load_owasp_kinds()
    nodes: list[NodeBase] = []
    edges: list[EdgeBase] = []
    source_id = "owasp-llm-2025"
    version = "2025"
    url = "https://genai.owasp.org/resource/owasp-genai-llm-top-10-2025/"
    mit_count = 0
    entry_count = 0

    for md_file in sorted(base.glob("LLM*.md")):
        content = md_file.read_text(encoding="utf-8")
        m_hdr = re.search(r"^##\s+(LLM\d{2}:2025)\s+(.+)$", content, re.M)
        if not m_hdr:
            continue
        eid = m_hdr.group(1).strip()
        title = m_hdr.group(2).strip()
        entry_count += 1
        kind = _kind_for_entry(eid, title, curated)

        desc_match = re.search(r"###\s+Description\s+(.*?)(?=\n###|\Z)", content, re.S)
        desc = re.sub(r"\s+", " ", desc_match.group(1)).strip() if desc_match else title

        nid = f"{source_id}:{version}:{eid}"
        nodes.append(NodeBase(
            id=nid,
            label_fr=f"{eid} {title}",
            label_en=f"{eid} {title}",
            definition=desc[:500],
            family=Family.VOLET_ATTAQUE,
            kind=kind,
            technique_name=title if kind == "Technique" else None,
            vulnerability_name=title if kind == "Vulnerability" else None,
            harm_name=title if kind == "Harm" else None,
            text=f"{eid} {title}: {desc}"[:1200],
            provenance=Provenance(
                source_id=source_id,
                source_version=version,
                source_ref=eid,
                source_url=url,
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        ))

        # Prevention / Mitigation strategies
        prev_match = re.search(r"###\s+(?:Prevention and Mitigation Strategies|Mitigation|Prevention)\s+(.*?)(?=\n###\s+[A-Z]|\Z)", content, re.S | re.I)
        if prev_match:
            bullets = [
                re.sub(r"^[\-\*\d\.\s]+", "", ln).strip()
                for ln in prev_match.group(1).splitlines()
                if re.match(r"^\s*(?:[\-\*]|\d+\.)\s+\S", ln)
            ]
            for idx, b in enumerate(bullets[:8], 1):
                mit_count += 1
                mid = f"{source_id}:{version}:mitigation-{eid}-{idx}"
                nodes.append(NodeBase(
                    id=mid,
                    label_fr=f"{eid} Mesure {idx}: {b[:60]}",
                    label_en=f"{eid} Mitigation {idx}: {b[:60]}",
                    definition=b[:500],
                    description=b[:500],
                    family=Family.VOLET_DEFENSE,
                    kind="ControlImplementation",
                    control_impl_name=f"{eid} Mitigation {idx}",
                    framework="OWASP",
                    impl_type="technique",
                    text=b[:1200],
                    provenance=Provenance(
                        source_id=source_id,
                        source_version=version,
                        source_ref=f"{eid} Prevention {idx}",
                        source_url=url,
                        asserted_by=AssertedBy.SOURCE,
                        review_status=ReviewStatus.UNREVIEWED,
                    ),
                ))
                edges.append(EdgeBase(
                    source_id=mid,
                    target_id=nid,
                    type=EdgeType.MITIGATES,
                    mitigation_type="preventive",
                    effectiveness="unknown",
                    provenance=Provenance(
                        source_id=source_id,
                        source_version=version,
                        source_ref=f"{eid} Prevention {idx}",
                        source_url=url,
                        asserted_by=AssertedBy.SOURCE,
                    ),
                ))

    return nodes, edges, {"entries": entry_count, "mitigations": mit_count}


def parse_owasp_2026_pdf(
    raw_dir: Path,
    source_id: str,
    version: str,
    rel_pdf_path: Path,
    prefix: str,
    url: str,
) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    pdf_file = raw_dir / rel_pdf_path
    if not pdf_file.exists():
        return [], [], {"entries": 0, "mitigations": 0}

    curated = _load_owasp_kinds()
    with pdfplumber.open(pdf_file) as pdf:
        full_text = "\n".join((p.extract_text() or "") for p in pdf.pages)

    # Extraire les 10 entrées depuis le texte (ex: LLM01:2026 Prompt Injection ou ASI01: Agent Goal Hijack)
    pat = re.compile(rf"\b({prefix}\d{{2}})(?::2026)?[:\s]+\s*([A-Z][A-Za-z0-9 &,\-/()]{{4,65}})")
    found: dict[str, str] = {}
    for m in pat.finditer(full_text):
        code = f"{m.group(1)}:2026"
        title = re.sub(r"\s+\d+$", "", m.group(2)).strip()
        if code not in found and len(title) >= 5 and "governance the-loop" not in title.lower():
            found[code] = title

    nodes: list[NodeBase] = []
    edges: list[EdgeBase] = []
    for code, title in sorted(found.items()):
        kind = _kind_for_entry(code, title, curated)
        pos = full_text.find(m.group(1) if found else code)
        ctx = re.sub(r"\s+", " ", full_text[max(0, full_text.find(code)):max(0, full_text.find(code)) + 600]).strip()
        nid = f"{source_id}:{version}:{code}"
        nodes.append(NodeBase(
            id=nid,
            label_fr=f"{code} {title}",
            label_en=f"{code} {title}",
            definition=ctx[:500] or title,
            family=Family.VOLET_ATTAQUE,
            kind=kind,
            technique_name=title if kind == "Technique" else None,
            vulnerability_name=title if kind == "Vulnerability" else None,
            harm_name=title if kind == "Harm" else None,
            text=(ctx or title)[:1200],
            provenance=Provenance(
                source_id=source_id,
                source_version=version,
                source_ref=code,
                source_url=url,
                asserted_by=AssertedBy.SOURCE,
                review_status=ReviewStatus.UNREVIEWED,
            ),
        ))

    return nodes, edges, {"entries": len(nodes), "mitigations": 0}


def link_owasp_editions(nodes_2025: list[NodeBase], nodes_2026: list[NodeBase]) -> list[EdgeBase]:
    """Crée les arêtes EQUIVALENT_TO / RENAMED_TO entre éditions 2025 et 2026 par correspondance de titre."""
    edges: list[EdgeBase] = []
    by_name_2026: dict[str, NodeBase] = {}
    for n in nodes_2026:
        if n.family == Family.VOLET_ATTAQUE:
            clean = re.sub(r"^(?:LLM|ASI)\d{2}:\d{4}\s+", "", n.label_en or n.label_fr).lower().strip()
            by_name_2026[clean] = n

    for n25 in nodes_2025:
        if n25.family != Family.VOLET_ATTAQUE:
            continue
        clean25 = re.sub(r"^LLM\d{2}:\d{4}\s+", "", n25.label_en or n25.label_fr).lower().strip()
        if clean25 in by_name_2026:
            n26 = by_name_2026[clean25]
            same_id = n25.id.split(":")[-2] == n26.id.split(":")[-2]
            etype = EdgeType.EQUIVALENT_TO if same_id else EdgeType.RENAMED_TO
            edges.append(EdgeBase(
                source_id=n26.id,
                target_id=n25.id,
                type=etype,
                supersession_type="full",
                provenance=Provenance(
                    source_id="owasp-llm-2026",
                    source_version="2026",
                    source_ref=f"{n26.provenance.source_ref} <-> {n25.provenance.source_ref}",
                    source_url="https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/",
                    asserted_by=AssertedBy.RULE,
                    review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                    evidence=[Evidence(
                        source_id="owasp-llm-2026",
                        version="2026",
                        locator=n26.provenance.source_ref,
                        quote=" ".join((n26.label_en or "").split()[:10]),
                    )],
                ),
            ))
    return edges
