"""src/cartographe/retrieve/v3_view.py — Adaptateur V3 unifié.

Relie le moteur déterministe & Graph-Driven de Cartographe (4 802 nœuds, 13 référentiels,
VLM/OCR RAM, Qwen3.5 + filet anti-hallucination R1-R9) à l'interface unifiée V3 :
- Artefact graphe Cytoscape 6 familles (Charte VONA : Socle, Événement, Mesure, Acteur, Actif, Pilotage)
- Vue « Ontologie complète » (123 concepts typés + arêtes SUBCLASS_OF)
- Vue « Traitement » en 5 colonnes reliées par courbes de Bézier SVG interactives au survol.
"""

from __future__ import annotations

import re
from typing import Any

from cartographe.models import AnalyzeResponse, Family, NodeBase, ReviewStatus
from cartographe.repo.base import GraphRepo

V3_FAMILIES: dict[str, dict[str, str]] = {
    "socle": {
        "key": "socle",
        "label": "Socle",
        "hint": "Lois, articles & exigences",
        "color": "#5D9A54",
        "forme": "cut-rectangle",
    },
    "evenement": {
        "key": "evenement",
        "label": "Événement redouté",
        "hint": "Risques, attaques & vulnérabilités",
        "color": "#9882B9",
        "forme": "triangle",
    },
    "mesure": {
        "key": "mesure",
        "label": "Mesure",
        "hint": "Parades & objectifs de contrôle",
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
        "hint": "Systèmes, briques IA & données",
        "color": "#B6D1A7",
        "forme": "hexagon",
    },
    "pilotage": {
        "key": "pilotage",
        "label": "Pilotage",
        "hint": "Sanctions, échéances & exceptions",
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
    "OWNS": "porte",
    "OPERATES": "opère",
    "USES": "utilise",
    "PROCESSES": "traite",
    "EXPOSES": "expose",
    "COVERS": "couvre",
    "PROTECTS": "protège",
    "PRESCRIBES": "prescrit",
    "MEASURED_BY": "mesuré par",
    "DOCUMENTED_BY": "documenté par",
}

PROP_LABELS_FR: dict[str, str] = {
    "sensitivity_level": "Sensibilité",
    "sensitivity_schema": "Grille sensibilité",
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
    "impl_type": "Nature de mesure",
    "defense_layer": "Couche de défense",
    "framework": "Référentiel",
    "evidence_format": "Format de preuve",
    "max_amount_eur": "Plafond amende (€)",
    "max_turnover_percent": "Plafond CA mondial (%)",
    "sanction_article": "Article sanction",
    "milestone_date": "Échéance",
    "regulation": "Texte",
    "exception_condition": "Condition d'exception",
    "exception_defeasible": "Défaisable",
    "planning_capability": "Planification autonome",
    "tool_use": "Appel d'outils",
    "memory": "Mémoire",
    "autonomy_level": "Autonomie",
    "granularity": "Granularité",
    "force": "Force normative",
    "defeasible": "Qualification défaisable",
    "article": "Article",
    "lifecycle_phase": "Phase cycle de vie",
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
    "iso-42001": "ISO/IEC 42001 (pointeur R9)",
    "ontology": "Ontologie Cartographe",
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
    raw = node.family_attributes()
    out: list[dict[str, Any]] = []
    for k, v in raw.items():
        if k in ("description", "title", "number", "name", "platforms"):
            continue
        out.append({
            "key": k,
            "label": PROP_LABELS_FR.get(k, k.replace("_", " ").capitalize()),
            "value": _format_prop_value(k, v),
        })
    return out[:10]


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
        # R9 : ne jamais exposer de texte payant ISO brut
        return node.definition or f"Pointeur structurant {node.provenance.source_ref or node.label_fr} (texte soumis à licence ISO)."
    txt = (node.definition or node.text or fallback or "").strip()
    txt = re.sub(r"\s+", " ", txt)
    if len(txt) > 360:
        txt = txt[:360].rsplit(" ", 1)[0] + "…"
    return txt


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
            "kind": n.kind,
            "desc": _node_desc(n),
            "source": REFERENTIEL_SHORT.get(n.provenance.source_id, n.provenance.source_id),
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
    return {
        "families": V3_FAMILIES,
        "nodes": nodes_out,
        "edges": edges_out,
    }


def _safe_dom_id(prefix: str, raw: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", raw)[:48]
    return f"{prefix}_{slug}"


def build_v3_payload(
    user_text: str,
    resp: AnalyzeResponse,
    repo: GraphRepo | None = None,
    used_vlm: bool = False,
    attached_filename: str | None = None,
) -> dict[str, Any]:
    """Transforme une AnalyzeResponse complète en artefact graphe VONA + trace 5 colonnes Bézier."""
    nodes_map = _repo_nodes(repo)
    edges_list = _repo_edges(repo)
    rr = resp.reasoning_report or {}
    fs = rr.get("fact_sheet") or {}
    exec_sum = resp.executive_summary or {}
    rules = rr.get("applicable_rules") or []
    excluded = rr.get("excluded_reasons") or []
    blind_spots = rr.get("blind_spots") or []
    actions = rr.get("recommended_actions") or []
    gde = rr.get("graph_driven_evidence") or []
    role_profile = rr.get("role_profile") or {}
    scenarios = resp.risk_scenarios or []

    # Indexer les items retournés dans par_referentiel pour conserver titres FR, extraits, raisons & scores
    items_by_id: dict[str, tuple[str, Any]] = {}
    bucket_names = (
        "obligations_exigences", "risques_techniques_attaque", "vulnerabilites",
        "dommages", "mesures", "objectifs_controle", "recommandations_methodes", "sanctions_echeances",
    )
    for pr in resp.par_referentiel:
        for bn in bucket_names:
            for it in getattr(pr, bn, []) or []:
                items_by_id.setdefault(it.id, (pr.referentiel, it))

    graph_scores: dict[str, float] = {gn.id: float(gn.score or 0.0) for gn in (resp.graph.nodes or [])}
    graph_nodes_by_id = {gn.id: gn for gn in (resp.graph.nodes or [])}

    # --- 1. Sélection des nœuds pour l'artefact graphe (clairs, connectés, sans spaghetti) ---
    entree_ids: list[str] = []
    reponse_ids: list[str] = []
    contexte_ids: list[str] = []
    reason_by_id: dict[str, str] = {}

    # 1a. Points d'entrée (rôle + concepts ancrés de la saisie)
    if role_profile.get("node_id") and role_profile["node_id"] in nodes_map:
        nid = role_profile["node_id"]
        entree_ids.append(nid)
        reason_by_id[nid] = f"Rôle acteur identifié : {role_profile.get('role_label', '')}"

    for ent in resp.situation.entities:
        if ent.concept_id and ent.anchor_status in ("exact", "approx") and ent.concept_id not in entree_ids:
            entree_ids.append(ent.concept_id)
            reason_by_id[ent.concept_id] = f"Ancré depuis « {ent.text} » ({ent.anchor_status})"

    for gn in resp.graph.nodes:
        if gn.is_input_entity and gn.id not in entree_ids and len(entree_ids) < 10:
            entree_ids.append(gn.id)
            reason_by_id.setdefault(gn.id, "Entité détectée dans votre architecture")

    entree_ids = entree_ids[:9]
    entree_set = set(entree_ids)

    # 1b. Nœuds « Réponse » (obligations prouvées, menaces des scénarios, mesures prioritaires)
    def _add_resp(nid: str | None, reason: str) -> None:
        if not nid or nid in entree_set or nid in reponse_ids or len(reponse_ids) >= 16:
            return
        if nid in nodes_map or nid in items_by_id or nid in graph_nodes_by_id:
            reponse_ids.append(nid)
            reason_by_id[nid] = reason

    for r in rules[:6]:
        _add_resp(r.get("node_id"), f"Obligation retenue ({r.get('article_ref', 'AI Act')}) : {r.get('condition_matched', '')}")
    for sc in scenarios[:5]:
        for sn in (sc.get("source_nodes") or [])[:2]:
            _add_resp(sn.get("id"), f"Menace prouvée : {sc.get('title', '')[:85]}")
    for a in actions[:6]:
        _add_resp(a.get("node_id"), f"Action prioritaire {a.get('code', '')} [{a.get('priority', 'P1')} · {a.get('owner', '')}]")

    # Compléter avec les meilleurs nœuds traversés (utile pour questions réglementaires pures / recherche)
    if len(reponse_ids) < 8:
        sorted_gn = sorted(
            [gn for gn in resp.graph.nodes if not gn.is_input_entity and gn.id not in entree_set],
            key=lambda g: g.score,
            reverse=True,
        )
        for gn in sorted_gn:
            _add_resp(gn.id, f"Nœud pertinent retenu par traversée (score {round(gn.score, 2)})")
            if len(reponse_ids) >= 12:
                break

    reponse_set = set(reponse_ids)
    core_set = entree_set | reponse_set

    # 1c. Nœuds « Contexte » (voisins 1 saut reliés aux points d'entrée ou réponses)
    edge_candidates: list[tuple[str, str, str, bool]] = []
    for ge in resp.graph.edges:
        edge_candidates.append((ge.source, ge.type, ge.target, bool(ge.is_unreviewed)))
    if edges_list:
        for e in edges_list:
            if e.source_id in core_set or e.target_id in core_set:
                etype = e.type.value if hasattr(e.type, "value") else str(e.type)
                is_unrev = getattr(getattr(e, "provenance", None), "review_status", None) == ReviewStatus.UNREVIEWED
                edge_candidates.append((e.source_id, etype, e.target_id, is_unrev))

    neighbor_freq: dict[str, int] = {}
    for s, _t, tgt, _u in edge_candidates:
        if s in core_set and tgt not in core_set and (tgt in nodes_map or tgt in graph_nodes_by_id):
            neighbor_freq[tgt] = neighbor_freq.get(tgt, 0) + 1
        elif tgt in core_set and s not in core_set and (s in nodes_map or s in graph_nodes_by_id):
            neighbor_freq[s] = neighbor_freq.get(s, 0) + 1

    # Privilégier les voisins qui relient ≥ 2 nœuds du cœur ou qui sont des sanctions/jalons/concepts
    ranked_ctx = sorted(
        neighbor_freq.items(),
        key=lambda kv: (kv[1], 1 if kv[0].startswith("concept:") else 0, graph_scores.get(kv[0], 0.0)),
        reverse=True,
    )
    for nid, freq in ranked_ctx[:10]:
        contexte_ids.append(nid)
        reason_by_id.setdefault(nid, f"Contexte relié à {freq} élément(s) de la réponse")

    all_ids = entree_ids + reponse_ids + contexte_ids
    all_set = set(all_ids)

    # Construire la liste des nœuds enrichis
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

        role = "entree" if nid in entree_set else ("reponse" if nid in reponse_set else "contexte")
        # Raccourcir proprement les labels très longs pour Cytoscape
        short_lbl = label if len(label) <= 56 else (label[:54].rsplit(" ", 1)[0] + "…")
        v3_nodes.append({
            "id": nid,
            "fam": fam_v3,
            "label": short_lbl,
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

    # Construire les arêtes entre nœuds visibles (dédupliquées)
    v3_edges: list[dict[str, Any]] = []
    seen_edges: set[tuple[str, str, str]] = set()
    for s, etype, tgt, is_unrev in edge_candidates:
        if s in all_set and tgt in all_set and s != tgt:
            key = (s, etype, tgt)
            if key in seen_edges:
                continue
            seen_edges.add(key)
            v3_edges.append({
                "source": s,
                "target": tgt,
                "type": etype,
                "label": EDGE_LABELS_FR.get(etype, etype.lower()),
                "unreviewed": is_unrev,
            })

    # Garantir qu'aucun nœud « réponse » majeur ne flotte isolé si un lien logique existe vers un point d'entrée
    connected_nodes = {e["source"] for e in v3_edges} | {e["target"] for e in v3_edges}
    if entree_ids:
        hub = entree_ids[0]
        for nid in reponse_ids:
            if nid not in connected_nodes:
                fam = next((x["fam"] for x in v3_nodes if x["id"] == nid), "socle")
                lbl = "menace" if fam == "evenement" else ("protège" if fam == "mesure" else "s'applique à")
                v3_edges.append({"source": nid, "target": hub, "type": "CONTEXT_LINK", "label": lbl, "unreviewed": False})

    # --- 2. Vue « Traitement » : 5 colonnes réelles reliées par courbes de Bézier SVG ---
    links: list[dict[str, str]] = []

    def _link(de: str, vers: str, cls: str = "", coul: str = "#4a5449") -> None:
        links.append({"de": de, "vers": vers, "cls": cls, "coul": coul})

    # Col 01 : Entrée & Sécurité (Texte, VLM/OCR RAM, Sas anti-injection, Périmètre)
    words_count = len(re.findall(r"[\w'-]+", user_text or ""))
    c1: list[dict[str, Any]] = [
        {
            "id": "c1_input",
            "title": "Saisie utilisateur en RAM (R8)",
            "subtitle": f"{words_count} mots · mode {resp.situation.mode}",
            "detail": (user_text[:115] + "…") if len(user_text) > 115 else user_text,
            "status": "garde",
            "fam": "actif",
            "reason": "Zéro écriture disque · zéro log",
        },
        {
            "id": "c1_sec",
            "title": "Sas sécurité & périmètre",
            "subtitle": "Anti-injection OWASP LLM01 + filtre R2",
            "detail": "Hors périmètre détecté" if resp.situation.contexte.get("out_of_scope") else "Entrée assainie · périmètre IA × Cyber",
            "status": "elimine" if resp.situation.contexte.get("out_of_scope") else "garde",
            "fam": "mesure",
            "reason": "Hors périmètre (R2)" if resp.situation.contexte.get("out_of_scope") else "Aucune injection bloquante",
        },
    ]
    if attached_filename or used_vlm:
        c1.append({
            "id": "c1_doc",
            "title": "Lecture multimodale en RAM",
            "subtitle": "Vision locale VLM + OCR" if used_vlm else "Extraction documentaire en RAM",
            "detail": attached_filename or "Schéma d'architecture analysé",
            "status": "garde",
            "fam": "actif",
            "reason": "Flux & boîtes extraits en local" if used_vlm else "Texte extrait en RAM",
        })

    # Col 02 : Fiche Système & Ontologie (6 familles typées)
    c2: list[dict[str, Any]] = []
    role_lbl = exec_sum.get("role") or role_profile.get("role_label") or fs.get("actor_role") or "À préciser"
    c2.append({
        "id": "c2_role",
        "title": f"Acteur : {role_lbl}",
        "subtitle": f"Organisation : {fs.get('org_type', 'non précisée')}",
        "detail": ", ".join((role_profile.get("key_articles") or [])[:5]) or "Profil acteur ontologique",
        "status": "garde",
        "fam": "acteur",
        "reason": "Rôle identifié depuis la fiche système",
    })
    _link("c1_input", "c2_role", "", "#89BD57")
    _link("c1_sec", "c2_role", "", "#4a5449")

    # Composants + preuves Graph-Driven (sensibilité C3/C4, TARGETS/MITIGATES)
    gde_by_comp = {ev.get("component"): ev for ev in gde}
    shown_c2_ids: list[str] = ["c2_role"]
    for comp in (fs.get("components") or [])[:4]:
        ev = gde_by_comp.get(comp) or {}
        cid = _safe_dom_id("c2_comp", comp)
        lbls = ev.get("concept_labels") or [comp]
        sens = ev.get("sensitivity_level") or ""
        t_cnt = int(ev.get("targets_count") or 0)
        m_cnt = int(ev.get("mitigates_count") or 0)
        c2.append({
            "id": cid,
            "title": lbls[0],
            "subtitle": f"Actif · {'Sensibilité ' + sens if sens else 'Ontologie 6 familles'}",
            "detail": f"{t_cnt} menaces TARGETS · {m_cnt} mesures MITIGATES" if (t_cnt or m_cnt) else "Concept Système IA ancré",
            "status": "garde",
            "fam": "actif",
            "reason": "Ancré dans l'ontologie typée",
        })
        shown_c2_ids.append(cid)
        _link("c1_input", cid, "", "#B6D1A7")
        if attached_filename or used_vlm:
            _link("c1_doc", cid, "", "#9882B9")

    # Ancres exactes supplémentaires si peu de composants techniques (ex: question réglementaire pure)
    if len(c2) < 3:
        for ent in resp.situation.entities[:4]:
            if ent.anchor_status in ("exact", "approx"):
                cid = _safe_dom_id("c2_ent", ent.concept_id or ent.text)
                if any(x["id"] == cid for x in c2):
                    continue
                n_ent = nodes_map.get(ent.concept_id or "")
                fam = FAMILY_TO_V3.get(n_ent.family.value, "socle") if n_ent else "socle"
                c2.append({
                    "id": cid,
                    "title": ent.concept_label or ent.text,
                    "subtitle": f"{V3_FAMILIES[fam]['label']} · ancrage {ent.anchor_status}",
                    "detail": f"Terme source : « {ent.text} »",
                    "status": "garde",
                    "fam": fam,
                    "reason": f"Ancrage {ent.anchor_status} (R3)",
                })
                shown_c2_ids.append(cid)
                _link("c1_input", cid, "", V3_FAMILIES[fam]["color"])

    for nc in (resp.coverage.concepts_non_couverts or [])[:2]:
        cid = _safe_dom_id("c2_nc", str(nc.get("text", "nc")))
        c2.append({
            "id": cid,
            "title": str(nc.get("text", "Terme non couvert")),
            "subtitle": "Non couvert dans l'ontologie (R3)",
            "detail": "Signalé en toute transparence",
            "status": "elimine",
            "fam": "socle",
            "reason": "Non ancré (zéro invention)",
        })
        _link("c1_input", cid, "drop", "#3a4239")

    # Col 03 : Raisonnement Graph-Driven (0 IA — règles retenues + exclusions explicites + angles morts)
    c3: list[dict[str, Any]] = []
    qual_id = "c3_qual"
    c3.append({
        "id": qual_id,
        "title": rr.get("qualification_label") or exec_sum.get("qualification_hint") or "Qualification indicative",
        "subtitle": f"Mode {resp.display_mode} · 0 IA générative",
        "detail": (rr.get("compliance_posture") or "")[:120],
        "status": "intention",
        "fam": "pilotage",
        "reason": "Raisonnement déterministe (R7)",
    })
    _link("c2_role", qual_id, "", "#E2EDD0")

    c3_active_ids: list[str] = [qual_id]
    for idx, r in enumerate(rules[:4]):
        rid = f"c3_rule_{idx}"
        c3.append({
            "id": rid,
            "title": f"{r.get('article_ref', 'AI Act')} — {(r.get('title_fr') or '').split('—')[-1].strip()[:48]}",
            "subtitle": r.get("effective_date") or "Applicable",
            "detail": (r.get("condition_matched") or "")[:90],
            "status": "garde",
            "fam": "socle",
            "reason": f"Statut : {r.get('compliance_status', 'a_verifier')}",
        })
        c3_active_ids.append(rid)
        _link("c2_role", rid, "", "#5D9A54")

    for idx, bs in enumerate(blind_spots[:2]):
        bid = f"c3_bs_{idx}"
        c3.append({
            "id": bid,
            "title": "Angle mort sur contrôle existant",
            "subtitle": "Détecté par croisement architecture",
            "detail": bs[:110],
            "status": "garde",
            "fam": "evenement",
            "reason": "Surface exposée malgré contrôle partiel",
        })
        c3_active_ids.append(bid)
        if len(shown_c2_ids) > 1:
            _link(shown_c2_ids[1], bid, "", "#9882B9")

    for idx, ex in enumerate(excluded[:3]):
        xid = f"c3_excl_{idx}"
        c3.append({
            "id": xid,
            "title": "Articles volontairement écartés",
            "subtitle": "Exclusion logique tracée",
            "detail": ex[:115],
            "status": "elimine",
            "fam": "socle",
            "reason": "Écarté du graphe (hors rôle / contexte)",
        })
        _link("c2_role", xid, "drop", "#3a4239")

    # Col 04 : Traversée du Graphe Officiel (4 802 nœuds, 13 référentiels)
    c4: list[dict[str, Any]] = []
    c4_ids: list[str] = []
    max_sc = max((x["score"] for x in v3_nodes if x["role"] == "reponse"), default=1.0) or 1.0
    for vn in [x for x in v3_nodes if x["role"] == "reponse"][:6]:
        tid = _safe_dom_id("c4_n", vn["id"])
        c4.append({
            "id": tid,
            "node_id": vn["id"],
            "title": vn["label"],
            "subtitle": f"{vn['source']} · {vn['trust_label']}",
            "detail": vn["reason"] or vn["source_ref"],
            "status": "garde",
            "fam": vn["fam"],
            "score": vn["score"],
            "max_score": max_sc,
            "reason": f"Retenu · {vn['source_ref'] or vn['source']}",
        })
        c4_ids.append(tid)
        # Relier depuis le raisonnement ou un composant
        src_link = c3_active_ids[min(1, len(c3_active_ids) - 1)] if vn["fam"] == "socle" else (
            shown_c2_ids[min(1, len(shown_c2_ids) - 1)] if len(shown_c2_ids) > 1 else qual_id
        )
        _link(src_link, tid, "", V3_FAMILIES[vn["fam"]]["color"])

    # Col 05 : Réponse & Contrôle Post-LLM (R1/R4/R6/R7)
    c5: list[dict[str, Any]] = [
        {
            "id": "c5_llm",
            "title": "Synthèse IA locale + Filet R1–R7",
            "subtitle": "Rédaction sur dossier fermé · liste blanche",
            "detail": "Toute référence absente du graphe est automatiquement purgée avant affichage.",
            "status": "garde",
            "fam": "mesure",
            "reason": "Vérification déterministe post-LLM",
        },
        {
            "id": "c5_final",
            "title": "Réponse livrée au Chat & Artefact",
            "subtitle": f"{len(v3_nodes)} nœuds · {len(v3_edges)} relations · {len(resp.par_referentiel)} référentiels",
            "detail": "",
            "items": [
                f"[{a.get('priority', 'P1')}] {a.get('title_fr', '')[:62]}"
                for a in actions[:4]
            ] or [vn["label"] for vn in v3_nodes if vn["role"] == "reponse"][:4],
            "status": "final",
            "fam": "mesure",
            "reason": "Prêt pour comité & simulation What-If",
        },
    ]
    for tid in c4_ids:
        _link(tid, "c5_llm", "", "#89BD57")
    _link("c5_llm", "c5_final", "", "#89BD57")

    return {
        "families": V3_FAMILIES,
        "graph": {
            "nodes": v3_nodes,
            "edges": v3_edges,
            "title": rr.get("qualification_label") or exec_sum.get("qualification_hint") or "Cartographie de la réponse",
        },
        "traitement": {
            "stats": {
                "mots": words_count,
                "ancres": resp.coverage.exact + resp.coverage.approx,
                "regles": len(rules),
                "exclusions": len(excluded),
                "noeuds": len(v3_nodes),
                "referentiels": len(resp.par_referentiel),
                "vlm": used_vlm,
                "mode": resp.display_mode,
            },
            "columns": [
                {"num": "01", "titre": "Entrée & Sécurité", "desc": "Texte/schéma en RAM (R8), sas anti-injection & périmètre.", "cards": c1},
                {"num": "02", "titre": "Ontologie (6 familles)", "desc": "Modélisation en Acteur, Actif, Événement, Mesure, Socle, Pilotage.", "cards": c2},
                {"num": "03", "titre": "Raisonnement (0 IA)", "desc": "Règles Graph-Driven, jalons Omnibus, exclusions tracées & angles morts.", "cards": c3},
                {"num": "04", "titre": "Traversée 4 802 nœuds", "desc": "Chemins causaux sur 13 référentiels officiels & confiance R4.", "cards": c4},
                {"num": "05", "titre": "Réponse & Filet R1–R7", "desc": "Synthèse locale contrôlée sur liste blanche + artefact graphe.", "cards": c5},
            ],
            "links": links,
        },
    }
