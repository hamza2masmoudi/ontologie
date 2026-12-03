"""src/cartographe/ingest/enrich_graph.py — Maturation structurelle du graphe d'ontologie.

Peuple de façon déterministe et strictement conforme au schéma (ontology/schema/edges.yaml, R3, R4)
les relations ontologiques clés encore sous-exploitées :
- SUBCLASS_OF : hiérarchie taxonomique acyclique des 123 concepts pivots (terminologie-v0.1).
- SUPERSEDES & RENAMED_TO : filiation exacte OWASP LLM 2026 -> OWASP LLM 2025.
- SANCTIONED_BY : rattachement des Normes AI Act (Art. 5, 9-17, 22-27, 50, 53, 55) aux Sanctions Art. 99 / 101.
- EXCEPTION_TO : dérogation Art. 6(3) (tâche préparatoire hors profilage) vers les Normes haut risque.
- EVIDENCED_BY : liaison des objectifs de contrôle / mesures vers les 4 EvidenceType (LogAudit, TestReport, Documentation, Certificate).
- CAUSES : liaison des Techniques/Vulnérabilités (ATLAS / OWASP) vers les Dommages (NIST AI 600-1 Harm).

Sortie : ontology/curated/parsed_structural.json (chargé automatiquement par load_into_repo).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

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

# Mapping exact aligné sur les libellés officiels OWASP LLM 2026 -> 2025
OWASP_2026_TO_2025: list[tuple[str, str, bool]] = [
    ("LLM01:2026", "LLM01:2025", False),  # Prompt Injection
    ("LLM02:2026", "LLM02:2025", False),  # Sensitive Information Disclosure
    ("LLM03:2026", "LLM06:2025", True),   # Excessive Agency
    ("LLM04:2026", "LLM03:2025", True),   # Supply Chain
    ("LLM05:2026", "LLM04:2025", True),   # Data and Model Poisoning
    ("LLM06:2026", "LLM10:2025", True),   # Unbounded Consumption
    ("LLM07:2026", "LLM09:2025", True),   # Misinformation
    ("LLM08:2026", "LLM07:2025", True),   # Hidden Context Exposure / System Prompt Leakage
    ("LLM09:2026", "LLM08:2025", True),   # Vector and Embedding Weaknesses
    ("LLM10:2026", "LLM05:2025", True),   # Improper Output Handling
]


def _literal_quote(text: str | None, max_words: int = 12) -> str:
    clean = re.sub(r"\s+", " ", (text or "").replace("\xa0", " ")).strip()
    words = clean.split()[:max_words]
    return " ".join(words) if words else "Reference"


def build_structural_edges(all_nodes: list[NodeBase], existing_edges: list[EdgeBase]) -> list[EdgeBase]:
    """Construit les arêtes structurelles manquantes sans jamais dupliquer une arête existante."""
    nodes_by_id = {n.id: n for n in all_nodes}
    existing_keys = {(e.source_id, e.target_id, e.type.value) for e in existing_edges}
    new_edges: list[EdgeBase] = []

    def _add(edge: EdgeBase) -> None:
        key = (edge.source_id, edge.target_id, edge.type.value)
        if key in existing_keys:
            return
        if edge.source_id not in nodes_by_id or edge.target_id not in nodes_by_id:
            return
        if edge.source_id == edge.target_id:
            return
        existing_keys.add(key)
        new_edges.append(edge)

    spec_prov = Provenance(
        source_id="terminologie-v0.1",
        source_version="0.1",
        source_ref="§4-§6",
        source_url="file://docs/terminologie.md",
        asserted_by=AssertedBy.SPEC,
        confidence=1.0,
        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
    )

    # 1. SUBCLASS_OF — hiérarchie taxonomique acyclique des concepts terminologie-v0.1
    # Deux mécanismes propres : préfixe d'ID `concept:Fam:Kind:Sub -> concept:Fam:Kind` + rattachement explicite Acteur/SystemeIA
    explicit_parents = {
        "concept:SystemeIA:Agent": "concept:SystemeIA:Application",
        "concept:SystemeIA:Application": "concept:SystemeIA:AISystem",
        "concept:SystemeIA:Model": "concept:SystemeIA:Component",
        "concept:Acteur:Fournisseur": "concept:Acteur:Role",
        "concept:Acteur:Deployeur": "concept:Acteur:Role",
        "concept:Acteur:Operateur": "concept:Acteur:Role",
        "concept:Acteur:Mandataire": "concept:Acteur:Role",
        "concept:Acteur:Importateur": "concept:Acteur:Role",
        "concept:Acteur:Distributeur": "concept:Acteur:Role",
        "concept:Acteur:FabricantProduit": "concept:Acteur:Role",
        "concept:Acteur:SourceRisque": "concept:Acteur:Role",
        "concept:Acteur:IdentiteNonHumaine": "concept:Acteur:Entity",
    }
    for nid, node in nodes_by_id.items():
        if not nid.startswith("concept:"):
            continue
        parent_id = explicit_parents.get(nid)
        if not parent_id:
            parts = nid.split(":")
            if len(parts) >= 4:
                candidate = ":".join(parts[:3])
                if candidate in nodes_by_id and candidate != nid:
                    parent_id = candidate
        if parent_id and parent_id in nodes_by_id:
            _add(EdgeBase(
                source_id=nid,
                target_id=parent_id,
                type=EdgeType.SUBCLASS_OF,
                provenance=spec_prov,
            ))

    # 2. SUPERSEDES & RENAMED_TO — filiation officielle OWASP LLM 2026 -> 2025
    for code26, code25, was_renamed in OWASP_2026_TO_2025:
        n26 = f"owasp-llm-2026:2026:{code26}"
        n25 = f"owasp-llm-2025:2025:{code25}"
        if n26 in nodes_by_id and n25 in nodes_by_id:
            prov_owasp = Provenance(
                source_id="owasp-llm-2026",
                source_version="2026",
                source_ref=f"{code26} -> {code25}",
                source_url="https://genai.owasp.org/",
                asserted_by=AssertedBy.SOURCE,
                confidence=1.0,
                review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
            )
            _add(EdgeBase(
                source_id=n26,
                target_id=n25,
                type=EdgeType.SUPERSEDES,
                supersession_type="full",
                provenance=prov_owasp,
            ))
            if was_renamed:
                _add(EdgeBase(
                    source_id=n25,
                    target_id=n26,
                    type=EdgeType.RENAMED_TO,
                    provenance=prov_owasp,
                ))

    # 3. SANCTIONED_BY — Normes AI Act -> Sanctions Art. 99(3), Art. 99(4), Art. 101(2) avec preuve littérale R4
    sanc_99_3 = nodes_by_id.get("ai-act:2024-1689+2026-1744:sanction-99-3")
    sanc_99_4 = nodes_by_id.get("ai-act:2024-1689+2026-1744:sanction-99-4")
    sanc_101_2 = nodes_by_id.get("ai-act:2024-1689+2026-1744:sanction-101-2")
    art_high_risk_and_transp = {9, 10, 11, 12, 13, 14, 15, 16, 17, 22, 23, 24, 25, 26, 27, 50}
    art_gpai = {53, 55}

    for n in all_nodes:
        if n.provenance.source_id != "ai-act" or n.family != Family.ELEMENT or n.kind != "Norm":
            continue
        m = re.search(r"Art\.\s*(\d+)", n.provenance.source_ref or "")
        if not m:
            continue
        art_num = int(m.group(1))
        target_sanc: NodeBase | None = None
        art_ref_lbl = ""
        if art_num == 5 and sanc_99_3:
            target_sanc = sanc_99_3
            art_ref_lbl = "Art. 99(3)"
        elif art_num in art_high_risk_and_transp and sanc_99_4:
            target_sanc = sanc_99_4
            art_ref_lbl = "Art. 99(4)"
        elif art_num in art_gpai and sanc_101_2:
            target_sanc = sanc_101_2
            art_ref_lbl = "Art. 101(2)"
        if target_sanc:
            quote = _literal_quote(target_sanc.text or target_sanc.label_fr, max_words=10)
            _add(EdgeBase(
                source_id=n.id,
                target_id=target_sanc.id,
                type=EdgeType.SANCTIONED_BY,
                article_reference=art_ref_lbl,
                parsed_from_text=True,
                provenance=Provenance(
                    source_id="ai-act",
                    source_version=n.provenance.source_version,
                    source_ref=f"{n.provenance.source_ref} -> {art_ref_lbl}",
                    source_url=n.provenance.source_url,
                    asserted_by=AssertedBy.RULE,
                    confidence=0.95,
                    review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                    evidence=[Evidence(
                        source_id="ai-act",
                        version=n.provenance.source_version,
                        locator=art_ref_lbl,
                        quote=quote,
                    )],
                ),
            ))

    # 4. EXCEPTION_TO — Dérogation Art. 6(3) -> Normes haut risque Annexe III (Art. 9-17, 26-27)
    exc_6_3 = nodes_by_id.get("concept:Pilotage:Exception:Art6_3_ExceptionHautRisque")
    if exc_6_3:
        for n in all_nodes:
            if n.provenance.source_id != "ai-act" or n.family != Family.ELEMENT or n.kind != "Norm":
                continue
            m = re.search(r"Art\.\s*(\d+)", n.provenance.source_ref or "")
            if m and int(m.group(1)) in {8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27}:
                _add(EdgeBase(
                    source_id=exc_6_3.id,
                    target_id=n.id,
                    type=EdgeType.EXCEPTION_TO,
                    exception_condition="Tâche préparatoire étroite ne présentant pas de risque significatif (hors profilage — Art. 6(3))",
                    exception_defeasible=True,
                    provenance=Provenance(
                        source_id="ai-act",
                        source_version=n.provenance.source_version,
                        source_ref=f"Art. 6(3) -> {n.provenance.source_ref}",
                        source_url=n.provenance.source_url,
                        asserted_by=AssertedBy.RULE,
                        confidence=0.9,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                    ),
                ))

    # 5. EVIDENCED_BY — Mesures / Objectifs de contrôle -> 4 types de preuves d'audit
    ev_log = "concept:VoletDefense:EvidenceType:LogAudit"
    ev_test = "concept:VoletDefense:EvidenceType:TestReport"
    ev_doc = "concept:VoletDefense:EvidenceType:Documentation"
    ev_cert = "concept:VoletDefense:EvidenceType:Certificate"

    ev_patterns: list[tuple[str, re.Pattern[str], str]] = [
        (ev_log, re.compile(r"\b(log\w*|audit\w*|monitor\w*|telemetry|siem|au-\d+|si-4|de\.cm|journal)\b", re.I), "demonstrates"),
        (ev_test, re.compile(r"\b(red\s*team|test\w*|evaluat\w*|benchmark|adversarial|penetration|ra-5|sa-11|scan)\b", re.I), "verifies"),
        (ev_doc, re.compile(r"\b(polic\w*|document\w*|govern\w*|notice|inventory|sbom|ai-bom|training|guideline|clause\s+[4567]|gv\.)\b", re.I), "supports"),
        (ev_cert, re.compile(r"\b(certif\w*|attest\w*|accredit\w*|conformity\s+assessment)\b", re.I), "demonstrates"),
    ]
    for n in all_nodes:
        if n.id.startswith("concept:") or n.family != Family.VOLET_DEFENSE or n.kind not in ("ControlObjective", "ControlImplementation"):
            continue
        blob = f"{n.label_fr} {n.label_en or ''} {n.provenance.source_ref or ''}"
        for ev_id, pat, ev_role in ev_patterns:
            if ev_id in nodes_by_id and pat.search(blob):
                _add(EdgeBase(
                    source_id=n.id,
                    target_id=ev_id,
                    type=EdgeType.EVIDENCED_BY,
                    evidence_role=ev_role,
                    provenance=Provenance(
                        source_id=n.provenance.source_id,
                        source_version=n.provenance.source_version,
                        source_ref=n.provenance.source_ref,
                        source_url=n.provenance.source_url,
                        asserted_by=AssertedBy.RULE,
                        confidence=0.82,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                    ),
                ))
                break  # 1 type de preuve principal par contrôle

    # 6. CAUSES — Techniques & Vulnérabilités (ATLAS / OWASP) -> Dommages (NIST AI 600-1 Harm)
    harm_rules: list[tuple[str, re.Pattern[str]]] = [
        ("nist-ai-600-1:2024:risk-data-privacy", re.compile(r"\b(sensitive\s+information|exfiltrat\w*|privacy|pii|membership\s+inference|data\s+leak|hidden\s+context|system\s+prompt\s+leak)\b", re.I)),
        ("nist-ai-600-1:2024:risk-information-security", re.compile(r"\b(prompt\s+injection|excessive\s+agency|tool\s+misuse|goal\s+hijack|privilege|supply\s+chain|poison\w*|evade|evasion|extraction|backdoor|rce|code\s+execution)\b", re.I)),
        ("nist-ai-600-1:2024:risk-confabulation", re.compile(r"\b(misinformation|hallucinat\w*|confabulat\w*)\b", re.I)),
        ("nist-ai-600-1:2024:risk-value-chain-and-component-integration", re.compile(r"\b(supply\s+chain|vector\s+and\s+embedding|third-?party|plugin|mcp)\b", re.I)),
        ("nist-ai-600-1:2024:risk-information-integrity", re.compile(r"\b(deepfake|phishing|spearphishing|poison\w*|improper\s+output)\b", re.I)),
    ]
    for n in all_nodes:
        if n.id.startswith("concept:") or n.family != Family.VOLET_ATTAQUE or n.kind not in ("Technique", "Vulnerability", "Harm"):
            continue
        if n.provenance.source_id == "nist-ai-600-1":
            continue
        blob = f"{n.label_fr} {n.label_en or ''} {(n.definition or '')[:160]}"
        for harm_id, pat in harm_rules:
            if harm_id in nodes_by_id and pat.search(blob):
                _add(EdgeBase(
                    source_id=n.id,
                    target_id=harm_id,
                    type=EdgeType.CAUSES,
                    causal_link="direct",
                    provenance=Provenance(
                        source_id=n.provenance.source_id,
                        source_version=n.provenance.source_version,
                        source_ref=n.provenance.source_ref,
                        source_url=n.provenance.source_url,
                        asserted_by=AssertedBy.RULE,
                        confidence=0.85,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                    ),
                ))

    # 7. MITIGATES — Ponts cyber opérationnels MITRE D3FEND & NIST 800-53 r5 -> Techniques/Vulnérabilités VoletAttaque
    # Jamais vers ProhibitedUse (contrainte NO_MITIGATES_TO_ProhibitedUse).
    _EXCLUDE_FILE_INTEGRITY = re.compile(r"\b(hardware|user\s+execution|prompt\s+construction)\b", re.I)
    _EXCLUDE_OSM = re.compile(r"\b(human-?agent\s+trust|ASI09)\b", re.I)
    cyber_mitigation_rules: list[tuple[str, str, re.Pattern[str], re.Pattern[str] | None]] = [
        # MITRE D3FEND
        ("mitre-d3fend:latest:D3-ITF", "preventive", re.compile(r"\b(prompt\s+injection|denial\s+of\s+ai|unbounded\s+consumption|spamming|chaff|infiltration|public-facing)\b", re.I), None),
        ("mitre-d3fend:latest:D3-NTA", "detective", re.compile(r"\b(exfiltration|inference\s+api|model\s+extraction|cost\s+harvesting|denial\s+of\s+ai|data\s+leak|remote\s+services)\b", re.I), None),
        ("mitre-d3fend:latest:D3-FIM", "detective", re.compile(r"\b(supply\s+chain|poison\w*|manipulate\s+ai\s+model|corrupt\s+ai\s+model|model\s+artifact|rag\s+poison|erode\s+ai\s+model)\b", re.I), _EXCLUDE_FILE_INTEGRITY),
        ("mitre-d3fend:latest:D3-FA", "detective", re.compile(r"\b(supply\s+chain|poison\w*|model\s+artifact|multimodal|obfuscated\s+files)\b", re.I), _EXCLUDE_FILE_INTEGRITY),
        ("mitre-d3fend:latest:D3-DA", "detective", re.compile(r"\b(code\s+execution|command\s+and\s+scripting|escape\s+to\s+host|sandbox\s+evasion|evade\s+ai\s+model|adversarial)\b", re.I), None),
        ("mitre-d3fend:latest:D3-MFA", "preventive", re.compile(r"\b(phishing|impersonation|deepfake|credential|valid\s+accounts|compromise\s+accounts|identity|session\s+cookie)\b", re.I), None),
        ("mitre-d3fend:latest:D3-IAA", "detective", re.compile(r"\b(excessive\s+agency|tool\s+invocation|privilege|impersonation|credential|compromise\s+accounts)\b", re.I), None),
        ("mitre-d3fend:latest:D3-OSM", "detective", re.compile(r"\b(escape\s+to\s+host|command\s+and\s+scripting|code\s+execution|machine\s+compromise|local\s+system)\b", re.I), _EXCLUDE_OSM),
        # NIST 800-53 r5
        ("nist-800-53-r5:rev5:control-AC-6", "preventive", re.compile(r"\b(excessive\s+agency|tool\s+invocation|tool\s+misuse|privilege|full\s+ai\s+model\s+access|data\s+destruction|rag\s+credential)\b", re.I), None),
        ("nist-800-53-r5:rev5:control-AC-2", "preventive", re.compile(r"\b(valid\s+accounts|compromise\s+accounts|credential|create\s+account|identity|impersonation)\b", re.I), None),
        ("nist-800-53-r5:rev5:control-IA-2", "preventive", re.compile(r"\b(phishing|impersonation|deepfake|masquerading|credential|valid\s+accounts)\b", re.I), None),
        ("nist-800-53-r5:rev5:control-SC-7", "preventive", re.compile(r"\b(exfiltration|inference\s+api|exposed\s+ai\s+services|denial\s+of\s+ai|remote\s+services|inter-agent\s+communication)\b", re.I), re.compile(r"\b(acquire\s+public|AML\.T0002)\b", re.I)),
        ("nist-800-53-r5:rev5:control-SI-4", "detective", re.compile(r"\b(exfiltration|evade\s+ai\s+model|adversarial|prompt\s+injection|jailbreak|cost\s+harvesting|extraction|membership\s+inference|cascading\s+failures)\b", re.I), None),
        ("nist-800-53-r5:rev5:control-SI-7", "preventive", re.compile(r"\b(supply\s+chain|poison\w*|model\s+artifact|model\s+integrity|dataset\s+integrity|corrupt\s+ai\s+model|rug\s+pull)\b", re.I), _EXCLUDE_FILE_INTEGRITY),
        ("nist-800-53-r5:rev5:control-AU-6", "detective", re.compile(r"\b(excessive\s+agency|exfiltration|tool\s+invocation|data\s+destruction|hidden\s+context|system\s+prompt)\b", re.I), None),
        ("nist-800-53-r5:rev5:control-RA-5", "detective", re.compile(r"\b(supply\s+chain|misconfigured|publicly\s+exposed|exploit\s+public-facing|code\s+execution|rce)\b", re.I), re.compile(r"\b(search\s+open|AML\.T0001|AML\.T0010\.000)\b", re.I)),
        ("nist-800-53-r5:rev5:control-IR-4", "corrective", re.compile(r"\b(phishing|deepfake|denial\s+of\s+ai|data\s+destruction|exfiltration|supply\s+chain|cascading\s+failures)\b", re.I), re.compile(r"\bAML\.T0010\.000\b", re.I)),
    ]
    for n in all_nodes:
        if n.id.startswith("concept:") or n.family != Family.VOLET_ATTAQUE or n.kind not in ("Technique", "Vulnerability", "Harm"):
            continue
        if n.provenance.source_id == "nist-ai-600-1":
            continue
        blob = f"{n.label_fr} {n.label_en or ''} {(n.definition or '')[:140]}"
        for ctrl_id, mtype, pat, excl_pat in cyber_mitigation_rules:
            ctrl_node = nodes_by_id.get(ctrl_id)
            if ctrl_node and pat.search(blob) and not (excl_pat and excl_pat.search(blob)):
                _add(EdgeBase(
                    source_id=ctrl_id,
                    target_id=n.id,
                    type=EdgeType.MITIGATES,
                    mitigation_type=mtype,
                    effectiveness="medium",
                    provenance=Provenance(
                        source_id=ctrl_node.provenance.source_id,
                        source_version=ctrl_node.provenance.source_version,
                        source_ref=f"{ctrl_node.provenance.source_ref} -> {n.provenance.source_ref}",
                        source_url=ctrl_node.provenance.source_url,
                        asserted_by=AssertedBy.RULE,
                        confidence=0.82,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                    ),
                ))

    # 8. TARGETS — Ciblage fin des Techniques/Vulnérabilités (ATLAS / OWASP) vers les Composants SystemeIA
    _EXCLUDE_MEM = re.compile(r"\b(os\s+credential\s+dumping|AML\.T0090)\b", re.I)
    _EXCLUDE_MCP = re.compile(r"\b(supply\s+chain|LLM04:2026)\b", re.I)
    target_component_rules: list[tuple[str, re.Pattern[str], re.Pattern[str] | None]] = [
        ("concept:SystemeIA:Component:IndexVectoriel", re.compile(r"\b(vector|embedding|rag\s+poison|rag-indexed|false\s+rag|rag\s+credential)\b", re.I), None),
        ("concept:SystemeIA:Component:CorpusRecuperation", re.compile(r"\b(rag|retrieval\s+content|knowledge\s+base|false\s+rag)\b", re.I), None),
        ("concept:SystemeIA:Component:ServeurMCP", re.compile(r"\b(mcp|tool\s+poisoning|agent\s+tool|excessive\s+agency|tool\s+misuse)\b", re.I), _EXCLUDE_MCP),
        ("concept:SystemeIA:Component:OutilAPI", re.compile(r"\b(tool\s+invocation|tool\s+misuse|excessive\s+agency|function\s+calling|plugin|agent\s+tool)\b", re.I), None),
        ("concept:SystemeIA:Component:MemoirePersistante", re.compile(r"\b(agent\s+memory|conversation\s+context|context\s+poisoning|chat\s+history|hidden\s+context|learning\s+environment|ASI06)\b", re.I), _EXCLUDE_MEM),
        ("concept:SystemeIA:Component:PipelineMLOps", re.compile(r"\b(supply\s+chain|artifact\s+processing|artifact\s+repository|rug\s+pull|reputation\s+inflation)\b", re.I), None),
        ("concept:SystemeIA:Component:DonneesEntrainement", re.compile(r"\b(training\s+data|dataset\s+integrity|membership\s+inference|model\s+inversion|data\s+and\s+model\s+poison)\b", re.I), None),
        ("concept:SystemeIA:Component:ArtefactModele", re.compile(r"\b(model\s+artifact|full\s+ai\s+model\s+access|manipulate\s+ai\s+model|corrupt\s+ai\s+model|model\s+internals|weights)\b", re.I), None),
        ("concept:SystemeIA:Component:InfrastructureInference", re.compile(r"\b(inference\s+api|denial\s+of\s+ai|cost\s+harvesting|unbounded\s+consumption|model\s+extraction|misconfigured|exposed\s+ai\s+services)\b", re.I), None),
        ("concept:SystemeIA:Component:EntreeInference", re.compile(r"\b(prompt\s+injection|jailbreak|adversarial\s+data|evade\s+ai\s+model|multimodal\s+inputs|cloaking|obfuscation)\b", re.I), None),
        ("concept:SystemeIA:Component:InterfaceUtilisateur", re.compile(r"\b(web\s+interface|user\s+interface|response\s+rendering|improper\s+output|assistant\s+links|clickbait)\b", re.I), None),
    ]
    for n in all_nodes:
        if n.id.startswith("concept:") or n.family != Family.VOLET_ATTAQUE or n.kind not in ("Technique", "Vulnerability", "Harm"):
            continue
        if n.provenance.source_id == "nist-ai-600-1":
            continue
        blob = f"{n.label_fr} {n.label_en or ''} {(n.definition or '')[:120]}"
        for comp_id, pat, excl_pat in target_component_rules:
            if comp_id in nodes_by_id and pat.search(blob) and not (excl_pat and excl_pat.search(blob)):
                _add(EdgeBase(
                    source_id=n.id,
                    target_id=comp_id,
                    type=EdgeType.TARGETS,
                    targeting_method="inferred_from_platform",
                    provenance=Provenance(
                        source_id=n.provenance.source_id,
                        source_version=n.provenance.source_version,
                        source_ref=n.provenance.source_ref,
                        source_url=n.provenance.source_url,
                        asserted_by=AssertedBy.RULE,
                        confidence=0.84,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                    ),
                ))

    # 9. APPLIES_TO — Relier nist-cyber-ai-profile (109 nœuds Guidance/Method) aux concepts SystemeIA / Pilotage
    nist_cyber_targets: list[tuple[str, re.Pattern[str]]] = [
        ("concept:SystemeIA:Component:InfrastructureInference", re.compile(r"\b(api|inference|deploy|cloud|service|availability|resilience|protect)\b", re.I)),
        ("concept:SystemeIA:Component:PipelineMLOps", re.compile(r"\b(supply\s+chain|model|training|data|integrity|artifact|develop|lifecycle)\b", re.I)),
        ("concept:SystemeIA:Component:OutilAPI", re.compile(r"\b(agent|tool|access|identity|privilege|detect|respond|recover|monitor)\b", re.I)),
        ("concept:SystemeIA:AISystem:SystemeIA", re.compile(r".", re.I)),
    ]
    for n in all_nodes:
        if n.provenance.source_id != "nist-cyber-ai-profile":
            continue
        blob = f"{n.label_fr} {n.label_en or ''} {(n.definition or '')[:180]}"
        for tgt_id, pat in nist_cyber_targets:
            if tgt_id in nodes_by_id and pat.search(blob):
                _add(EdgeBase(
                    source_id=n.id,
                    target_id=tgt_id,
                    type=EdgeType.APPLIES_TO,
                    applicability_level="direct",
                    provenance=Provenance(
                        source_id=n.provenance.source_id,
                        source_version=n.provenance.source_version,
                        source_ref=n.provenance.source_ref,
                        source_url=n.provenance.source_url,
                        asserted_by=AssertedBy.RULE,
                        confidence=0.82,
                        review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                    ),
                ))
                break

    return new_edges


def run_structural_enrichment(curated_dir: Path | None = None) -> dict[str, int]:
    """Lit tous les parsed_*.json + concepts, génère parsed_structural.json et retourne les comptages."""
    from cartographe.ingest.loader import load_concept_nodes_and_edges

    cdir = curated_dir or (settings.ontology_path / "curated")
    all_nodes, existing_edges = load_concept_nodes_and_edges()
    seen_ids = {n.id for n in all_nodes}

    for jf in sorted(cdir.glob("parsed_*.json")):
        if jf.name == "parsed_structural.json":
            continue
        d = json.loads(jf.read_text(encoding="utf-8"))
        for n in d.get("nodes", []):
            nb = NodeBase.model_validate(n)
            if nb.id not in seen_ids:
                seen_ids.add(nb.id)
                all_nodes.append(nb)
        for e in d.get("edges", []):
            existing_edges.append(EdgeBase.model_validate(e))

    new_edges = build_structural_edges(all_nodes, existing_edges)
    counts: dict[str, int] = {}
    for e in new_edges:
        counts[e.type.value] = counts.get(e.type.value, 0) + 1

    out_file = cdir / "parsed_structural.json"
    payload = {
        "source_id": "structural-enrichment",
        "counts": counts,
        "nodes": [],
        "edges": [e.model_dump(mode="json") for e in new_edges],
    }
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return counts


if __name__ == "__main__":
    res = run_structural_enrichment()
    print("Enrichissement structurel terminé :", res)
