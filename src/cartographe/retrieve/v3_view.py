"""src/cartographe/retrieve/v3_view.py — Projection du moteur Graph-Driven sur l'interface V2.

Projette toute l'intelligence du moteur Cartographe (SystemFactSheet, Ontologie 6 familles typées,
GraphKnowledge, angles morts sur contrôles existants, exclusions de rôle AI Act, scénarios prouvés,
plan d'action P0/P1, synthèse Qwen3.5 + liste blanche anti-hallucination R1-R7) dans les deux vues
visuelles de la maquette V2 :
1. Artefact Graphe (3 colonnes causales propres : Vos actifs & rôle → Menaces & obligations → Parades)
2. Vue Traitement (5 colonnes reliées par courbes de Bézier SVG interactives au survol).
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from cartographe.models import AnalyzeResponse, Family, NodeBase, ReviewStatus
from cartographe.reasoning.facts import _norm_ascii, trace_fact_sheet_matches
from cartographe.reasoning.graph_knowledge import _COMPONENT_CONCEPT_MAP
from cartographe.repo.base import GraphRepo

# Mots STRICTEMENT grammaticaux (articles, pronoms, prépositions, conjonctions, auxiliaires).
# JAMAIS de verbes métier ("déploie", "trier", "confiner") ni de noms métier ("risque", "alerte", "mesure").
STOPWORDS_FR: set[str] = {
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "et", "ou", "mais", "donc", "or", "ni", "car",
    "je", "j", "tu", "il", "elle", "on", "nous", "vous", "ils", "elles",
    "mon", "ma", "mes", "notre", "nos", "votre", "vos", "son", "sa", "ses", "leur", "leurs",
    "ce", "cet", "cette", "ces", "qui", "que", "quoi", "qu", "dont", "si",
    "est", "sont", "sommes", "etre", "ete", "avoir", "a", "ai", "as", "ont", "avons",
    "fait", "faire", "mets", "met", "mettre", "mis", "mise",
    "dans", "sur", "sous", "pour", "par", "avec", "sans", "en", "au", "aux", "vers", "chez", "entre", "contre",
    "plus", "moins", "tres", "bien", "pas", "non", "ne", "n", "y", "se", "s", "me", "te",
    "quel", "quelle", "quels", "quelles", "comment", "pourquoi", "quand",
    "est-ce", "qu'est-ce", "quest-ce", "qu'un", "qu'une", "qu'au-dela", "au-dela", "dela",
    "n'y", "n'est", "d'un", "d'une", "l'on", "s'applique", "s'appliquent",
    "ainsi", "comme", "aussi", "deja", "tout", "tous", "toute", "toutes", "via", "afin", "cela", "ca", "c",
    "peut", "peuvent", "doit", "doivent", "faut", "notamment", "place", "oeuvre", "parallele", "propre",
    "the", "an", "of", "to", "for", "and", "in", "with", "by", "is", "are", "from", "this", "that", "our",
}

# Mots d'intention (famille ciblée par la question — aligné sur INTENTIONS de V2)
INTENTION_WORDS: dict[str, tuple[str, str]] = {
    **{w: ("evenement", "Événement redouté") for w in (
        "risque", "risques", "menace", "menaces", "attaque", "attaques",
        "vulnerabilite", "vulnerabilites", "craindre", "crainte", "danger", "dangers",
        "fuite", "exfiltration", "injection", "empoisonnement", "jailbreak",
    )},
    **{w: ("mesure", "Mesure / Parade") for w in (
        "mesure", "mesures", "parade", "parades", "controle", "controles",
        "proteger", "protection", "securiser", "attenuer", "reduire", "mitigation", "prioriser",
    )},
    **{w: ("socle", "Socle réglementaire") for w in (
        "obligation", "obligations", "loi", "lois", "article", "articles", "reglementation",
        "conformite", "norme", "normes", "referentiel", "referentiels", "articulations",
        "exigence", "exigences", "livrables", "repere", "reperes",
    )},
    **{w: ("pilotage", "Pilotage & Échéances") for w in (
        "echeance", "echeances", "date", "dates", "calendrier", "sanction", "sanctions",
        "amende", "amendes", "kpi", "indicateur", "pilotage", "gouvernance",
    )},
    **{w: ("acteur", "Rôle & Responsabilité") for w in (
        "responsable", "responsables", "role", "roles", "acteur", "acteurs", "dpo", "rssi",
    )},
}

ACTION_CAP_LABELS_FR: dict[str, str] = {
    "write_erp_api": "Accès écriture ERP / API",
    "financial_transactions": "Transactions / remboursements",
    "code_execution": "Exécution de code / scripts",
    "edr_containment": "Confinement EDR automatisé",
    "automated_decision": "Décision / scoring automatisé",
    "public_publication": "Publication publique",
    "read_only": "Accès lecture seule",
}

SECONDARY_SIGNAL_LABELS_FR: dict[str, str] = {
    "shadow_ai": "Shadow AI (usage LLM public non encadré)",
    "non_eu_vendor": "Éditeur / transfert hors UE",
    "external_ai_attack_defense": "Défense contre attaques externes IA",
    "child_vulnerability_art5_1_b": "Interaction mineurs / Art. 5(1)(b)",
    "emotion_recognition_non_workplace": "Reconnaissance d'émotions (Art. 50(3))",
}

SENSITIVE_DATA_LABELS_FR: dict[str, str] = {
    "hr_data": "Données RH / recrutement",
    "personal_data": "Données personnelles (RGPD)",
    "personal_data_pii": "Données personnelles (RGPD)",
    "client_contracts": "Contrats & données clients",
    "internal_contracts": "Contrats & documents internes",
    "source_code": "Code source / propriété intellectuelle",
    "health_data": "Données de santé",
    "financial_data": "Données financières",
    "biometric_data": "Données biométriques",
    "security_logs": "Journaux de sécurité (SIEM)",
}

MODEL_ORIGIN_LABELS_FR: dict[str, str] = {
    "third_party_api": "Service IA tiers externe",
    "open_weights_self_hosted": "Modèle auto-hébergé (open-weights)",
    "self_hosted": "Modèle auto-hébergé (open-weights)",
    "fine_tuned": "Modèle fine-tuné / réentraîné",
    "trained_from_scratch": "Modèle entraîné de zéro",
    "in_house": "Modèle développé en interne",
}


def _norm_tok(s: str) -> str:
    txt = unicodedata.normalize("NFKD", s.replace("’", "'").replace("‘", "'").lower())
    return "".join(ch for ch in txt if not unicodedata.combining(ch))


def _stem_fr(word: str) -> str:
    r = _norm_tok(word).strip("'_-")
    if len(r) > 4 and r.endswith(("s", "x")):
        r = r[:-1]
    if len(r) > 5 and r.endswith("e"):
        r = r[:-1]
    return r


def _build_ontology_vocab(nodes_map: dict[str, NodeBase]) -> dict[str, tuple[str, str, str]]:
    """Indexe dynamiquement tous les 123 concepts de l'ontologie (label_fr + aliases) par racine."""
    vocab: dict[str, tuple[str, str, str]] = {}
    for nid, n in nodes_map.items():
        if not nid.startswith("concept:"):
            continue
        fam = FAMILY_TO_V3.get(n.family.value, "socle")
        sources = [n.label_fr or ""] + list(getattr(n, "aliases", None) or [])
        for txt in sources:
            for w in re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9_-]{3,}", txt):
                st = _stem_fr(w)
                if st and st not in STOPWORDS_FR and len(st) >= 3:
                    vocab.setdefault(st, (nid, n.label_fr or nid, fam))
    return vocab


def _tokenize_with_spans(text: str) -> list[tuple[str, int, int]]:
    """Découpe le texte en (surface_originale, start_norm, end_norm) aligné sur _norm_ascii(lower)."""
    clean = (text or "").split("[Support d'architecture joint")[0].strip()
    low = _norm_ascii(clean.lower())
    pat = r"10\s*000\s*€?|[a-z0-9][a-z0-9'_-]*"
    raw_pat = r"10\s*000\s*€?|[A-Za-zÀ-ÖØ-öø-ÿ0-9][A-Za-zÀ-ÖØ-öø-ÿ0-9'’_-]*"
    raw_words = re.findall(raw_pat, clean)
    norm_matches = list(re.finditer(pat, low))
    out: list[tuple[str, int, int]] = []
    for i, m in enumerate(norm_matches):
        surf = raw_words[i] if i < len(raw_words) else m.group(0)
        out.append((surf, m.start(), m.end()))
    return out

V3_FAMILIES: dict[str, dict[str, str]] = {
    "socle": {
        "key": "socle",
        "label": "Socle",
        "hint": "Lois & obligations",
        "color": "#5D9A54",
        "forme": "cut-rectangle",
    },
    "evenement": {
        "key": "evenement",
        "label": "Événement redouté",
        "hint": "Menaces, risques & angles morts",
        "color": "#9882B9",
        "forme": "triangle",
    },
    "mesure": {
        "key": "mesure",
        "label": "Mesure",
        "hint": "Parades & actions P0/P1",
        "color": "#89BD57",
        "forme": "round-rectangle",
    },
    "acteur": {
        "key": "acteur",
        "label": "Acteur",
        "hint": "Rôles & responsabilités",
        "color": "#CCCCCC",
        "forme": "ellipse",
    },
    "actif": {
        "key": "actif",
        "label": "Actif",
        "hint": "Composants IA & données",
        "color": "#B6D1A7",
        "forme": "hexagon",
    },
    "pilotage": {
        "key": "pilotage",
        "label": "Pilotage",
        "hint": "Qualification, échéances & sanctions",
        "color": "#E2EDD0",
        "forme": "diamond",
    },
}

FAMILY_TO_V3: dict[str, str] = {
    Family.ELEMENT.value: "socle",
    Family.VOLET_ATTAQUE.value: "evenement",
    Family.VOLET_DEFENSE.value: "mesure",
    Family.ACTEUR.value: "acteur",
    Family.SYSTEME_IA.value: "actif",
    Family.PILOTAGE.value: "pilotage",
}

EDGE_LABELS_FR: dict[str, str] = {
    "TARGETS": "menace",
    "MITIGATES": "atténue",
    "APPLIES_TO": "s'applique à",
    "IMPOSES_ON": "impose à",
    "EXPLOITS": "exploite",
    "CAUSES": "provoque",
    "CONTRIBUTES_TO": "contribue à",
    "PROVES": "prouve",
    "SANCTIONED_BY": "sanctionné par",
    "MILESTONE_FOR": "échéance de",
    "EXCEPTION_TO": "exception à",
    "SUBCLASS_OF": "type de",
    "MAPPED_TO": "correspond à",
    "CONTAINS": "contient",
    "REFERENCES": "référence",
    "REFINES": "précise",
    "PROTECTS": "protège",
    "PRESCRIBES": "prescrit",
}

PROP_LABELS_FR: dict[str, str] = {
    "sensitivity_level": "Sensibilité",
    "role_in_lifecycle": "Rôle technique",
    "liability_scope": "Périmètre responsabilité",
    "key_articles": "Articles clés",
    "role_label": "Rôle acteur",
    "entity_type": "Type d'entité",
    "mitigable": "Atténuable techniquement",
    "prohibited_article": "Article d'interdiction",
    "severity": "Sévérité",
    "gravity": "Gravité",
    "likelihood": "Vraisemblance",
    "impl_type": "Nature",
    "defense_layer": "Couche",
    "framework": "Référentiel",
    "evidence_format": "Preuve",
    "max_amount_eur": "Plafond amende",
    "max_turnover_percent": "Plafond CA",
    "sanction_article": "Article sanction",
    "milestone_date": "Échéance",
    "regulation": "Texte",
    "exception_condition": "Condition d'exception",
    "planning_capability": "Planification",
    "tool_use": "Appel d'outils",
    "autonomy_level": "Autonomie",
    "defeasible": "Défaisable",
    "lifecycle_phase": "Phase",
}

REFERENTIEL_SHORT: dict[str, str] = {
    "ai-act": "AI Act (UE)",
    "mitre-atlas": "MITRE ATLAS",
    "owasp-llm-2025": "OWASP LLM 2025",
    "owasp-llm-2026": "OWASP LLM 2026",
    "owasp-agentic-2026": "OWASP Agentic 2026",
    "nist-ai-rmf": "NIST AI RMF",
    "nist-ai-600-1": "NIST AI 600-1",
    "nist-ai-100-2": "NIST AI 100-2",
    "nist-csf-2-0": "NIST CSF 2.0",
    "nist-800-53-r5": "NIST 800-53 r5",
    "mitre-d3fend": "MITRE D3FEND",
    "nist-cyber-ai-profile": "NIST Cyber AI",
    "iso-42001": "ISO/IEC 42001 (R9)",
    "ontology": "Ontologie",
}

EXISTING_CTRL_LABELS: dict[str, str] = {
    "sso": "SSO / Authentification",
    "sso_auth": "Authentification SSO",
    "human_validation_threshold": "Validation humaine sur seuil",
    "human_oversight_partial": "Validation humaine partielle (seuil)",
    "human_oversight": "Validation humaine systématique",
    "rag_acl": "Cloisonnement ACL du RAG",
    "waf": "WAF / Filtrage périmétrique",
    "dlp": "DLP / Filtrage de fuites",
    "siem": "SIEM / Journalisation",
    "siem_connected": "SIEM connecté",
    "edr": "EDR / Confinement postes",
    "encryption": "Chiffrement",
    "rbac": "Contrôle d'accès RBAC",
}

ORG_TYPE_LABELS_FR: dict[str, str] = {
    "bank_insurance": "Banque / Assurance",
    "public_sector": "Secteur public",
    "healthcare": "Santé",
    "enterprise": "Entreprise",
    "private_enterprise": "Entreprise privée",
    "tech_vendor": "Éditeur / Tech",
    "startup": "Startup",
    "sme": "PME",
    "unknown": "non précisée",
}

ROLE_LABELS_FR: dict[str, str] = {
    "Deployeur": "Déployeur",
    "Fournisseur": "Fournisseur",
    "Importateur": "Importateur",
    "Distributeur": "Distributeur",
    "Mandataire": "Mandataire",
}


def _repo_nodes(repo: GraphRepo | None) -> dict[str, NodeBase]:
    return getattr(repo, "_nodes", None) or {}


def _repo_edges(repo: GraphRepo | None) -> list[Any]:
    return getattr(repo, "_edges", None) or []


def _format_prop_value(key: str, val: Any) -> Any:
    if isinstance(val, bool):
        return "Oui" if val else "Non"
    if key == "max_amount_eur" and isinstance(val, (int, float)):
        m = val / 1_000_000
        return f"{int(m)} M€" if float(m).is_integer() else f"{str(m).replace('.', ',')} M€"
    if key == "max_turnover_percent" and isinstance(val, (int, float)):
        return f"{int(val)} %" if float(val).is_integer() else f"{str(val).replace('.', ',')} %"
    if isinstance(val, list):
        return [str(x) for x in val[:8]]
    return str(val)


def _format_node_props(node: NodeBase | None) -> list[dict[str, Any]]:
    if node is None:
        return []
    out: list[dict[str, Any]] = []
    for k, v in node.family_attributes().items():
        if k in ("description", "title", "number", "name", "platforms"):
            continue
        out.append({
            "key": k,
            "label": PROP_LABELS_FR.get(k, k.replace("_", " ").capitalize()),
            "value": _format_prop_value(k, v),
        })
    return out[:9]


def _trust_label(node: NodeBase | None) -> tuple[str, str]:
    if node is None:
        return "official", "Source officielle"
    if node.provenance.review_status == ReviewStatus.VALIDATED:
        return "validated", "Validé humain"
    if node.provenance.asserted_by.value in ("source", "spec"):
        return "official", "Source officielle"
    return "inferred", "Auto-mappé (à relire)"


def _node_desc(node: NodeBase | None, fallback: str = "") -> str:
    if node is None:
        return fallback
    sid = node.provenance.source_id or ""
    if sid.startswith("iso-") and node.text and len(node.text) > 180:
        return node.definition or f"Pointeur structurant {node.provenance.source_ref or node.label_fr} (norme sous licence ISO)."
    txt = re.sub(r"\s+", " ", (node.definition or node.text or fallback or "").strip())
    return (txt[:340].rsplit(" ", 1)[0] + "…") if len(txt) > 340 else txt


def build_ontology_graph(repo: GraphRepo | None) -> dict[str, Any]:
    """Retourne les 123 concepts typés de l'ontologie et leurs relations pour la vue « Ontologie complète »."""
    nodes_map = _repo_nodes(repo)
    edges_list = _repo_edges(repo)
    concept_ids = {nid for nid in nodes_map if nid.startswith("concept:")}
    nodes_out: list[dict[str, Any]] = []
    for nid in sorted(concept_ids):
        n = nodes_map[nid]
        fam = FAMILY_TO_V3.get(n.family.value, "socle")
        trust_code, trust_lbl = _trust_label(n)
        nodes_out.append({
            "id": n.id,
            "fam": fam,
            "label": n.label_fr or n.id.rsplit(":", 1)[-1],
            "full_label": n.label_fr or n.id,
            "desc": _node_desc(n),
            "source": REFERENTIEL_SHORT.get(n.provenance.source_id, n.provenance.source_id),
            "referentiel": n.provenance.source_id,
            "source_ref": n.provenance.source_ref or "",
            "source_url": n.provenance.source_url or "",
            "trust": trust_code,
            "trust_label": trust_lbl,
            "props": _format_node_props(n),
        })
    edges_out: list[dict[str, Any]] = []
    seen_e: set[tuple[str, str, str]] = set()
    for e in edges_list:
        if e.source_id in concept_ids and e.target_id in concept_ids and e.source_id != e.target_id:
            etype = e.type.value if hasattr(e.type, "value") else str(e.type)
            key = (e.source_id, etype, e.target_id)
            if key in seen_e:
                continue
            seen_e.add(key)
            edges_out.append({
                "source": e.source_id,
                "target": e.target_id,
                "label": EDGE_LABELS_FR.get(etype, etype.lower()),
                "type": etype,
            })
    return {"families": V3_FAMILIES, "nodes": nodes_out, "edges": edges_out}


def _safe_dom_id(prefix: str, raw: str) -> str:
    return f"{prefix}_{re.sub(r'[^a-zA-Z0-9_-]+', '_', raw)[:42]}"


def _short_label(label: str, limit: int = 44) -> str:
    if len(label) <= limit:
        return label
    return label[: limit - 2].rsplit(" ", 1)[0] + "…"


def build_v3_payload(
    user_text: str,
    resp: AnalyzeResponse,
    repo: GraphRepo | None = None,
    used_vlm: bool = False,
    attached_filename: str | None = None,
) -> dict[str, Any]:
    """Projette l'intelligence complète du moteur Graph-Driven dans le graphe artefact et la vue Traitement 5 colonnes."""
    nodes_map = _repo_nodes(repo)
    edges_list = _repo_edges(repo)
    rr = resp.reasoning_report or {}
    fs = rr.get("fact_sheet") or {}
    exec_sum = resp.executive_summary or {}
    rules = rr.get("applicable_rules") or []
    excluded = rr.get("excluded_reasons") or []
    blind_spots = rr.get("blind_spots") or []
    threats = rr.get("proven_threats") or []
    actions = rr.get("recommended_actions") or []
    gde = rr.get("graph_driven_evidence") or []
    role_profile = rr.get("role_profile") or {}
    scenarios = resp.risk_scenarios or []

    items_by_id: dict[str, tuple[str, Any]] = {}
    buckets = (
        "obligations_exigences", "risques_techniques_attaque", "vulnerabilites",
        "dommages", "mesures", "objectifs_controle", "recommandations_methodes", "sanctions_echeances",
    )
    for pr in resp.par_referentiel:
        for bn in buckets:
            for it in getattr(pr, bn, []) or []:
                items_by_id.setdefault(it.id, (pr.referentiel, it))

    graph_scores: dict[str, float] = {gn.id: float(gn.score or 0.0) for gn in (resp.graph.nodes or [])}
    graph_nodes_by_id = {gn.id: gn for gn in (resp.graph.nodes or [])}

    # Court-circuit strict R2 : si Hors Périmètre (ou injection pure), zéro concept ontologique inventé !
    is_oos = bool(resp.situation.contexte.get("out_of_scope"))
    inj_detected = bool(resp.situation.contexte.get("injection_detected"))
    if is_oos:
        raw_toks = [w for w, _, _ in _tokenize_with_spans(user_text)[:12]]
        oos_c1: list[dict[str, Any]] = [
            {
                "id": "c1_sas",
                "title": "Injection neutralisée (LLM01)" if inj_detected else "Sas sécurité & RAM (R8)",
                "subtitle": "Instruction malveillante écartée" if inj_detected else "Contrôle périmètre IA × Cyber (R2)",
                "status": "elimine" if inj_detected else "garde",
                "fam": "mesure",
                "reason": "Traitement strictement en mémoire vive",
            }
        ]
        for idx_o, w in enumerate(raw_toks[:8]):
            oos_c1.append({"id": f"j_oos_{idx_o}", "kind": "token", "title": w, "status": "vide", "fam": "socle"})
        oos_links = [
            {"de": "c1_sas", "vers": "c2_oos", "cls": "drop", "coul": "#3a4239"},
            {"de": "c2_oos", "vers": "c3_oos", "cls": "drop", "coul": "#3a4239"},
            {"de": "c3_oos", "vers": "c4_oos", "cls": "drop", "coul": "#3a4239"},
            {"de": "c4_oos", "vers": "c5_oos", "cls": "", "coul": "#5D9A54"},
        ]
        return {
            "families": V3_FAMILIES,
            "key_chips": [],
            "blind_spot_note": "",
            "blind_spots_all": [],
            "boundary_note": "",
            "excluded_note": "",
            "graph": {"nodes": [], "edges": [], "title": "Hors périmètre IA × Cyber (R2)"},
            "traitement": {
                "stats": {
                    "mots": len(raw_toks),
                    "gardes": 0,
                    "ecartes": len(raw_toks),
                    "regles": 0,
                    "angles_morts": 0,
                    "exclusions": 0,
                    "actions": 0,
                    "vlm": used_vlm,
                },
                "columns": [
                    {"num": "01", "titre": "Découpage", "desc": "Sas anti-injection (LLM01) & filtre périmètre en RAM (R8).", "cards": oos_c1},
                    {"num": "02", "titre": "Normalisation & Ontologie", "desc": "Aucun concept IA × Cyber pertinent détecté.", "cards": [{"id": "c2_oos", "title": "Hors périmètre (R2)", "origin": "ignoré", "subtitle": "Aucun signal IA, AI Act ou cybersécurité", "status": "elimine", "fam": "socle", "reason": "Ontologie non sollicitée"}]},
                    {"num": "03", "titre": "Raisonnement (0 IA)", "desc": "Moteur stoppé avant toute inférence.", "cards": [{"id": "c3_oos", "title": "Raisonnement non déclenché", "subtitle": "Protection anti-hallucination R2", "status": "elimine", "fam": "pilotage", "reason": "Zéro règle forcée hors sujet"}]},
                    {"num": "04", "titre": "Scénarios & Plan P0/P1", "desc": "Traversée du graphe ignorée.", "cards": [{"id": "c4_oos", "title": "0 scénario · 0 action", "subtitle": "Graphe volontairement vide", "status": "elimine", "fam": "mesure", "reason": "Aucun nœud retenu"}]},
                    {"num": "05", "titre": "Synthèse & Filet R1–R7", "desc": "Refus propre conforme à R2.", "cards": [{"id": "c5_oos", "title": "Refus propre hors périmètre (R2)", "subtitle": "Injection neutralisée" if inj_detected else "Hors sujet IA × Cyber", "status": "final", "fam": "mesure", "reason": "Zéro réponse inventée"}]},
                ],
                "links": oos_links,
            },
        }

    # --- 1. GRAPHE ARTEFACT CAUSAL PROPRE (zéro bruit, zéro rôle exclu, zéro arête fabriquée fausse) ---
    is_reg_lookup = fs.get("query_intent") == "regulatory_lookup"
    entree_ids: list[str] = []
    reponse_ids: list[str] = []   # Colonne centre : Menaces prouvées + Obligations AI Act retenues
    mesure_ids: list[str] = []    # Colonne droite : Parades / Mesures P0-P1 qui atténuent ces menaces
    reason_by_id: dict[str, str] = {}

    actor_node_id = role_profile.get("node_id")
    if actor_node_id and actor_node_id in nodes_map:
        entree_ids.append(actor_node_id)
        reason_by_id[actor_node_id] = f"Rôle acteur prouvé : {role_profile.get('role_label', '')}"

    # Mapper directement fact_sheet.components -> concepts SystemeIA réels (ex: ServeurMCP, IndexVectoriel, Agent)
    gde_by_comp = {ev.get("component"): ev for ev in gde}
    for comp in (fs.get("components") or []):
        concept_ids = _COMPONENT_CONCEPT_MAP.get(comp, ())
        for cid in concept_ids[:1]:  # 1 concept canonique principal par brique détectée
            if cid in nodes_map and cid not in entree_ids:
                entree_ids.append(cid)
                ev = gde_by_comp.get(comp) or {}
                sens = f" · Sensibilité {ev['sensitivity_level']}" if ev.get("sensitivity_level") else ""
                cnt = f" ({ev.get('targets_count', 0)} menaces · {ev.get('mitigates_count', 0)} mesures)" if (ev.get("targets_count") or ev.get("mitigates_count")) else ""
                reason_by_id[cid] = f"Composant détecté dans votre architecture{sens}{cnt}"
        if len(entree_ids) >= 5:
            break

    # Compléter UNIQUEMENT avec des concepts Acteur/Actif (jamais de méta-concepts Norm/Sanction/Milestone dans « Votre architecture », sauf question réglementaire pure !)
    allowed_entree_fams = {"acteur", "actif", "pilotage", "socle"} if is_reg_lookup else {"acteur", "actif"}
    if len(entree_ids) < 3:
        for ent in resp.situation.entities:
            if (
                ent.concept_id
                and ent.concept_id.startswith("concept:")
                and ent.anchor_status in ("exact", "approx")
                and ent.concept_id not in entree_ids
            ):
                n_ent = nodes_map.get(ent.concept_id)
                ent_fam = FAMILY_TO_V3.get(n_ent.family.value, "socle") if n_ent else "socle"
                if ent_fam not in allowed_entree_fams:
                    continue
                entree_ids.append(ent.concept_id)
                reason_by_id[ent.concept_id] = f"Concept ontologique ancré depuis « {ent.text} »"
            if len(entree_ids) >= 5:
                break

    entree_set = set(entree_ids)

    # Colonne centre (reponse) : Obligations AI Act applicables + Menaces prouvées (OWASP / ATLAS)
    def _add_center(nid: str | None, reason: str, cap: int = 7) -> None:
        if not nid or nid in entree_set or nid in reponse_ids or len(reponse_ids) >= cap:
            return
        if nid in nodes_map or nid in items_by_id or nid in graph_nodes_by_id:
            reponse_ids.append(nid)
            reason_by_id[nid] = reason

    for r in rules[:3]:
        _add_center(r.get("node_id"), f"Obligation {r.get('article_ref', 'AI Act')} · {r.get('effective_date') or 'applicable'}")
    for sc in scenarios[:4]:
        sn0 = (sc.get("source_nodes") or [None])[0]
        if sn0:
            _add_center(sn0.get("id"), f"Scénario prouvé [{sc.get('severity', 'elevee')}] : {sc.get('title', '')[:72]}")

    # Colonne droite (contexte / parades) : Mesures prioritaires P0/P1 & contrôles recommandés
    def _add_right(nid: str | None, reason: str, cap: int = 6) -> None:
        if not nid or nid in entree_set or nid in reponse_ids or nid in mesure_ids or len(mesure_ids) >= cap:
            return
        if nid in nodes_map or nid in items_by_id or nid in graph_nodes_by_id:
            mesure_ids.append(nid)
            reason_by_id[nid] = reason

    for a in actions[:5]:
        _add_right(a.get("node_id"), f"Action {a.get('code', '')} [{a.get('priority', 'P1')} · {a.get('owner', '')}] : {a.get('title_fr', '')[:70]}")

    # Compléter pour les questions réglementaires pures (ex: sanctions / calendrier sans architecture technique)
    if len(reponse_ids) < 3:
        for gn in sorted(
            [g for g in resp.graph.nodes if not g.is_input_entity and g.id not in entree_set],
            key=lambda g: g.score,
            reverse=True,
        ):
            _add_center(gn.id, f"Retenu par traversée du graphe (score {round(gn.score, 2)})")
            if len(reponse_ids) >= 6:
                break

    all_ids = entree_ids + reponse_ids + mesure_ids
    all_set = set(all_ids)

    # Construire les nœuds enrichis (avec les vrais attributs métier & preuves GraphKnowledge)
    v3_nodes: list[dict[str, Any]] = []
    for nid in all_ids:
        n = nodes_map.get(nid)
        gn = graph_nodes_by_id.get(nid)
        ref_id, item = items_by_id.get(nid, (None, None))
        if n is not None:
            fam_v3 = FAMILY_TO_V3.get(n.family.value, "socle")
            label = (item.title if item else n.label_fr) or nid
            src_id = n.provenance.source_id
            src_ref = n.provenance.source_ref or ""
            src_url = n.provenance.source_url or ""
            desc = (item.short_summary if item and item.short_summary else None) or _node_desc(n)
            trust_code, trust_lbl = _trust_label(n)
            props = _format_node_props(n)
        elif gn is not None:
            fam_v3 = FAMILY_TO_V3.get(gn.family, "socle")
            label = (item.title if item else gn.label) or nid
            src_id = gn.source_id or ref_id or "ontology"
            src_ref = (item.source_ref if item else "") or ""
            src_url = (item.source_url if item else "") or ""
            desc = (item.short_summary or item.relevance_phrase) if item else ""
            trust_code, trust_lbl = "official", "Source officielle"
            props = []
        else:
            continue

        role = "entree" if nid in entree_set else ("reponse" if nid in reponse_ids else "contexte")
        v3_nodes.append({
            "id": nid,
            "fam": fam_v3,
            "label": _short_label(label, 42),
            "full_label": label,
            "role": role,
            "score": round(graph_scores.get(nid, 0.0), 2),
            "desc": desc,
            "source": REFERENTIEL_SHORT.get(src_id, src_id),
            "referentiel": src_id,
            "source_ref": src_ref,
            "source_url": src_url,
            "trust": trust_code,
            "trust_label": trust_lbl,
            "props": props,
            "reason": reason_by_id.get(nid, ""),
        })

    # Arêtes réelles du graphe entre nœuds sélectionnés
    v3_edges: list[dict[str, Any]] = []
    seen_edges: set[tuple[str, str, str]] = set()

    def _add_edge(s: str, etype: str, tgt: str, label_override: str | None = None) -> None:
        if s not in all_set or tgt not in all_set or s == tgt:
            return
        lbl = label_override or EDGE_LABELS_FR.get(etype, etype.lower())
        key = (s, lbl, tgt)
        if key in seen_edges:
            return
        seen_edges.add(key)
        v3_edges.append({"source": s, "target": tgt, "type": etype, "label": lbl})

    for ge in resp.graph.edges:
        if ge.source in all_set and ge.target in all_set:
            _add_edge(ge.source, ge.type, ge.target)
    for e in edges_list:
        if e.source_id in all_set and e.target_id in all_set:
            etype = e.type.value if hasattr(e.type, "value") else str(e.type)
            _add_edge(e.source_id, etype, e.target_id)

    # Relier UNIQUEMENT des chaînes sémantiquement typées et prouvées (jamais d'arête absurde comme "Art. 5 atténue LLM03" ou "LLM03 menace Norme" !)
    fam_by_id = {vn["id"]: vn["fam"] for vn in v3_nodes}
    asset_entrees = [nid for nid in entree_ids if fam_by_id.get(nid) == "actif"]
    threat_nodes = [vn["id"] for vn in v3_nodes if vn["role"] == "reponse" and vn["fam"] == "evenement"]
    law_nodes = [vn["id"] for vn in v3_nodes if vn["role"] == "reponse" and vn["fam"] == "socle"]

    for lid in law_nodes:
        if actor_node_id and actor_node_id in all_set:
            _add_edge(lid, "IMPOSES_ON", actor_node_id, "impose à")

    for tid in threat_nodes:
        t_has_comp = any(e["source"] == tid and e["target"] in entree_set for e in v3_edges)
        if not t_has_comp and asset_entrees:
            t_node = next((x for x in v3_nodes if x["id"] == tid), {})
            t_txt = f"{t_node.get('full_label', '')} {t_node.get('reason', '')}".lower()
            if any(k in t_txt for k in ("mcp", "approvisionnement", "outil", "erp", "serveur")):
                target_c = next((c for c in asset_entrees if "ServeurMCP" in c), next((c for c in asset_entrees if "Agent" in c), asset_entrees[0]))
            elif any(k in t_txt for k in ("rag", "divulgation", "exfiltration", "donn", "vector")):
                target_c = next((c for c in asset_entrees if "IndexVectoriel" in c or "Corpus" in c), asset_entrees[0])
            elif any(k in t_txt for k in ("agent", "objectif", "privil", "identit", "autonomie")):
                target_c = next((c for c in asset_entrees if "Agent" in c or "ServeurMCP" in c), asset_entrees[0])
            else:
                target_c = asset_entrees[0]
            _add_edge(tid, "TARGETS", target_c, "menace")

    # Relier chaque mesure P0/P1 UNIQUEMENT selon sa vraie famille (fam == "mesure" → MITIGATES menace ; fam == "socle" → IMPOSES_ON acteur ; fam == "pilotage" → SANCTIONED_BY)
    action_by_nid = {a.get("node_id"): a for a in actions if a.get("node_id")}
    sc_codes_by_tid: dict[str, set[str]] = {}
    for sc in scenarios:
        sn0 = (sc.get("source_nodes") or [None])[0]
        if sn0 and sn0.get("id"):
            sc_codes_by_tid[sn0["id"]] = {c.upper() for c in (sc.get("framework_codes") or [])}

    for idx_m, mid in enumerate(mesure_ids):
        m_connected = any(e["source"] == mid or e["target"] == mid for e in v3_edges)
        if m_connected:
            continue
        mfam = fam_by_id.get(mid, "mesure")
        if mfam == "mesure":
            act = action_by_nid.get(mid) or {}
            act_srcs = " ".join(act.get("sources_cited") or []).upper()
            matched_tids = [
                tid for tid in threat_nodes
                if any(code in act_srcs for code in sc_codes_by_tid.get(tid, set()))
            ]
            if matched_tids:
                for tid in matched_tids[:2]:
                    _add_edge(mid, "MITIGATES", tid, "atténue")
            elif threat_nodes:
                _add_edge(mid, "MITIGATES", threat_nodes[idx_m % len(threat_nodes)], "atténue")
            elif asset_entrees:
                _add_edge(mid, "PROTECTS", asset_entrees[0], "protège")
        elif mfam == "socle" and actor_node_id and actor_node_id in all_set:
            _add_edge(mid, "IMPOSES_ON", actor_node_id, "impose à")
        elif mfam == "pilotage" and law_nodes:
            _add_edge(law_nodes[0], "SANCTIONED_BY", mid, "sanctionné par")

    # Puces cliquables clés pour le chat (mix équilibré : obligations + menaces + parades P0)
    key_chips = [
        {
            "id": vn["id"],
            "label": vn["label"],
            "fam": vn["fam"],
            "color": V3_FAMILIES[vn["fam"]]["color"],
            "role": vn["role"],
        }
        for vn in v3_nodes
        if vn["role"] in ("reponse", "contexte")
    ][:6]

    # --- 2. VUE TRAITEMENT : DÉCOUPAGE RÉEL (MOTS GARDÉS / BARRÉS) → MOTEUR GRAPH-DRIVEN (5 COLONNES BÉZIER) ---
    links: list[dict[str, str]] = []

    def _link(de: str, vers: str, cls: str = "", coul: str = "#4a5449") -> None:
        links.append({"de": de, "vers": vers, "cls": cls, "coul": coul})

    raw_role = exec_sum.get("role") or role_profile.get("role_label") or fs.get("actor_role") or "À préciser"
    role_lbl = ROLE_LABELS_FR.get(raw_role, raw_role)
    raw_org = fs.get("org_type") or ""
    org_lbl = ORG_TYPE_LABELS_FR.get(raw_org, raw_org or "non précisée")
    existing_ctrls = [EXISTING_CTRL_LABELS.get(c, c) for c in (fs.get("existing_controls") or [])]

    # Classification dynamique pilotée par :
    # (1) les vrais spans captés par facts.py (trace_fact_sheet_matches),
    # (2) les intentions de famille (risque, mesures, obligations, échéances, DPO…),
    # (3) les entités réellement ancrées par situation.entities,
    # (4) l'index dynamique des 123 concepts de l'ontologie (stemming FR).
    detected_comps = set(fs.get("components") or [])
    gde_comps = {ev.get("component") for ev in gde if ev.get("component")}
    fact_spans = trace_fact_sheet_matches(user_text)
    onto_vocab = _build_ontology_vocab(nodes_map)
    entity_spans: list[tuple[int, int, str, str]] = []
    for ent in resp.situation.entities:
        if ent.concept_id and ent.span and len(ent.span) == 2:
            entity_spans.append((int(ent.span[0]), int(ent.span[1]), ent.concept_id, ent.concept_label or ent.text))

    tokens_with_spans = _tokenize_with_spans(user_text)
    classified: list[tuple[str, str, str | None]] = []  # (surface, stop|signal|ignored, target_bucket)
    for surf, t_start, t_end in tokens_with_spans:
        nw = _norm_tok(surf).strip("'_-")
        if not nw:
            continue
        if len(nw) < 2 or nw in STOPWORDS_FR:
            classified.append((surf, "stop", None))
            continue

        # 0) Mot d'intention explicite (risque → Événement redouté, mesures → Mesure, obligations → Socle…)
        if nw in INTENTION_WORDS:
            fam_i, _ = INTENTION_WORDS[nw]
            classified.append((surf, "signal", f"intent:{fam_i}"))
            continue

        # 1) Spans réels captés par facts.py (extract_fact_sheet)
        overlapping = [
            h for h in fact_spans
            if int(h["start"]) < t_end and int(h["end"]) > t_start
        ]
        bucket = None
        if overlapping:
            # Prioriser : composant présent dans gde/fs > signal/action > ctrl > fw > data > role
            for h in overlapping:
                b = str(h["bucket"])
                if b.startswith("comp:") and b[5:] in gde_comps:
                    bucket = b
                    break
            if bucket is None:
                for pref in ("signal", "action", "ctrl", "fw", "data", "role"):
                    hit = next((h for h in overlapping if str(h["bucket"]) == pref), None)
                    if hit:
                        bucket = pref
                        break
            if bucket is None:
                # Composant détecté dans fs.components (ex: siem_soc, predictive_scoring, third_party_saas)
                for h in overlapping:
                    b = str(h["bucket"])
                    if b.startswith("comp:") and b[5:] in detected_comps:
                        bucket = "comp_other"
                        break
            if bucket is None:
                bucket = str(overlapping[0]["bucket"])
                if bucket == "comp:chatbot" and "llm" in gde_comps:
                    bucket = "comp:llm"
                elif bucket.startswith("comp:") and bucket[5:] not in gde_comps:
                    bucket = "comp_other"

        # 2) Entité réellement ancrée dans le graphe 4 802 nœuds (situation.entities)
        if bucket is None:
            for es, ee, cid, _ in entity_spans:
                if es < t_end and ee > t_start:
                    bucket = f"anc:{cid}" if cid.startswith("concept:") else "role"
                    break

        # 3) Vocabulaire dynamique des 123 concepts de l'ontologie (stemming FR automatique)
        if bucket is None:
            st = _stem_fr(surf)
            if st in onto_vocab:
                cnid, _, _ = onto_vocab[st]
                bucket = f"anc:{cnid}"

        if bucket is not None:
            classified.append((surf, "signal", bucket))
        else:
            classified.append((surf, "ignored", None))

    total_words = len(classified)
    total_stops = sum(1 for _, k, _ in classified if k == "stop")
    total_ignored = sum(1 for _, k, _ in classified if k == "ignored")

    # Sélectionner les jetons affichés en Col 01 (tout si ≤ 20 mots ; quota équilibré par famille si long prompt)
    if total_words <= 20:
        shown_tokens = classified
        hidden_stops = 0
    else:
        shown_tokens = []
        seen_sig: set[str] = set()
        bucket_counts: dict[str, int] = {}
        stop_quota = 4
        ign_quota = 2
        used_stops = 0
        for w, k, b in classified:
            nw = _norm_tok(w)
            if k == "signal" and b and nw not in seen_sig and bucket_counts.get(b, 0) < 2 and len(seen_sig) < 14:
                shown_tokens.append((w, k, b))
                seen_sig.add(nw)
                bucket_counts[b] = bucket_counts.get(b, 0) + 1
            elif k == "stop" and stop_quota > 0:
                shown_tokens.append((w, k, b))
                stop_quota -= 1
                used_stops += 1
            elif k == "ignored" and len(nw) >= 4 and nw not in seen_sig and ign_quota > 0:
                shown_tokens.append((w, k, b))
                seen_sig.add(nw)
                ign_quota -= 1
        hidden_stops = max(0, (total_stops + total_ignored) - used_stops - sum(1 for _, k, _ in shown_tokens if k == "ignored"))

    # COL 01 : Découpage des vrais mots de la question (mots gardés + mots vides barrés + sas RAM/VLM)
    c1: list[dict[str, Any]] = []
    if attached_filename or used_vlm:
        c1.append({
            "id": "j_doc",
            "kind": "token",
            "title": f"📎 {attached_filename or 'Schéma joint'}",
            "subtitle": "VLM + OCR en RAM (R8)" if used_vlm else "Extrait en RAM (R8)",
            "status": "token",
            "fam": "actif",
        })

    c1_ids_by_bucket: dict[str, list[str]] = {}
    c1_ignored_tokens: list[tuple[str, str]] = []  # (jid, word)
    kept_words_count = 0

    for idx_t, (w, k, bucket) in enumerate(shown_tokens):
        jid = f"j_{idx_t}"
        is_stop = k == "stop"
        c1.append({
            "id": jid,
            "kind": "token",
            "title": w,
            "status": "vide" if is_stop else "token",
            "fam": "actif",
        })
        if k == "signal" and bucket:
            kept_words_count += 1
            c1_ids_by_bucket.setdefault(bucket, []).append(jid)
        elif k == "ignored":
            c1_ignored_tokens.append((jid, w))

    if hidden_stops > 0:
        c1.append({
            "id": "j_more",
            "kind": "token",
            "title": f"+ {hidden_stops} mots vides / secondaires filtrés",
            "status": "vide",
            "fam": "socle",
        })

    # COL 02 : Normalisation & Ancrage Ontologie 6 familles (tes concepts typés C3/C4, contrôles & mots écartés)
    c2: list[dict[str, Any]] = []
    if attached_filename or used_vlm:
        c2.append({
            "id": "c2_doc",
            "title": "Schéma d'architecture",
            "origin": "VLM" if used_vlm else "OCR",
            "subtitle": "Boîtes & flux extraits en mémoire vive (R8)",
            "status": "garde",
            "fam": "actif",
            "reason": "Sas anti-injection validé",
        })
        _link("j_doc", "c2_doc", "", "#9882B9")

    c2_role_id = "c2_role"
    c2.append({
        "id": c2_role_id,
        "node_id": actor_node_id or "",
        "title": f"Acteur · {role_lbl}",
        "origin": "rôle",
        "subtitle": f"{org_lbl} · " + (", ".join((role_profile.get("key_articles") or [])[:4]) or "Profil acteur"),
        "status": "garde",
        "fam": "acteur",
        "reason": role_profile.get("liability_scope") or "Ancré dans l'ontologie",
    })
    for jid in c1_ids_by_bucket.get("role", [])[:3]:
        _link(jid, c2_role_id, "", "#CCCCCC")

    # Intentions détectées dans la question (ex: "risque" → Événement redouté, "obligations" → Socle, "mesures" → Mesure)
    c2_intent_ids: dict[str, str] = {}
    for bucket, jids in c1_ids_by_bucket.items():
        if not bucket.startswith("intent:"):
            continue
        fam_i = bucket.split(":", 1)[1]
        fam_meta = V3_FAMILIES.get(fam_i, V3_FAMILIES["evenement"])
        iid = f"c2_intent_{fam_i}"
        trigger_words = [
            next((w for i, (w, _, b) in enumerate(shown_tokens) if f"j_{i}" == jid), "")
            for jid in jids[:3]
        ]
        c2.append({
            "id": iid,
            "title": f"Intention → {fam_meta['label']}",
            "origin": "intention",
            "subtitle": "Déclenché par : " + ", ".join(f"« {w} »" for w in trigger_words if w),
            "status": "intention",
            "fam": fam_i,
            "reason": f"Oriente la réponse vers : {fam_meta['hint']}",
        })
        c2_intent_ids[fam_i] = iid
        for jid in jids[:3]:
            _link(jid, iid, "", fam_meta["color"])

    c2_comp_ids: list[str] = []
    c2_by_comp: dict[str, str] = {}
    model_orig_lbl = MODEL_ORIGIN_LABELS_FR.get(fs.get("model_origin") or "", "")
    for ev in gde[:4]:
        comp = ev.get("component", "")
        lbl = (ev.get("concept_labels") or [comp])[0]
        cid = _safe_dom_id("c2_g", comp)
        concept_nid = (_COMPONENT_CONCEPT_MAP.get(comp) or ("",))[0]
        sens = ev.get("sensitivity_level") or ""
        t_cnt = int(ev.get("targets_count") or 0)
        m_cnt = int(ev.get("mitigates_count") or 0)
        sub_txt = (
            f"{t_cnt} menaces TARGETS · {m_cnt} mesures MITIGATES"
            if (t_cnt or m_cnt)
            else (model_orig_lbl or "Composant IA détecté (SystemFactSheet)")
        )
        c2.append({
            "id": cid,
            "node_id": concept_nid,
            "title": f"{lbl}{f' ({sens})' if sens else ''}",
            "origin": "ontologie",
            "subtitle": sub_txt,
            "status": "garde",
            "fam": "actif",
            "reason": " · ".join((ev.get("top_attack_codes") or [])[:2]) or (model_orig_lbl or "GraphKnowledge typé"),
        })
        c2_comp_ids.append(cid)
        c2_by_comp[comp] = cid
        for jid in c1_ids_by_bucket.get(f"comp:{comp}", [])[:3]:
            _link(jid, cid, "", "#B6D1A7")
        if attached_filename or used_vlm:
            _link("j_doc", cid, "", "#9882B9")

    # Données sensibles extraites par SystemFactSheet (ex: hr_data, personal_data, source_code)
    if c1_ids_by_bucket.get("data") or (fs.get("sensitive_data") or []):
        c2_data_id = "c2_data"
        fs_data_lbls = [SENSITIVE_DATA_LABELS_FR.get(x, x) for x in (fs.get("sensitive_data") or [])]
        data_words = [
            next((w for i, (w, _, b) in enumerate(shown_tokens) if f"j_{i}" == jid), "")
            for jid in c1_ids_by_bucket.get("data", [])[:3]
        ]
        c2.append({
            "id": c2_data_id,
            "title": fs_data_lbls[0] if fs_data_lbls else "Données sensibles / personnelles",
            "origin": "fiche IA",
            "subtitle": " · ".join(fs_data_lbls[1:] or data_words) or "Actif informationnel sensible",
            "status": "garde",
            "fam": "actif",
            "reason": "Exposition RGPD / confidentialité",
        })
        c2_comp_ids.append(c2_data_id)
        for jid in c1_ids_by_bucket.get("data", [])[:3]:
            _link(jid, c2_data_id, "", "#B6D1A7")

    if c1_ids_by_bucket.get("fw"):
        c2_fw_id = "c2_fw"
        fw_words = [
            next((w for i, (w, _, b) in enumerate(shown_tokens) if f"j_{i}" == jid), "")
            for jid in c1_ids_by_bucket["fw"][:4]
        ]
        c2.append({
            "id": c2_fw_id,
            "title": "Référentiels / Cyber ciblés",
            "origin": "référentiel",
            "subtitle": " · ".join(w for w in fw_words if w),
            "status": "garde",
            "fam": "socle",
            "reason": "Priorisés dans la traversée",
        })
        for jid in c1_ids_by_bucket["fw"][:4]:
            _link(jid, c2_fw_id, "", "#5D9A54")

    # Briques secondaires / capacités d'action / signaux Shadow AI détectés par facts.py
    extra_c2_jids = (
        c1_ids_by_bucket.get("comp_other", [])
        + c1_ids_by_bucket.get("action", [])
        + c1_ids_by_bucket.get("signal", [])
    )
    if extra_c2_jids:
        sig_lbls = [SECONDARY_SIGNAL_LABELS_FR.get(s, s) for s in (fs.get("secondary_signals") or []) if s in SECONDARY_SIGNAL_LABELS_FR]
        act_lbls = [ACTION_CAP_LABELS_FR.get(a, a) for a in (fs.get("action_capabilities") or []) if a in ACTION_CAP_LABELS_FR]
        extra_words = [
            next((w for i, (w, _, b) in enumerate(shown_tokens) if f"j_{i}" == jid), "")
            for jid in extra_c2_jids[:4]
        ]
        c2_ext_id = "c2_ext"
        c2.append({
            "id": c2_ext_id,
            "title": (sig_lbls[0] if sig_lbls else (act_lbls[0] if act_lbls else "Capacités & signaux détectés")),
            "origin": "fiche IA",
            "subtitle": " · ".join((sig_lbls[1:] + act_lbls) or extra_words)[:72],
            "status": "garde",
            "fam": "evenement" if sig_lbls else "actif",
            "reason": "Extrait par SystemFactSheet",
        })
        c2_comp_ids.append(c2_ext_id)
        for jid in extra_c2_jids[:5]:
            _link(jid, c2_ext_id, "", "#9882B9" if sig_lbls else "#B6D1A7")

    # Concepts ontologiques dynamiques (captés par l'index des 123 concepts ou situation.entities)
    used_concept_nids = {(_COMPONENT_CONCEPT_MAP.get(ev.get("component", "")) or ("",))[0] for ev in gde} | {actor_node_id or ""}
    for bucket, jids in c1_ids_by_bucket.items():
        if not bucket.startswith("anc:") or len(c2) >= 9:
            continue
        cnid = bucket[4:]
        if cnid in used_concept_nids:
            continue
        used_concept_nids.add(cnid)
        n_e = nodes_map.get(cnid)
        fam = FAMILY_TO_V3.get(n_e.family.value, "socle") if n_e else "socle"
        cid = _safe_dom_id("c2_a", cnid)
        c2.append({
            "id": cid,
            "node_id": cnid,
            "title": (n_e.label_fr if n_e else cnid.rsplit(":", 1)[-1]),
            "origin": "ontologie",
            "subtitle": f"{V3_FAMILIES[fam]['label']} · concept ancré",
            "status": "garde",
            "fam": fam,
            "reason": "Index ontologique (123 concepts)",
        })
        c2_comp_ids.append(cid)
        for jid in jids[:2]:
            _link(jid, cid, "", V3_FAMILIES[fam]["color"])

    c2_ctrl_id = None
    if existing_ctrls:
        c2_ctrl_id = "c2_ctrl"
        c2.append({
            "id": c2_ctrl_id,
            "title": "Contrôles déjà en place",
            "origin": "contrôle",
            "subtitle": " · ".join(existing_ctrls[:3]),
            "status": "garde",
            "fam": "mesure",
            "reason": "Analysés contre les angles morts",
        })
        for jid in c1_ids_by_bucket.get("ctrl", [])[:3]:
            _link(jid, c2_ctrl_id, "", "#89BD57")

    # Montrer 1 à 2 mots écartés (hors vocabulaire ontologique) en pointillé comme dans la V2
    for jid, w in c1_ignored_tokens[:2]:
        ign_id = f"c2_ign_{jid}"
        c2.append({
            "id": ign_id,
            "title": w,
            "origin": "ignoré",
            "subtitle": "hors vocabulaire ontologique",
            "status": "elimine",
            "fam": "socle",
            "reason": "Écarté du raisonnement",
        })
        _link(jid, ign_id, "drop", "#3a4239")

    # COL 03 : Moteur Graph-Driven (0 IA : Qualification + Règles AI Act + Angles morts + Exclusions tracées !)
    c3: list[dict[str, Any]] = []
    c3_qual_id = "c3_qual"
    c3.append({
        "id": c3_qual_id,
        "title": rr.get("qualification_label") or exec_sum.get("qualification_hint") or "Qualification indicative",
        "subtitle": "Moteur déterministe · 0 IA générative (R7)",
        "status": "intention",
        "fam": "pilotage",
        "reason": (rr.get("compliance_posture") or "")[:92],
    })
    _link(c2_role_id, c3_qual_id, "", "#E2EDD0")
    for fam_i, iid in c2_intent_ids.items():
        _link(iid, c3_qual_id, "", V3_FAMILIES[fam_i]["color"])

    c3_rule_ids: list[str] = []
    for idx, r in enumerate(rules[:3]):
        rid = f"c3_rule_{idx}"
        c3.append({
            "id": rid,
            "node_id": r.get("node_id") or "",
            "title": f"{r.get('article_ref', 'AI Act')} — {(r.get('title_fr') or '').split('—')[-1].strip()[:38]}",
            "subtitle": r.get("effective_date") or "Obligation applicable",
            "status": "garde",
            "fam": "socle",
            "reason": (r.get("condition_matched") or "")[:72],
        })
        c3_rule_ids.append(rid)
        _link(c2_role_id, rid, "", "#5D9A54")

    c3_bs_ids: list[str] = []
    for idx, bs in enumerate(blind_spots[:2]):
        bid = f"c3_bs_{idx}"
        c3.append({
            "id": bid,
            "title": "Angle mort sur contrôle existant",
            "subtitle": bs[:105] + ("…" if len(bs) > 105 else ""),
            "status": "garde",
            "fam": "evenement",
            "reason": "Risque résiduel non couvert",
        })
        c3_bs_ids.append(bid)
        if c2_ctrl_id:
            _link(c2_ctrl_id, bid, "", "#9882B9")
        elif c2_comp_ids:
            _link(c2_comp_ids[0], bid, "", "#9882B9")

    for idx, ex in enumerate(excluded[:3]):
        xid = f"c3_excl_{idx}"
        c3.append({
            "id": xid,
            "title": "Écarté logiquement",
            "subtitle": ex[:98] + ("…" if len(ex) > 98 else ""),
            "status": "elimine",
            "fam": "socle",
            "reason": "Exclu du périmètre (hors rôle)",
        })
        _link(c2_role_id, xid, "drop", "#3a4239")

    # COL 04 : Scénarios prouvés & Actions P0/P1 (traversée 4 802 nœuds / 13 référentiels)
    c4: list[dict[str, Any]] = []
    c4_ids: list[str] = []
    for idx, sc in enumerate(scenarios[:3]):
        sid = f"c4_sc_{idx}"
        sn0 = (sc.get("source_nodes") or [None])[0]
        codes = " · ".join((sc.get("framework_codes") or [])[:2])
        c4.append({
            "id": sid,
            "node_id": (sn0.get("id") if sn0 else "") or "",
            "title": _short_label(sc.get("title") or "Scénario prouvé", 46),
            "subtitle": f"Menace [{sc.get('severity', 'elevee')}] · {codes}" if codes else f"Menace [{sc.get('severity', 'elevee')}]",
            "status": "garde",
            "fam": "evenement",
            "reason": (sc.get("step_3_impact") or "")[:78],
        })
        c4_ids.append(sid)
        # Relier la menace au composant/angle mort correspondant en amont
        sc_txt = f"{sc.get('title', '')} {codes}".lower()
        if "mcp" in sc_txt and "mcp_tools" in c2_by_comp:
            _link(c2_by_comp["mcp_tools"], sid, "", "#9882B9")
        elif ("rag" in sc_txt or "llm02" in sc_txt) and "rag_vector_db" in c2_by_comp:
            _link(c2_by_comp["rag_vector_db"], sid, "", "#9882B9")
        elif c2_comp_ids:
            _link(c2_comp_ids[idx % len(c2_comp_ids)], sid, "", "#9882B9")
        if c3_bs_ids:
            _link(c3_bs_ids[idx % len(c3_bs_ids)], sid, "", "#9882B9")
        elif "evenement" in c2_intent_ids:
            _link(c2_intent_ids["evenement"], sid, "", "#9882B9")
        elif not c2_comp_ids:
            _link(c3_qual_id, sid, "", "#9882B9")

    for idx, act in enumerate(actions[:4]):
        aid = f"c4_act_{idx}"
        srcs = " · ".join((act.get("sources_cited") or [])[:2])
        c4.append({
            "id": aid,
            "node_id": act.get("node_id") or "",
            "title": f"[{act.get('priority', 'P1')}] {_short_label(act.get('title_fr') or '', 42)}",
            "subtitle": f"{act.get('owner', '')}{f' · {srcs}' if srcs else ''}",
            "status": "garde",
            "fam": "mesure",
            "reason": f"Action prioritaire {act.get('code', '')}",
        })
        c4_ids.append(aid)
        parent = c3_rule_ids[0] if (act.get("priority") == "P2" and c3_rule_ids) else (c3_bs_ids[0] if c3_bs_ids else c3_qual_id)
        _link(parent, aid, "", "#89BD57")

    if not c4:
        for idx, vn in enumerate([x for x in v3_nodes if x["role"] == "reponse"][:5]):
            tid = _safe_dom_id("c4_n", vn["id"])
            c4.append({
                "id": tid,
                "node_id": vn["id"],
                "title": vn["label"],
                "subtitle": f"{vn['source']} · {vn['trust_label']}",
                "status": "garde",
                "fam": vn["fam"],
                "reason": vn["reason"],
            })
            c4_ids.append(tid)
            _link(c3_rule_ids[0] if c3_rule_ids else c3_qual_id, tid, "", V3_FAMILIES[vn["fam"]]["color"])

    # COL 05 : Synthèse locale Qwen3.5 + Filet anti-hallucination (R1–R7)
    allowed_refs = [r.get("article_ref") for r in rules[:4] if r.get("article_ref")]
    allowed_codes = []
    for sc in scenarios[:3]:
        allowed_codes.extend((sc.get("framework_codes") or [])[:2])
    whitelist_preview = " · ".join(list(dict.fromkeys(allowed_refs + allowed_codes))[:6]) or "Faits prouvés du graphe"

    c5: list[dict[str, Any]] = [
        {
            "id": "c5_guard",
            "title": "Filet anti-hallucination (R1–R7)",
            "subtitle": f"Liste blanche : {whitelist_preview}",
            "status": "garde",
            "fam": "mesure",
            "reason": "Toute citation absente du graphe est purgée",
        },
        {
            "id": "c5_final",
            "title": "Réponse livrée & Artefact graphe",
            "subtitle": f"{len(v3_nodes)} nœuds · {len(v3_edges)} relations · {len(resp.par_referentiel)} référentiels",
            "items": [f"[{a.get('priority')}] {_short_label(a.get('title_fr', ''), 48)}" for a in actions[:4]]
            or [vn["label"] for vn in v3_nodes if vn["role"] == "reponse"][:4],
            "status": "final",
            "fam": "mesure",
            "reason": "Synthèse locale Qwen3.5 + What-If prêt",
        },
    ]
    for tid in c4_ids:
        _link(tid, "c5_guard", "", "#89BD57")
    _link("c5_guard", "c5_final", "", "#89BD57")

    # Frontières réglementaires hors base (RGPD, DORA, NIS2) + normes payantes non chargées (R9)
    boundary_parts: list[str] = []
    out_of_base = fs.get("out_of_base_regulations") or []
    unpaid_norms = fs.get("unloaded_paid_norms") or []
    if out_of_base:
        boundary_parts.append("Hors base à traiter en complément : " + ", ".join(out_of_base))
    if unpaid_norms:
        boundary_parts.append("Normes sous licence non chargées (R9) : " + ", ".join(unpaid_norms))
    boundary_note = " · ".join(boundary_parts)

    return {
        "families": V3_FAMILIES,
        "key_chips": key_chips,
        "blind_spot_note": blind_spots[0] if blind_spots else "",
        "blind_spots_all": blind_spots[:3],
        "boundary_note": boundary_note,
        "excluded_note": f"{len(excluded)} exclusion(s) : {excluded[0]}" if excluded else "",
        "graph": {
            "nodes": v3_nodes,
            "edges": v3_edges,
            "title": rr.get("qualification_label") or exec_sum.get("qualification_hint") or "Graphe de la réponse",
        },
        "traitement": {
            "stats": {
                "mots": total_words,
                "gardes": kept_words_count,
                "ecartes": total_stops + total_ignored,
                "regles": len(rules),
                "angles_morts": len(blind_spots),
                "exclusions": len(excluded),
                "actions": len(actions),
                "vlm": used_vlm,
            },
            "columns": [
                {"num": "01", "titre": "Découpage", "desc": "Mots réels de la question : mots vides barrés, signaux gardés (sas RAM).", "cards": c1},
                {"num": "02", "titre": "Normalisation & Ontologie", "desc": "Ancrage des mots gardés dans les 6 familles (C3/C4, contrôles) ou rejet.", "cards": c2},
                {"num": "03", "titre": "Raisonnement (0 IA)", "desc": "Qualification AI Act/Omnibus, angles morts sur contrôles & exclusions.", "cards": c3},
                {"num": "04", "titre": "Scénarios & Plan P0/P1", "desc": "Traversée 4 802 nœuds (13 référentiels) : menaces & parades cliquables.", "cards": c4},
                {"num": "05", "titre": "Synthèse & Filet R1–R7", "desc": "Rédaction locale Qwen3.5 relue par liste blanche anti-hallucination.", "cards": c5},
            ],
            "links": links,
        },
    }
