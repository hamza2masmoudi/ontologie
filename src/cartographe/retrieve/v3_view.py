"""src/cartographe/retrieve/v3_view.py — Adaptateur V3 épuré.

Aligne la sortie du moteur déterministe & Graph-Driven (4 802 nœuds, 13 référentiels,
VLM/OCR RAM, Qwen3.5 + filet anti-hallucination R1-R9) sur l'expérience visuelle minimaliste V2 :
- Graphe artefact aéré (12–18 nœuds à fort signal, 6 familles VONA)
- Vue « Ontologie complète » (123 concepts typés)
- Vue « Traitement » granulaire en 5 colonnes reliées par courbes de Bézier :
  01 Découpage (mots réels) → 02 Normalisation → 03 Correspondance & Règles (dont exclusions)
  → 04 Parcours du graphe (1–2 sauts) → 05 Réponse & Contrôle post-LLM.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from cartographe.models import AnalyzeResponse, Family, NodeBase, ReviewStatus
from cartographe.repo.base import GraphRepo

V3_FAMILIES: dict[str, dict[str, str]] = {
    "socle": {
        "key": "socle",
        "label": "Socle",
        "hint": "Lois & exigences",
        "color": "#5D9A54",
        "forme": "cut-rectangle",
    },
    "evenement": {
        "key": "evenement",
        "label": "Événement redouté",
        "hint": "Risques & vulnérabilités",
        "color": "#9882B9",
        "forme": "triangle",
    },
    "mesure": {
        "key": "mesure",
        "label": "Mesure",
        "hint": "Parades & contrôles",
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
        "hint": "Systèmes IA & données",
        "color": "#B6D1A7",
        "forme": "hexagon",
    },
    "pilotage": {
        "key": "pilotage",
        "label": "Pilotage",
        "hint": "Sanctions & échéances",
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
    "mitigable": "Atténuable",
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

STOPWORDS_FR = {
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "et", "ou", "en", "au", "aux",
    "a", "à", "par", "pour", "sur", "dans", "avec", "sans", "sous", "vers", "chez", "ce", "cet",
    "cette", "ces", "son", "sa", "ses", "notre", "nos", "votre", "vos", "mon", "ma", "mes",
    "je", "tu", "il", "elle", "nous", "vous", "ils", "elles", "on", "qui", "que", "quoi", "dont",
    "est", "sont", "sommes", "avons", "avez", "ont", "fait", "faire", "peut", "peuvent", "etre",
    "être", "si", "mais", "donc", "car", "ni", "ne", "pas", "plus", "très", "tres", "aussi",
    "ainsi", "qu", "quel", "quels", "quelle", "quelles", "comment", "pourquoi", "quand", "ya",
    "estce", "tout", "tous", "toute", "toutes", "propre", "deja", "déjà", "place", "cela", "ca",
    "ça", "comme", "via", "entre", "leurs", "leur", "meme", "même", "autres", "autre", "afin",
}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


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


def build_v3_payload(
    user_text: str,
    resp: AnalyzeResponse,
    repo: GraphRepo | None = None,
    used_vlm: bool = False,
    attached_filename: str | None = None,
) -> dict[str, Any]:
    """Produit un artefact graphe aéré (12–18 nœuds) + la trace granulaire 5 colonnes (façon v2)."""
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

    # --- 1. Sélection aérée du graphe artefact (max ~17 nœuds lisibles : 5 entrées, 8 réponses, 4 contexte) ---
    entree_ids: list[str] = []
    reponse_ids: list[str] = []
    contexte_ids: list[str] = []
    reason_by_id: dict[str, str] = {}

    if role_profile.get("node_id") and role_profile["node_id"] in nodes_map:
        nid = role_profile["node_id"]
        entree_ids.append(nid)
        reason_by_id[nid] = f"Rôle détecté : {role_profile.get('role_label', '')}"

    for ent in resp.situation.entities:
        if ent.concept_id and ent.anchor_status in ("exact", "approx") and ent.concept_id not in entree_ids:
            entree_ids.append(ent.concept_id)
            reason_by_id[ent.concept_id] = f"Terme « {ent.text} » ({ent.anchor_status})"
        if len(entree_ids) >= 5:
            break

    entree_set = set(entree_ids)

    def _add_resp(nid: str | None, reason: str, cap: int = 9) -> None:
        if not nid or nid in entree_set or nid in reponse_ids or len(reponse_ids) >= cap:
            return
        if nid in nodes_map or nid in items_by_id or nid in graph_nodes_by_id:
            reponse_ids.append(nid)
            reason_by_id[nid] = reason

    for r in rules[:3]:
        _add_resp(r.get("node_id"), f"Obligation {r.get('article_ref', 'AI Act')} · {r.get('effective_date') or 'applicable'}")
    for sc in scenarios[:3]:
        sn0 = (sc.get("source_nodes") or [None])[0]
        if sn0:
            _add_resp(sn0.get("id"), f"Risque prouvé : {sc.get('title', '')[:75]}")
    for a in actions[:3]:
        _add_resp(a.get("node_id"), f"Mesure {a.get('priority', 'P1')} ({a.get('owner', '')})")

    if len(reponse_ids) < 6:
        for gn in sorted(
            [g for g in resp.graph.nodes if not g.is_input_entity and g.id not in entree_set],
            key=lambda g: g.score,
            reverse=True,
        ):
            _add_resp(gn.id, f"Retenu par parcours du graphe (score {round(gn.score, 2)})")
            if len(reponse_ids) >= 8:
                break

    reponse_set = set(reponse_ids)
    core_set = entree_set | reponse_set

    edge_candidates: list[tuple[str, str, str, bool]] = [
        (ge.source, ge.type, ge.target, bool(ge.is_unreviewed)) for ge in resp.graph.edges
    ]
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

    for nid, freq in sorted(
        neighbor_freq.items(),
        key=lambda kv: (kv[1], 1 if kv[0].startswith("concept:") else 0, graph_scores.get(kv[0], 0.0)),
        reverse=True,
    )[:4]:
        contexte_ids.append(nid)
        reason_by_id.setdefault(nid, f"Relié à {freq} nœud(s) de la réponse")

    all_ids = entree_ids + reponse_ids + contexte_ids
    all_set = set(all_ids)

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
        short_lbl = label if len(label) <= 44 else (label[:42].rsplit(" ", 1)[0] + "…")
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

    connected_nodes = {e["source"] for e in v3_edges} | {e["target"] for e in v3_edges}
    if entree_ids:
        hub = entree_ids[0]
        for nid in reponse_ids:
            if nid not in connected_nodes:
                fam = next((x["fam"] for x in v3_nodes if x["id"] == nid), "socle")
                lbl = "menace" if fam == "evenement" else ("protège" if fam == "mesure" else "s'applique à")
                v3_edges.append({"source": nid, "target": hub, "type": "CONTEXT_LINK", "label": lbl, "unreviewed": False})

    # Puces cliquables clés pour le chat (inline, style v2 minimaliste)
    key_chips = [
        {
            "id": vn["id"],
            "label": vn["label"],
            "fam": vn["fam"],
            "color": V3_FAMILIES[vn["fam"]]["color"],
            "role": vn["role"],
        }
        for vn in v3_nodes
        if vn["role"] == "reponse"
    ][:6]

    # --- 2. Vue « Traitement » granulaire façon v2 : 5 colonnes reliées mot → concept → règle → graphe → réponse ---
    links: list[dict[str, str]] = []

    def _link(de: str, vers: str, cls: str = "", coul: str = "#4a5449") -> None:
        links.append({"de": de, "vers": vers, "cls": cls, "coul": coul})

    # Extraire les vrais mots de la saisie utilisateur (hors bloc document joint long)
    prompt_head = user_text.split("\n\n[Support d'architecture joint")[0].strip()
    raw_words = re.findall(r"[\wÀ-ÿ'-]+", prompt_head)[:26]

    # Indexer les termes reconnus depuis les entités ancrées + composants + rôle
    anchor_lookup: list[tuple[str, str, str, str]] = []  # (norm_term, concept_id, label, origin)
    for ent in resp.situation.entities:
        if ent.concept_id and ent.anchor_status in ("exact", "approx"):
            anchor_lookup.append((_norm(ent.text), ent.concept_id, ent.concept_label or ent.text, ent.anchor_status))
    for ev in gde:
        lbl = (ev.get("concept_labels") or [ev.get("component", "")])[0]
        for kw in re.findall(r"[a-z0-9]+", _norm(f"{ev.get('component','')} {lbl}")):
            if len(kw) >= 3:
                anchor_lookup.append((kw, ev.get("component", ""), lbl, "ontologie"))

    # Col 01 : Découpage (vrais mots de la question + badge VLM si schéma joint)
    c1: list[dict[str, Any]] = []
    c2: list[dict[str, Any]] = []
    c2_by_target: dict[str, str] = {}  # target_label -> c2 card id
    kept_tokens = 0

    if attached_filename or used_vlm:
        c1.append({
            "id": "j_doc",
            "kind": "token",
            "title": f"📎 {attached_filename or 'Schéma joint'}",
            "status": "garde",
            "fam": "actif",
            "subtitle": "VLM + OCR en RAM (R8)" if used_vlm else "Extrait en RAM (R8)",
        })
        c2.append({
            "id": "n_doc",
            "title": "Schéma d'architecture analysé",
            "origin": "VLM" if used_vlm else "OCR",
            "subtitle": "Composants & flux lecture/écriture" if used_vlm else "Libellés extraits",
            "status": "garde",
            "fam": "actif",
        })
        _link("j_doc", "n_doc", "", "#9882B9")

    seen_norm: set[str] = set()
    for i, w in enumerate(raw_words):
        nw = _norm(w)
        is_stop = len(nw) < 3 or nw in STOPWORDS_FR
        jid = f"j_{i}"
        c1.append({
            "id": jid,
            "kind": "token",
            "title": w,
            "status": "vide" if is_stop else "token",
            "fam": "actif",
        })
        if is_stop or nw in seen_norm:
            continue
        seen_norm.add(nw)
        # Chercher une correspondance dans l'ontologie / la fiche système
        matched = None
        for term, cid, clbl, orig in anchor_lookup:
            if nw == term or (len(nw) >= 4 and (nw in term.split() or term in nw)):
                matched = (cid, clbl, orig)
                break
        nid_c2 = f"n_{i}"
        if matched:
            kept_tokens += 1
            cid_ref, clbl, orig = matched
            c2.append({
                "id": nid_c2,
                "title": f"{w} → {clbl}",
                "origin": orig,
                "status": "garde",
                "fam": "actif",
            })
            c2_by_target.setdefault(cid_ref, nid_c2)
            c2_by_target.setdefault(_norm(clbl), nid_c2)
            _link(jid, nid_c2, "", "#89BD57")
        elif len(c2) < 12:
            c2.append({
                "id": nid_c2,
                "title": w,
                "origin": "ignoré",
                "subtitle": "hors vocabulaire ontologique",
                "status": "elimine",
                "fam": "socle",
            })
            _link(jid, nid_c2, "drop", "#3a4239")

    if not c2:
        c2.append({"id": "n_0", "title": "Contexte analysé", "origin": "règles", "status": "garde", "fam": "actif"})

    first_active_c2 = next((x["id"] for x in c2 if x["status"] == "garde"), c2[0]["id"])

    # Col 03 : Correspondance Ontologie & Règles Graph-Driven (dont exclusions explicites !)
    c3: list[dict[str, Any]] = []
    c3_active: list[str] = []
    for vn in [x for x in v3_nodes if x["role"] == "entree"][:4]:
        cid = _safe_dom_id("c3_e", vn["id"])
        c3.append({
            "id": cid,
            "node_id": vn["id"],
            "title": vn["label"],
            "subtitle": f"{V3_FAMILIES[vn['fam']]['label']} · point d'entrée",
            "status": "garde",
            "fam": vn["fam"],
            "score": vn["score"] or 1.0,
            "max_score": 1.0,
            "reason": vn["reason"] or "Ancré dans l'ontologie",
        })
        c3_active.append(cid)
        src_c2 = c2_by_target.get(vn["id"]) or c2_by_target.get(_norm(vn["label"])) or first_active_c2
        _link(src_c2, cid, "", V3_FAMILIES[vn["fam"]]["color"])

    for idx, r in enumerate(rules[:3]):
        rid = f"c3_r_{idx}"
        c3.append({
            "id": rid,
            "node_id": r.get("node_id") or "",
            "title": f"{r.get('article_ref', 'AI Act')} — {(r.get('title_fr') or '').split('—')[-1].strip()[:40]}",
            "subtitle": r.get("effective_date") or "Règle Graph-Driven",
            "status": "garde",
            "fam": "socle",
            "reason": r.get("condition_matched", "")[:70],
        })
        c3_active.append(rid)
        _link(first_active_c2, rid, "", "#5D9A54")

    for idx, ex in enumerate(excluded[:2]):
        xid = f"c3_x_{idx}"
        c3.append({
            "id": xid,
            "title": "Écarté par règle de rôle",
            "subtitle": ex[:95],
            "status": "elimine",
            "fam": "socle",
            "reason": "Exclu (hors rôle)",
        })
        _link(first_active_c2, xid, "drop", "#3a4239")

    # Col 04 : Parcours du graphe (1–2 sauts sur les 4 802 nœuds / 13 référentiels)
    c4: list[dict[str, Any]] = []
    c4_ids: list[str] = []
    resp_nodes = [x for x in v3_nodes if x["role"] == "reponse"][:6]
    max_sc = max((x["score"] for x in resp_nodes), default=1.0) or 1.0
    for idx, vn in enumerate(resp_nodes):
        tid = _safe_dom_id("c4_n", vn["id"])
        c4.append({
            "id": tid,
            "node_id": vn["id"],
            "title": vn["label"],
            "subtitle": f"{vn['source']} · {vn['trust_label']}",
            "status": "garde",
            "fam": vn["fam"],
            "score": vn["score"],
            "max_score": max_sc,
            "reason": vn["reason"] or vn["source_ref"],
        })
        c4_ids.append(tid)
        parent_c3 = c3_active[idx % len(c3_active)] if c3_active else first_active_c2
        _link(parent_c3, tid, "", V3_FAMILIES[vn["fam"]]["color"])

    # Col 05 : Réponse & Filet anti-hallucination
    c5: list[dict[str, Any]] = [
        {
            "id": "c5_final",
            "title": "Réponse envoyée au chat",
            "subtitle": f"Artefact : {len(v3_nodes)} nœuds · {len(v3_edges)} relations · {len(resp.par_referentiel)} référentiels",
            "items": [vn["label"] for vn in resp_nodes[:5]],
            "status": "final",
            "fam": "mesure",
            "reason": "Synthèse locale contrôlée sur liste blanche (R1–R7)",
        }
    ]
    for tid in c4_ids:
        _link(tid, "c5_final", "", "#89BD57")

    return {
        "families": V3_FAMILIES,
        "key_chips": key_chips,
        "excluded_note": excluded[0] if excluded else "",
        "graph": {
            "nodes": v3_nodes,
            "edges": v3_edges,
            "title": rr.get("qualification_label") or exec_sum.get("qualification_hint") or "Graphe de la réponse",
        },
        "traitement": {
            "stats": {
                "mots": len(raw_words),
                "termes": kept_tokens,
                "ancres": resp.coverage.exact + resp.coverage.approx,
                "regles": len(rules),
                "exclusions": len(excluded),
                "noeuds": len(v3_nodes),
                "vlm": used_vlm,
            },
            "columns": [
                {"num": "01", "titre": "Découpage", "desc": "Mots de la question (mots vides écartés) et schéma en RAM.", "cards": c1},
                {"num": "02", "titre": "Normalisation", "desc": "Rapprochement vers l'ontologie 6 familles & fiche système.", "cards": c2},
                {"num": "03", "titre": "Ontologie & Règles", "desc": "Points d'entrée, règles AI Act Omnibus & exclusions de rôle.", "cards": c3},
                {"num": "04", "titre": "Parcours du graphe", "desc": "1–2 sauts sur 4 802 nœuds (13 référentiels) & confiance R4.", "cards": c4},
                {"num": "05", "titre": "Réponse", "desc": "Synthèse locale contrôlée (liste blanche R1–R7) + graphe.", "cards": c5},
            ],
            "links": links,
        },
    }
