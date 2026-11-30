"""src/cartographe/ingest/parsers/ai_act.py — Parseur AI Act (UE) 2024/1689 + Omnibus 2026/1744 (EUR-Lex HTML/XML)."""

from __future__ import annotations

import re
from pathlib import Path

from bs4 import BeautifulSoup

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

SOURCE_ID = "ai-act"
VERSION = "2024-1689+2026-1744"
URL_AI_ACT = "https://eur-lex.europa.eu/eli/reg/2024/1689/oj"
URL_OMNIBUS = "https://eur-lex.europa.eu/eli/reg/2026/1744/oj"

RECIPIENT_PATTERNS = {
    "concept:Acteur:Fournisseur": re.compile(r"\b(providers?|fournisseurs?)\b", re.I),
    "concept:Acteur:Deployeur": re.compile(r"\b(deployers?|déployeurs?)\b", re.I),
    "concept:Acteur:Importateur": re.compile(r"\b(importers?|importateurs?)\b", re.I),
    "concept:Acteur:Distributeur": re.compile(r"\b(distributors?|distributeurs?)\b", re.I),
    "concept:Acteur:Mandataire": re.compile(r"\b(authorised representatives?|mandataires?)\b", re.I),
    "concept:Acteur:FabricantDeProduit": re.compile(r"\b(product manufacturers?|fabricants? de produits?)\b", re.I),
    "concept:Acteur:Operateur": re.compile(r"\b(operators?|opérateurs?)\b", re.I),
}

CLASS_PATTERNS = {
    "concept:SystemeIA:RiskClass:HautRisque": re.compile(r"\b(high-risk AI systems?|systèmes? d['’]IA à haut risque)\b", re.I),
    "concept:SystemeIA:RiskClass:GPAI": re.compile(r"\b(general-purpose AI models?|modèles? d['’]IA à usage général)\b", re.I),
    "concept:SystemeIA:RiskClass:RisqueSystemique": re.compile(r"\b(systemic risk|risque systémique)\b", re.I),
    "concept:SystemeIA:RiskClass:Transparence": re.compile(r"\b(certain AI systems|transparency obligations|obligations? de transparence)\b", re.I),
}

MODAL_RE = re.compile(r"\b(shall be prohibited|shall not|shall|est interdit|sont interdits|doit|doivent)\b", re.I)
SANCTION_AMT_RE = re.compile(r"(\d[\d\s\.,]*)\s*(?:000\s*000|million)?\s*EUR|(\d+(?:[,\.]\d+)?)\s*%", re.I)


def _first_words(text: str, n: int = 12) -> str:
    return " ".join(text.split()[:n])


def _extract_paragraphs_by_art(html_text: str) -> dict[str, list[str]]:
    import warnings
    from bs4 import XMLParsedAsHTMLWarning
    warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
    soup = BeautifulSoup(html_text, "lxml")
    current_art = "0"
    paragraphs_by_art: dict[str, list[str]] = {}
    for el in soup.find_all(["p", "div", "span"]):
        txt = el.get_text(" ", strip=True)
        if not txt:
            continue
        m_art = re.match(r"^Article\s+(\d+[a-z]?)\b", txt, re.I)
        if m_art and len(txt) < 80:
            current_art = m_art.group(1)
            paragraphs_by_art.setdefault(current_art, [])
            continue
        if el.name == "p" and current_art != "0" and len(txt) > 20:
            paragraphs_by_art.setdefault(current_art, []).append(txt)
    return paragraphs_by_art


def parse_ai_act_html(
    html_text: str,
    known_concepts: set[str] | None = None,
    omnibus_html: str | None = None,
    fr_html: str | None = None,
) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    """Parse un fichier HTML officiel EUR-Lex AI Act (EN + FR officiel + Omnibus optionnel)."""
    nodes: list[NodeBase] = []
    edges: list[EdgeBase] = []
    norm_by_art: dict[str, str] = {}
    prov_by_art: dict[str, str] = {}

    paragraphs_by_art = _extract_paragraphs_by_art(html_text)
    fr_paras_by_art = _extract_paragraphs_by_art(fr_html) if fr_html else {}

    prov_count = 0
    norm_count = 0
    prohibited_count = 0
    sanction_count = 0
    milestone_count = 0

    for art_num, paras in paragraphs_by_art.items():
        fr_paras = fr_paras_by_art.get(art_num, [])
        article_inherited_roles: list[tuple[str, str]] = []  # [(concept_id, quote)]
        for idx, p_text in enumerate(paras, 1):
            fr_text = fr_paras[idx - 1] if idx - 1 < len(fr_paras) else p_text
            locator = f"Art. {art_num}({idx})"
            pid = f"{SOURCE_ID}:{VERSION}:prov-art-{art_num}-{idx}"
            prov_count += 1
            prov_by_art.setdefault(art_num, pid)
            nodes.append(NodeBase(
                id=pid,
                label_fr=locator,
                label_en=locator,
                definition=fr_text[:500],
                family=Family.ELEMENT,
                kind="Provision",
                number=locator,
                text=fr_text[:1200],
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=VERSION,
                    source_ref=locator,
                    source_url=URL_AI_ACT,
                    asserted_by=AssertedBy.SOURCE,
                ),
            ))

            m_mod = MODAL_RE.search(p_text)
            if m_mod:
                norm_count += 1
                nid = f"{SOURCE_ID}:{VERSION}:norm-art-{art_num}-{idx}"
                norm_by_art.setdefault(art_num, nid)
                mod_raw = m_mod.group(1).lower()
                mod_marker = "shall_be_prohibited" if "prohibit" in mod_raw or "interdit" in mod_raw else (
                    "shall_not" if "not" in mod_raw else "shall"
                )
                nodes.append(NodeBase(
                    id=nid,
                    label_fr=f"{locator}: {fr_text[:70]}",
                    label_en=f"{locator}: {p_text[:70]}",
                    definition=fr_text[:500],
                    family=Family.ELEMENT,
                    kind="Norm",
                    force=ForceNorme.OBLIGATION_LEGALE,
                    authority="UE",
                    text=fr_text[:1200],
                    provenance=Provenance(
                        source_id=SOURCE_ID,
                        source_version=VERSION,
                        source_ref=locator,
                        source_url=URL_AI_ACT,
                        asserted_by=AssertedBy.RULE,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                        evidence=[Evidence(
                            source_id=SOURCE_ID,
                            version=VERSION,
                            locator=locator,
                            quote=_first_words(p_text, 12),
                        )],
                    ),
                ))
                edges.append(EdgeBase(
                    source_id=pid,
                    target_id=nid,
                    type=EdgeType.EXPRESSES,
                    modality_marker=mod_marker,  # type: ignore[arg-type]
                    provenance=Provenance(
                        source_id=SOURCE_ID,
                        source_version=VERSION,
                        source_ref=locator,
                        source_url=URL_AI_ACT,
                        asserted_by=AssertedBy.RULE,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                    ),
                ))

                # IMPOSES_ON (destinataire détecté avec preuve R4)
                for role_cid, pat in RECIPIENT_PATTERNS.items():
                    if known_concepts and role_cid not in known_concepts:
                        continue
                    m_role = pat.search(p_text)
                    if m_role:
                        edges.append(EdgeBase(
                            source_id=nid,
                            target_id=role_cid,
                            type=EdgeType.IMPOSES_ON,
                            detection_method="explicit_text",
                            provenance=Provenance(
                                source_id=SOURCE_ID,
                                source_version=VERSION,
                                source_ref=locator,
                                source_url=URL_AI_ACT,
                                asserted_by=AssertedBy.RULE,
                                review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                                evidence=[Evidence(
                                    source_id=SOURCE_ID,
                                    version=VERSION,
                                    locator=locator,
                                    quote=m_role.group(0),
                                )],
                            ),
                        ))

                # APPLIES_TO (classes réglementaires)
                for cls_cid, pat in CLASS_PATTERNS.items():
                    if known_concepts and cls_cid not in known_concepts:
                        continue
                    m_cls = pat.search(p_text)
                    if m_cls:
                        edges.append(EdgeBase(
                            source_id=nid,
                            target_id=cls_cid,
                            type=EdgeType.APPLIES_TO,
                            applicability_level="direct",
                            provenance=Provenance(
                                source_id=SOURCE_ID,
                                source_version=VERSION,
                                source_ref=locator,
                                source_url=URL_AI_ACT,
                                asserted_by=AssertedBy.RULE,
                                review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                                evidence=[Evidence(
                                    source_id=SOURCE_ID,
                                    version=VERSION,
                                    locator=locator,
                                    quote=m_cls.group(0),
                                )],
                            ),
                        ))

                # Art. 5 -> ProhibitedUse
                if art_num == "5" and mod_marker == "shall_be_prohibited":
                    prohibited_count += 1
                    puid = f"{SOURCE_ID}:{VERSION}:prohibited-{art_num}-{idx}"
                    nodes.append(NodeBase(
                        id=puid,
                        label_fr=f"Pratique interdite {locator}",
                        label_en=f"Prohibited practice {locator}",
                        family=Family.VOLET_ATTAQUE,
                        kind="ProhibitedUse",
                        prohibited_use_name=p_text[:80],
                        prohibited_article=locator,
                        text=p_text[:1200],
                        provenance=Provenance(
                            source_id=SOURCE_ID,
                            source_version=VERSION,
                            source_ref=locator,
                            source_url=URL_AI_ACT,
                            asserted_by=AssertedBy.RULE,
                            review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                        ),
                    ))
                    edges.append(EdgeBase(
                        source_id=nid,
                        target_id=puid,
                        type=EdgeType.PART_OF,
                        provenance=Provenance(
                            source_id=SOURCE_ID,
                            source_version=VERSION,
                            source_ref=locator,
                            source_url=URL_AI_ACT,
                            asserted_by=AssertedBy.RULE,
                        ),
                    ))

            # Art. 99 & 101 -> Sanction
            if art_num in ("99", "101") and ("EUR" in p_text or "%" in p_text):
                sanction_count += 1
                sid = f"{SOURCE_ID}:{VERSION}:sanction-{art_num}-{idx}"
                nodes.append(NodeBase(
                    id=sid,
                    label_fr=f"Sanction {locator}",
                    label_en=f"Penalty {locator}",
                    family=Family.PILOTAGE,
                    kind="Sanction",
                    sanction_name=f"Sanction {locator}",
                    sanction_article=locator,
                    sanction_target="personne_morale",
                    text=p_text[:1200],
                    provenance=Provenance(
                        source_id=SOURCE_ID,
                        source_version=VERSION,
                        source_ref=locator,
                        source_url=URL_AI_ACT,
                        asserted_by=AssertedBy.RULE,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                    ),
                ))
                # Renvois d'articles par parsing
                for ref_art in re.findall(r"\bArticle\s+(\d+)\b", p_text, re.I):
                    if ref_art in norm_by_art:
                        edges.append(EdgeBase(
                            source_id=norm_by_art[ref_art],
                            target_id=sid,
                            type=EdgeType.SANCTIONED_BY,
                            article_reference=f"Art. {ref_art}",
                            parsed_from_text=True,
                            provenance=Provenance(
                                source_id=SOURCE_ID,
                                source_version=VERSION,
                                source_ref=locator,
                                source_url=URL_AI_ACT,
                                asserted_by=AssertedBy.RULE,
                                review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                                evidence=[Evidence(
                                    source_id=SOURCE_ID,
                                    version=VERSION,
                                    locator=locator,
                                    quote=f"Article {ref_art}",
                                )],
                            ),
                        ))

            # Art. 113 -> Milestone
            if art_num == "113":
                for m_date in re.finditer(r"\b(\d{1,2}\s+[A-Z][a-z]+\s+202\d|\d{4}-\d{2}-\d{2})\b", p_text):
                    milestone_count += 1
                    mid = f"{SOURCE_ID}:{VERSION}:milestone-113-{milestone_count}"
                    nodes.append(NodeBase(
                        id=mid,
                        label_fr=f"Échéance {m_date.group(1)}",
                        label_en=f"Milestone {m_date.group(1)}",
                        family=Family.PILOTAGE,
                        kind="Milestone",
                        milestone_name=f"Art. 113 — {m_date.group(1)}",
                        milestone_date=m_date.group(1),
                        regulation="AI_Act",
                        milestone_type="debut_application",
                        text=p_text[:1200],
                        provenance=Provenance(
                            source_id=SOURCE_ID,
                            source_version=VERSION,
                            source_ref=locator,
                            source_url=URL_AI_ACT,
                            asserted_by=AssertedBy.RULE,
                            review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                        ),
                    ))
                    if "5" in norm_by_art:
                        edges.append(EdgeBase(
                            source_id=mid,
                            target_id=norm_by_art["5"],
                            type=EdgeType.MILESTONE_FOR,
                            milestone_type="debut_application",
                            provenance=Provenance(
                                source_id=SOURCE_ID,
                                source_version=VERSION,
                                source_ref=locator,
                                source_url=URL_AI_ACT,
                                asserted_by=AssertedBy.RULE,
                            ),
                        ))

    # Omnibus 2026/1744 -> AmendingAct + MODIFIES
    if omnibus_html:
        omni_soup = BeautifulSoup(omnibus_html, "lxml")
        omni_text = omni_soup.get_text(" ", strip=True)
        omni_id = f"{SOURCE_ID}:{VERSION}:omnibus-2026-1744"
        nodes.append(NodeBase(
            id=omni_id,
            label_fr="Règlement Omnibus (UE) 2026/1744",
            label_en="Omnibus Regulation (EU) 2026/1744",
            family=Family.ELEMENT,
            kind="AmendingAct",
            text=omni_text[:1200],
            provenance=Provenance(
                source_id=SOURCE_ID,
                source_version=VERSION,
                source_ref="Règlement (UE) 2026/1744",
                source_url=URL_OMNIBUS,
                asserted_by=AssertedBy.SOURCE,
                valid_from="2026-07-27",
                review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
            ),
        ))
        for m_mod in re.finditer(r"(?:Article|l['’]article)\s+(\d+)\s+(?:is amended|est modifié)", omni_text, re.I):
            target_art = m_mod.group(1)
            if target_art in prov_by_art:
                edges.append(EdgeBase(
                    source_id=omni_id,
                    target_id=prov_by_art[target_art],
                    type=EdgeType.MODIFIES,
                    modification_type="amend",
                    modifies_valid_from="2026-07-27",
                    provenance=Provenance(
                        source_id=SOURCE_ID,
                        source_version=VERSION,
                        source_ref=f"Omnibus Art. {target_art}",
                        source_url=URL_OMNIBUS,
                        asserted_by=AssertedBy.RULE,
                        valid_from="2026-07-27",
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                        evidence=[Evidence(
                            source_id=SOURCE_ID,
                            version=VERSION,
                            locator=f"Omnibus Art. {target_art}",
                            quote=m_mod.group(0),
                        )],
                    ),
                ))

    # Annexe III : 8 domaines Haut Risque -> UseCase + QUALIFIES_AS HautRisque (si présents dans le HTML)
    annex_iii_domains = [
        ("1", "Biometrics", "Biométrie (Annexe III, pt 1)"),
        ("2", "Critical infrastructure", "Infrastructures critiques (Annexe III, pt 2)"),
        ("3", "Education and vocational training", "Éducation et formation professionnelle (Annexe III, pt 3)"),
        ("4", "Employment, workers", "Emploi, gestion des travailleurs et recrutement (Annexe III, pt 4)"),
        ("5", "Access to and enjoyment of essential private services", "Services privés et publics essentiels / crédit (Annexe III, pt 5)"),
        ("6", "Law enforcement", "Maintien de l'ordre (Annexe III, pt 6)"),
        ("7", "Migration, asylum and border control", "Migration, asile et contrôle aux frontières (Annexe III, pt 7)"),
        ("8", "Administration of justice and democratic processes", "Administration de la justice et processus démocratiques (Annexe III, pt 8)"),
    ]
    hr_concept = "concept:SystemeIA:RiskClass:HautRisque"
    for pt, en_key, fr_title in annex_iii_domains:
        if en_key.lower() in html_text.lower():
            uc_id = f"{SOURCE_ID}:{VERSION}:annex-iii-{pt}"
            nodes.append(NodeBase(
                id=uc_id,
                label_fr=fr_title,
                label_en=f"Annex III ({pt}) {en_key}",
                definition=f"Domaine d'usage haut risque AI Act Annexe III point {pt} : {fr_title}.",
                family=Family.SYSTEME_IA,
                kind="UseCase",
                sector=fr_title,
                text=f"AI Act Annexe III point {pt} — {fr_title} ({en_key})"[:1200],
                provenance=Provenance(
                    source_id=SOURCE_ID,
                    source_version=VERSION,
                    source_ref=f"Annex III({pt})",
                    source_url=URL_AI_ACT,
                    asserted_by=AssertedBy.SOURCE,
                    review_status=ReviewStatus.UNREVIEWED,
                ),
            ))
            if not known_concepts or hr_concept in known_concepts:
                edges.append(EdgeBase(
                    source_id=uc_id,
                    target_id=hr_concept,
                    type=EdgeType.QUALIFIES_AS,
                    qualifies_article="Art. 6(2) / Annex III",
                    qualifies_defeasible=True,
                    provenance=Provenance(
                        source_id=SOURCE_ID,
                        source_version=VERSION,
                        source_ref=f"Annex III({pt})",
                        source_url=URL_AI_ACT,
                        asserted_by=AssertedBy.RULE,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                        evidence=[Evidence(
                            source_id=SOURCE_ID,
                            version=VERSION,
                            locator=f"Annex III({pt})",
                            quote=en_key,
                        )],
                    ),
                ))

    return nodes, edges, {
        "provisions": prov_count,
        "norms": norm_count,
        "prohibited": prohibited_count,
        "sanctions": sanction_count,
        "milestones": milestone_count,
    }


def parse_ai_act(raw_dir: Path, known_concepts: set[str] | None = None) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    base = raw_dir / "ai-act" / VERSION
    en_file = base / "ai_act_2024_1689_en.html"
    fr_file = base / "ai_act_2024_1689_fr.html"
    omni_file = base / "omnibus_2026_1744_en.html"
    target = en_file if en_file.exists() else (fr_file if fr_file.exists() else None)
    if not target:
        return [], [], {"provisions": 0, "norms": 0, "prohibited": 0, "sanctions": 0, "milestones": 0}
    omni_html = omni_file.read_text(encoding="utf-8") if omni_file.exists() else None
    fr_html = fr_file.read_text(encoding="utf-8") if fr_file.exists() else None
    return parse_ai_act_html(
        target.read_text(encoding="utf-8"),
        known_concepts=known_concepts,
        omnibus_html=omni_html,
        fr_html=fr_html,
    )
