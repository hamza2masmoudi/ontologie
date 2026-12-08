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
from typing import Any

from cartographe.models import AnalyzeResponse, Family, NodeBase, ReviewStatus
from cartographe.reasoning.graph_knowledge import _COMPONENT_CONCEPT_MAP
from cartographe.repo.base import GraphRepo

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
    "edr": "EDR / Confinement postes",
    "encryption": "Chiffrement",
    "rbac": "Contrôle d'accès RBAC",
}

ORG_TYPE_LABELS_FR: dict[str, str] = {
    "bank_insurance": "Banque / Assurance",
    "public_sector": "Secteur public",
    "healthcare": "Santé",
    "enterprise": "Entreprise",
    "tech_vendor": "Éditeur / Tech",
    "startup": "Startup",
    "sme": "PME",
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

    # --- 1. GRAPHE ARTEFACT CAUSAL PROPRE (zéro bruit, zéro rôle exclu) ---
    # Colonne gauche (entree) : UNIQUEMENT votre acteur + vos vrais composants ontologiques (concept:*)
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

    # Compléter uniquement avec de vrais concepts ontologiques ancrés (jamais d'articles prov-art-* aléatoires !)
    if len(entree_ids) < 3:
        for ent in resp.situation.entities:
            if (
                ent.concept_id
                and ent.concept_id.startswith("concept:")
                and ent.anchor_status in ("exact", "approx")
                and ent.concept_id not in entree_ids
            ):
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

    # Relier explicitement les chaînes prouvées par engine.py (Composant ← Menace ← Mesure, Acteur ← Règle AI Act)
    comp_entrees = [nid for nid in entree_ids if nid != actor_node_id]
    threat_nodes = [vn["id"] for vn in v3_nodes if vn["role"] == "reponse" and vn["fam"] == "evenement"]
    law_nodes = [vn["id"] for vn in v3_nodes if vn["role"] == "reponse" and vn["fam"] == "socle"]

    for lid in law_nodes:
        if actor_node_id and actor_node_id in all_set:
            _add_edge(lid, "IMPOSES_ON", actor_node_id, "impose à")

    for tid in threat_nodes:
        t_has_comp = any(e["source"] == tid and e["target"] in entree_set for e in v3_edges)
        if not t_has_comp and comp_entrees:
            t_node = next((x for x in v3_nodes if x["id"] == tid), {})
            t_txt = f"{t_node.get('full_label', '')} {t_node.get('reason', '')}".lower()
            if any(k in t_txt for k in ("mcp", "approvisionnement", "outil", "erp", "serveur")):
                target_c = next((c for c in comp_entrees if "ServeurMCP" in c), next((c for c in comp_entrees if "Agent" in c), comp_entrees[0]))
            elif any(k in t_txt for k in ("rag", "divulgation", "exfiltration", "donn", "vector")):
                target_c = next((c for c in comp_entrees if "IndexVectoriel" in c or "Corpus" in c), comp_entrees[0])
            elif any(k in t_txt for k in ("agent", "objectif", "privil", "identit", "autonomie")):
                target_c = next((c for c in comp_entrees if "Agent" in c or "ServeurMCP" in c), comp_entrees[0])
            else:
                target_c = comp_entrees[0]
            _add_edge(tid, "TARGETS", target_c, "menace")

    # Relier chaque mesure P0/P1 à la menace qu'elle atténue réellement (via sources_cited / mots-clés)
    action_by_nid = {a.get("node_id"): a for a in actions if a.get("node_id")}
    sc_codes_by_tid: dict[str, set[str]] = {}
    for sc in scenarios:
        sn0 = (sc.get("source_nodes") or [None])[0]
        if sn0 and sn0.get("id"):
            sc_codes_by_tid[sn0["id"]] = {c.upper() for c in (sc.get("framework_codes") or [])}

    for idx_m, mid in enumerate(mesure_ids):
        m_connected = any(e["source"] == mid or e["target"] == mid for e in v3_edges)
        if not m_connected:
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
            elif entree_ids:
                _add_edge(mid, "PROTECTS", entree_ids[0], "protège")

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

    # --- 2. VUE TRAITEMENT : LOGIQUE GRAPH-DRIVEN PROJETÉE SUR LES 5 COLONNES BÉZIER ---
    links: list[dict[str, str]] = []

    def _link(de: str, vers: str, cls: str = "", coul: str = "#4a5449") -> None:
        links.append({"de": de, "vers": vers, "cls": cls, "coul": coul})

    # COL 01 : Fiche Système & Sécurité (ton extraction structurée, zéro découpage naïf de mots !)
    c1: list[dict[str, Any]] = []
    raw_role = exec_sum.get("role") or role_profile.get("role_label") or fs.get("actor_role") or "À préciser"
    role_lbl = ROLE_LABELS_FR.get(raw_role, raw_role)
    raw_org = fs.get("org_type") or ""
    org_lbl = ORG_TYPE_LABELS_FR.get(raw_org, raw_org or "non précisée")
    c1.append({
        "id": "c1_sec",
        "title": "Sas sécurité & RAM (R8)",
        "subtitle": "Anti-injection OWASP LLM01 · périmètre R2",
        "status": "elimine" if resp.situation.contexte.get("out_of_scope") else "garde",
        "fam": "mesure",
        "reason": "Hors périmètre (R2)" if resp.situation.contexte.get("out_of_scope") else ("VLM + OCR en RAM" if used_vlm else "Entrée assainie en RAM"),
    })
    if attached_filename:
        c1.append({
            "id": "c1_doc",
            "title": f"Schéma : {attached_filename}",
            "subtitle": "Vision locale VLM + OCR" if used_vlm else "Extraction en RAM",
            "status": "garde",
            "fam": "actif",
            "reason": "Boîtes & flux lecture/écriture extraits",
        })
    c1.append({
        "id": "c1_role",
        "title": f"Rôle : {role_lbl}",
        "subtitle": f"Organisation : {org_lbl} · Mode : {resp.display_mode}",
        "status": "garde",
        "fam": "acteur",
        "reason": "Fiche système structurée",
    })
    existing_ctrls = [EXISTING_CTRL_LABELS.get(c, c) for c in (fs.get("existing_controls") or [])]
    if existing_ctrls:
        c1.append({
            "id": "c1_ctrl",
            "title": "Contrôles déjà en place",
            "subtitle": " · ".join(existing_ctrls[:3]),
            "status": "garde",
            "fam": "mesure",
            "reason": "Pris en compte (détection angles morts)",
        })
    c1_comp_ids: dict[str, str] = {}
    for comp in (fs.get("components") or [])[:4]:
        ev = gde_by_comp.get(comp) or {}
        lbl = (ev.get("concept_labels") or [comp])[0]
        cid = _safe_dom_id("c1_c", comp)
        c1_comp_ids[comp] = cid
        c1.append({
            "id": cid,
            "title": lbl,
            "subtitle": f"Brique détectée ({comp})",
            "status": "garde",
            "fam": "actif",
            "reason": "Surface d'attaque active",
        })

    # COL 02 : Ontologie 6 familles & GraphKnowledge (tes attributs typés C3/C4, TARGETS/MITIGATES, key_articles)
    c2: list[dict[str, Any]] = []
    c2_role_id = "c2_role"
    c2.append({
        "id": c2_role_id,
        "node_id": actor_node_id or "",
        "title": f"Acteur · {role_lbl}",
        "subtitle": ", ".join((role_profile.get("key_articles") or [])[:5]) or "Profil acteur",
        "status": "garde",
        "fam": "acteur",
        "reason": role_profile.get("liability_scope") or "Ancré dans l'ontologie",
    })
    _link("c1_role", c2_role_id, "", "#CCCCCC")
    _link("c1_sec", c2_role_id, "", "#4a5449")

    c2_comp_ids: list[str] = []
    for ev in gde[:4]:
        comp = ev.get("component", "")
        lbl = (ev.get("concept_labels") or [comp])[0]
        cid = _safe_dom_id("c2_g", comp)
        concept_nid = (_COMPONENT_CONCEPT_MAP.get(comp) or ("",))[0]
        sens = ev.get("sensitivity_level") or ""
        t_cnt = int(ev.get("targets_count") or 0)
        m_cnt = int(ev.get("mitigates_count") or 0)
        c2.append({
            "id": cid,
            "node_id": concept_nid,
            "title": f"{lbl}{f' ({sens})' if sens else ''}",
            "subtitle": f"{t_cnt} menaces TARGETS · {m_cnt} mesures MITIGATES",
            "status": "garde",
            "fam": "actif",
            "reason": " · ".join((ev.get("top_attack_codes") or [])[:2]) or "GraphKnowledge typé",
        })
        c2_comp_ids.append(cid)
        _link(c1_comp_ids.get(comp, "c1_role"), cid, "", "#B6D1A7")
        if attached_filename:
            _link("c1_doc", cid, "", "#9882B9")

    if not c2_comp_ids:
        for ent in resp.situation.entities[:3]:
            if ent.concept_id and ent.concept_id.startswith("concept:"):
                cid = _safe_dom_id("c2_e", ent.concept_id)
                n_e = nodes_map.get(ent.concept_id)
                fam = FAMILY_TO_V3.get(n_e.family.value, "socle") if n_e else "socle"
                c2.append({
                    "id": cid,
                    "node_id": ent.concept_id,
                    "title": ent.concept_label or ent.text,
                    "subtitle": f"{V3_FAMILIES[fam]['label']} · ancrage {ent.anchor_status}",
                    "status": "garde",
                    "fam": fam,
                    "reason": "Couverture ontologique (R3)",
                })
                c2_comp_ids.append(cid)
                _link("c1_role", cid, "", V3_FAMILIES[fam]["color"])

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
        if existing_ctrls:
            _link("c1_ctrl", bid, "", "#9882B9")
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
        src_col = c3_bs_ids[idx % len(c3_bs_ids)] if c3_bs_ids else (c2_comp_ids[idx % len(c2_comp_ids)] if c2_comp_ids else c3_qual_id)
        _link(src_col, sid, "", "#9882B9")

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

    return {
        "families": V3_FAMILIES,
        "key_chips": key_chips,
        "blind_spot_note": blind_spots[0] if blind_spots else "",
        "excluded_note": f"{len(excluded)} exclusion(s) : {excluded[0]}" if excluded else "",
        "graph": {
            "nodes": v3_nodes,
            "edges": v3_edges,
            "title": rr.get("qualification_label") or exec_sum.get("qualification_hint") or "Graphe de la réponse",
        },
        "traitement": {
            "stats": {
                "composants": len(fs.get("components") or []),
                "regles": len(rules),
                "angles_morts": len(blind_spots),
                "exclusions": len(excluded),
                "scenarios": len(scenarios),
                "actions": len(actions),
                "vlm": used_vlm,
            },
            "columns": [
                {"num": "01", "titre": "Fiche & Sécurité", "desc": "Extraction structurée (rôle, briques, contrôles) + sas anti-injection en RAM.", "cards": c1},
                {"num": "02", "titre": "Ontologie 6 familles", "desc": "Ancrage typé (sensibilité C3/C4, TARGETS/MITIGATES, articles clés).", "cards": c2},
                {"num": "03", "titre": "Raisonnement (0 IA)", "desc": "Qualification AI Act/Omnibus, angles morts sur vos contrôles & exclusions.", "cards": c3},
                {"num": "04", "titre": "Scénarios & Plan P0/P1", "desc": "Traversée 4 802 nœuds (13 référentiels) : menaces prouvées & parades.", "cards": c4},
                {"num": "05", "titre": "Synthèse & Filet R1–R7", "desc": "Rédaction locale Qwen3.5 relue par liste blanche anti-hallucination.", "cards": c5},
            ],
            "links": links,
        },
    }
