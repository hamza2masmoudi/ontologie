"""src/cartographe/ingest/parsers/nist_ai_100_2.py — Parseur NIST AI 100-2 E2025 (Adversarial ML Taxonomy)."""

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

SOURCE_ID = "nist-ai-100-2"
SOURCE_VERSION = "E2025"
SOURCE_URL = "https://nvlpubs.nist.gov/nistpubs/ai/nist.ai.100-2e2025.pdf"

ATTACKER_OBJECTIVES = [
    ("availability", "Availability Violation", "Violation de disponibilité"),
    ("integrity", "Integrity Violation", "Violation d'intégrité"),
    ("privacy", "Privacy Compromise", "Compromission de confidentialité / vie privée"),
    ("misuse", "Abuse Facilitation / Misuse", "Facilitation d'abus"),
]

SECTION_RE = re.compile(r"^(\d+(?:\.\d+){1,3})\.?\s+([A-Z][A-Za-z0-9 ,\-/()]{4,80})$", re.M)


def parse_nist_ai_100_2(raw_dir: Path) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    pdf_file = raw_dir / "nist-ai-100-2" / "E2025" / "nist.ai.100-2e2025.pdf"
    if not pdf_file.exists():
        return [], [], {"tactics": 0, "techniques": 0, "mitigations": 0}

    with pdfplumber.open(pdf_file) as pdf:
        full_text = "\n".join((p.extract_text() or "") for p in pdf.pages)

    nodes: list[NodeBase] = []
    edges: list[EdgeBase] = []
    tactic_ids: dict[str, str] = {}

    # 1. 4 objectifs de l'attaquant -> Tactic
    full_lower = full_text.lower()
    for slug, en_name, fr_name in ATTACKER_OBJECTIVES:
        if slug in full_lower:
            tid = f"{SOURCE_ID}:{SOURCE_VERSION}:tactic-{slug}"
            tactic_ids[slug] = tid
            nodes.append(NodeBase(
                id=tid,
                label_fr=fr_name,
                label_en=en_name,
                definition=f"NIST AI 100-2 E2025 Attacker Objective: {en_name}",
                family=Family.VOLET_ATTAQUE,
                kind="Tactic",
                tactic_name=en_name,
                text=f"Attacker Objective: {en_name}"[:1200],
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=SOURCE_VERSION,
                    source_ref=f"Objective:{en_name}",
                    source_url=SOURCE_URL,
                    asserted_by=AssertedBy.SOURCE,
                    review_status=ReviewStatus.UNREVIEWED,
                ),
            ))

    # 2. Classes & types d'attaques et mitigations issus des titres de section numérotés
    seen_sec: set[str] = set()
    tech_count = 0
    mit_count = 0
    sec_to_nid: dict[str, str] = {}

    for m in SECTION_RE.finditer(full_text):
        sec_num = m.group(1)
        title = m.group(2).strip()
        if sec_num in seen_sec or len(title) < 5 or ". ." in title or ".." in title:
            continue
        if any(skip in title.lower() for skip in ("table of contents", "references", "appendix", "glossary", "introduction", "scope")):
            continue
        seen_sec.add(sec_num)

        snippet = re.sub(r"\s+", " ", full_text[m.start():m.start() + 500]).strip()
        title_lower = title.lower()

        is_attack_title = any(
            w in title_lower
            for w in ("attack", "poison", "evasion", "extraction", "inference", "injection", "jailbreak", "backdoor", "abuse", "privacy", "reconstruction")
        )
        is_mitigation_title = (not is_attack_title) and any(
            w in title_lower for w in ("mitigation", "defense", "defend", "countermeasure", "robustness")
        )

        if is_mitigation_title:
            mit_count += 1
            nid = f"{SOURCE_ID}:{SOURCE_VERSION}:mitigation-{sec_num}"
            sec_to_nid[sec_num] = nid
            nodes.append(NodeBase(
                id=nid,
                label_fr=f"{sec_num} {title}",
                label_en=f"{sec_num} {title}",
                definition=snippet[:400],
                description=snippet[:400],
                family=Family.VOLET_DEFENSE,
                kind="ControlImplementation",
                control_impl_name=title,
                framework="NIST_AI_RMF",
                impl_type="technique",
                text=snippet[:1200],
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=SOURCE_VERSION,
                    source_ref=f"Section {sec_num}",
                    source_url=SOURCE_URL,
                    asserted_by=AssertedBy.SOURCE,
                    review_status=ReviewStatus.UNREVIEWED,
                ),
            ))
            # Lien vers technique parente si même préfixe de section
            parent_sec = ".".join(sec_num.split(".")[:-1])
            parent_nid = sec_to_nid.get(parent_sec)
            if parent_nid and ":technique-" in parent_nid:
                edges.append(EdgeBase(
                    source_id=nid,
                    target_id=parent_nid,
                    type=EdgeType.MITIGATES,
                    mitigation_type="preventive",
                    effectiveness="unknown",
                    provenance=Provenance(
                        source_id=SOURCE_ID,
                        source_version=SOURCE_VERSION,
                        source_ref=f"Section {sec_num}",
                        source_url=SOURCE_URL,
                        asserted_by=AssertedBy.RULE,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                        evidence=[Evidence(
                            source_id=SOURCE_ID,
                            version=SOURCE_VERSION,
                            locator=f"Section {sec_num}",
                            quote=" ".join(title.split()[:10]),
                        )],
                    ),
                ))
        elif is_attack_title:
            tech_count += 1
            nid = f"{SOURCE_ID}:{SOURCE_VERSION}:technique-{sec_num}"
            sec_to_nid[sec_num] = nid
            nodes.append(NodeBase(
                id=nid,
                label_fr=f"{sec_num} {title}",
                label_en=f"{sec_num} {title}",
                definition=snippet[:400],
                family=Family.VOLET_ATTAQUE,
                kind="Technique",
                technique_name=title,
                is_subtechnique=sec_num.count(".") >= 2,
                text=snippet[:1200],
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=SOURCE_VERSION,
                    source_ref=f"Section {sec_num}",
                    source_url=SOURCE_URL,
                    asserted_by=AssertedBy.SOURCE,
                    review_status=ReviewStatus.UNREVIEWED,
                ),
            ))
            parent_sec = ".".join(sec_num.split(".")[:-1])
            if parent_sec in sec_to_nid:
                edges.append(EdgeBase(
                    source_id=nid,
                    target_id=sec_to_nid[parent_sec],
                    type=EdgeType.PART_OF,
                    part_type="subpart",
                    provenance=Provenance(
                        source_id=SOURCE_ID,
                        source_version=SOURCE_VERSION,
                        source_ref=f"Section {sec_num}",
                        source_url=SOURCE_URL,
                        asserted_by=AssertedBy.SOURCE,
                    ),
                ))
            # Rattachement à l'objectif attaquant si mot-clé présent
            for slug, tid in tactic_ids.items():
                if slug in snippet.lower():
                    edges.append(EdgeBase(
                        source_id=nid,
                        target_id=tid,
                        type=EdgeType.ACHIEVES_TACTIC,
                        provenance=Provenance(
                            source_id=SOURCE_ID,
                            source_version=SOURCE_VERSION,
                            source_ref=f"Section {sec_num}",
                            source_url=SOURCE_URL,
                            asserted_by=AssertedBy.RULE,
                            review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                            evidence=[Evidence(
                                source_id=SOURCE_ID,
                                version=SOURCE_VERSION,
                                locator=f"Section {sec_num}",
                                quote=slug,
                            )],
                        ),
                    ))
                    break

    return nodes, edges, {
        "tactics": len(tactic_ids),
        "techniques": tech_count,
        "mitigations": mit_count,
    }
