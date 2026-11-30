"""src/cartographe/retrieve/assemble.py — Assemblage de la réponse API (§1 & §5.5).

- Regroupe les résultats PAR RÉFÉRENTIEL et version dans les 8 listes typées.
- Génère des phrases de pertinence par gabarit (jamais de texte juridique inventé).
- Tronque tout extrait à ≤ 1200 caractères (R9).
- Construit le graphe (vue Ontologie 6 familles + vue Détail) avec les entités de la saisie.
- Déduit les questions pour affiner (non bloquantes).
- Respecte R6, R7 et R13 (vocabulaire : « objectif de contrôle », « mesure » ; jamais « contrôle » seul).
"""

from __future__ import annotations

from collections import defaultdict

from cartographe.models import (
    AnalyzeOptions,
    AnalyzeResponse,
    CoverageStats,
    EntityAnchor,
    Family,
    FamilyView,
    ForceNorme,
    GraphEdge,
    GraphNode,
    GraphResult,
    NodeBase,
    ParReferentiel,
    RelevanceItem,
    ReviewStatus,
    Situation,
)
from cartographe.nlu.anchor import load_thresholds
from cartographe.retrieve.traverse import TraversalResult

ALL_FAMILIES = [f.value for f in Family]


def _bucket_for_node(node: NodeBase) -> str:
    """Affecte un nœud à l'une des 8 listes typées de ParReferentiel."""
    k = node.kind
    f = node.family
    if f == Family.ELEMENT:
        if node.force in (ForceNorme.OBLIGATION_LEGALE, ForceNorme.EXIGENCE_CERTIFIABLE, ForceNorme.EXIGENCE_INTERNE) or k in ("Norm", "Provision", "InternalRequirement"):
            return "obligations_exigences"
        return "recommandations_methodes"
    if f == Family.VOLET_ATTAQUE:
        if k == "Vulnerability":
            return "vulnerabilites"
        if k == "Harm":
            return "dommages"
        return "risques_techniques_attaque"
    if f == Family.VOLET_DEFENSE:
        if k == "ControlObjective":
            return "objectifs_controle"
        return "mesures"
    if f == Family.PILOTAGE:
        return "sanctions_echeances"
    return "recommandations_methodes"


def _short_summary(node: NodeBase) -> str:
    """Résumé court et lisible (1 ligne ≤ 115 car.) pour la vue synthétique par référentiel."""
    raw = (node.definition or node.text or node.label_fr or "").strip()
    # Retirer le préfixe répétitif du titre si présent au début de la définition
    for prefix in (node.label_fr, node.label_en or "", node.provenance.source_ref):
        if prefix and raw.lower().startswith(prefix.lower()):
            raw = raw[len(prefix):].lstrip(" :-—\n\t")
    # Prendre la première phrase ou tronquer proprement
    first_sent = raw.split(". ")[0].strip()
    if len(first_sent) > 115:
        first_sent = first_sent[:112].rstrip(" ,;:") + "…"
    return first_sent or node.label_fr


def _template_relevance_phrase(node: NodeBase, path: list[str], language: str = "fr") -> str:
    """Phrase de pertinence générée par gabarit déterministe (aucune hallucination)."""
    hop_info = path[-1] if path else f"{node.provenance.source_id} ({node.provenance.source_ref})"
    if language == "en":
        return f"Matched in {node.provenance.source_id} ({node.provenance.source_ref}) via: {hop_info}."
    return f"Pertinent dans {node.provenance.source_id} ({node.provenance.source_ref}) via : {hop_info}."


def _build_questions(situation: Situation) -> list[str]:
    """Déduit des questions non bloquantes depuis les inconnues détectées."""
    questions: list[str] = []
    inconnues = situation.inconnues or []
    if "role_acteur" in inconnues:
        questions.append(
            "Quel est votre rôle vis-à-vis du système d'IA (fournisseur, déployeur, importateur ou distributeur) ? "
            "Les obligations diffèrent sensiblement selon ce rôle."
        )
    if "secteur_finalite" in inconnues:
        questions.append(
            "Quelle est la finalité prévue et le secteur d'usage (ex. RH/recrutement, santé, finance, infrastructure critique, usage interne général) ? "
            "Cela détermine la classe de risque réglementaire éventuelle."
        )
    if "juridiction" in inconnues:
        questions.append(
            "Le système est-il mis sur le marché ou mis en service dans l'Union européenne ?"
        )
    return questions


def assemble_response(
    situation: Situation,
    anchors: list[EntityAnchor],
    coverage: CoverageStats,
    traversal: TraversalResult,
    warnings: list[str],
    options: AnalyzeOptions,
) -> AnalyzeResponse:
    """Assemble la réponse complète AnalyzeResponse."""
    # Nettoyer le texte brut temporaire de `situation.contexte` (R8)
    clean_ctx = {k: v for k, v in situation.contexte.items() if k != "safe_text"}
    clean_situation = situation.model_copy(update={"entities": anchors, "contexte": clean_ctx})

    # Cas hors-périmètre : message clair et AUCUNE liste (§1.8)
    if clean_ctx.get("out_of_scope"):
        msg = (
            "Votre saisie ne semble relever ni de l'intelligence artificielle ni de la cybersécurité. "
            "Aucun référentiel n'a été projeté. Décrivez un système d'IA, une architecture, une menace ou un besoin de gouvernance IA × Cyber."
        )
        return AnalyzeResponse(
            situation=clean_situation,
            coverage=coverage,
            par_referentiel=[],
            graph=GraphResult(
                nodes=[],
                edges=[],
                family_view=[FamilyView(family=fam, count=0, edges_count=0) for fam in ALL_FAMILIES],
            ),
            summary=msg,
            questions=[],
            trace=[{"step": "out_of_scope", "action": "returned_empty"}],
            assumptions=[],
            warnings=warnings,
        )

    ret_cfg = load_thresholds().get("retrieval", {})
    max_per_cat = int(ret_cfg.get("max_nodes_per_category", 15))
    max_graph_nodes = int(ret_cfg.get("max_graph_nodes", 60))
    max_excerpt = min(1200, int(ret_cfg.get("max_excerpt_chars", 1200)))

    # 1. Regrouper les nœuds de référentiels par (source_id, source_version)
    ref_nodes = [n for n in traversal.nodes.values() if not n.id.startswith("concept:")]
    ref_nodes.sort(key=lambda n: (-traversal.scores.get(n.id, 0.0), n.id))

    grouped: dict[tuple[str, str], dict[str, list[RelevanceItem]]] = defaultdict(
        lambda: {
            "obligations_exigences": [],
            "recommandations_methodes": [],
            "risques_techniques_attaque": [],
            "vulnerabilites": [],
            "dommages": [],
            "objectifs_controle": [],
            "mesures": [],
            "sanctions_echeances": [],
        }
    )

    has_unreviewed = False
    for node in ref_nodes:
        if node.provenance.review_status != ReviewStatus.VALIDATED:
            has_unreviewed = True
        key = (node.provenance.source_id, node.provenance.source_version)
        bucket = _bucket_for_node(node)
        if len(grouped[key][bucket]) >= max_per_cat:
            continue
        path = traversal.paths.get(node.id, [])
        excerpt = (node.text or node.definition or "")[:max_excerpt] or None
        badges = {
            "kind": node.kind,
            "family": node.family.value,
            "force": node.force.value if node.force else None,
            "review_status": node.provenance.review_status.value,
            "asserted_by": node.provenance.asserted_by.value,
            "version": node.provenance.source_version,
            "score": traversal.scores.get(node.id, 0.0),
        }
        item = RelevanceItem(
            id=node.id,
            title=node.label_fr if options.language == "fr" else (node.label_en or node.label_fr),
            short_summary=_short_summary(node),
            badges=badges,
            relevance_phrase=_template_relevance_phrase(node, path, options.language),
            source_excerpt=excerpt,
            source_ref=node.provenance.source_ref,
            source_url=node.provenance.source_url,
            retrieved_at=node.provenance.retrieved_at.isoformat() if node.provenance.retrieved_at else None,
            review_status=node.provenance.review_status,
            pourquoi=path,
        )
        grouped[key][bucket].append(item)

    par_referentiel = [
        ParReferentiel(referentiel=src_id, version=ver, **buckets)
        for (src_id, ver), buckets in sorted(grouped.items())
    ]

    # 2. Construire le graphe avec rééquilibrage stratifié par référentiel (évite la domination d'une seule source)
    by_src_nodes: dict[str, list[NodeBase]] = defaultdict(list)
    for n in ref_nodes:
        by_src_nodes[n.provenance.source_id].append(n)
    top_node_ids: set[str] = set()
    if by_src_nodes:
        per_src_quota = max(4, max_graph_nodes // max(1, len(by_src_nodes)))
        for src_list in by_src_nodes.values():
            for n in src_list[:per_src_quota]:
                top_node_ids.add(n.id)
        for n in ref_nodes:
            if len(top_node_ids) >= max_graph_nodes:
                break
            top_node_ids.add(n.id)
    for a in anchors:
        if a.concept_id and a.concept_id in traversal.nodes:
            top_node_ids.add(a.concept_id)

    graph_nodes: list[GraphNode] = []
    graph_edges: list[GraphEdge] = []

    for nid in sorted(top_node_ids):
        n = traversal.nodes[nid]
        graph_nodes.append(GraphNode(
            id=n.id,
            label=n.label_fr[:80],
            family=n.family.value,
            kind=n.kind,
            source_id=n.provenance.source_id,
            score=traversal.scores.get(n.id, 0.0),
            is_input_entity=False,
        ))

    # Ajouter les entités de la saisie reliées à leur ancrage (§1.4)
    for idx_e, anc in enumerate(anchors):
        if anc.concept_id and anc.concept_id in top_node_ids:
            eid = f"input:entity:{idx_e}"
            graph_nodes.append(GraphNode(
                id=eid,
                label=anc.text[:60],
                family="SystemeIA",
                kind="InputEntity",
                source_id="saisie",
                score=anc.score,
                is_input_entity=True,
                anchor_status=anc.anchor_status,
            ))
            graph_edges.append(GraphEdge(
                source=eid,
                target=anc.concept_id,
                type="ANCHORED_TO",
                source_id="saisie",
                is_unreviewed=False,
            ))

    for e in traversal.edges:
        if e.source_id in top_node_ids and e.target_id in top_node_ids:
            graph_edges.append(GraphEdge(
                source=e.source_id,
                target=e.target_id,
                type=e.type.value,
                source_id=e.provenance.source_id,
                is_unreviewed=(e.provenance.review_status != ReviewStatus.VALIDATED),
            ))

    # Vue Ontologie : les 6 familles figées
    fam_counts: dict[str, int] = {fam: 0 for fam in ALL_FAMILIES}
    fam_edges: dict[str, int] = {fam: 0 for fam in ALL_FAMILIES}
    node_fam_map = {gn.id: gn.family for gn in graph_nodes}
    for gn in graph_nodes:
        if not gn.is_input_entity and gn.family in fam_counts:
            fam_counts[gn.family] += 1
    for ge in graph_edges:
        sf = node_fam_map.get(ge.source)
        tf = node_fam_map.get(ge.target)
        if sf in fam_edges:
            fam_edges[sf] += 1
        if tf in fam_edges and tf != sf:
            fam_edges[tf] += 1

    family_view = [
        FamilyView(family=fam, count=fam_counts[fam], edges_count=fam_edges[fam])
        for fam in ALL_FAMILIES
    ]

    # 3. Hypothèses & avertissements (R6, R7)
    assumptions: list[str] = []
    if not clean_ctx.get("role_detecte"):
        assumptions.append("Rôle non précisé dans la saisie : analyse réalisée sans filtrage par rôle acteur.")
    else:
        assumptions.append(f"Rôle détecté : {clean_ctx['role_detecte']}.")

    all_warnings = list(warnings)
    if has_unreviewed:
        all_warnings.append(
            "Des éléments présentés ont un statut de revue « non revu » ou « revue humaine requise » (aucune validation humaine enregistrée)."
        )

    total_items = sum(
        len(pr.obligations_exigences)
        + len(pr.recommandations_methodes)
        + len(pr.risques_techniques_attaque)
        + len(pr.vulnerabilites)
        + len(pr.dommages)
        + len(pr.objectifs_controle)
        + len(pr.mesures)
        + len(pr.sanctions_echeances)
        for pr in par_referentiel
    )
    summary = (
        f"Analyse terminée : {total_items} élément(s) pertinent(s) réparti(s) sur {len(par_referentiel)} référentiel(s). "
        f"Couverture : {coverage.exact} reconnu(s), {coverage.approx} approximé(s), {coverage.non_couvert} non couvert(s). "
        "Aide à l'analyse, pas un avis juridique."
    )

    # 4. Synthèse exécutive structurée (lecture en 5 secondes, sans verdict juridique — R7)
    dir_labels = {
        "securiser_ia": "Sécuriser l'IA",
        "defense_cyber_ia": "Défense cyber assistée par IA",
        "attaque_ia": "Attaque assistée par IA",
    }
    qual_labels = {
        "prohibited": "Indice de pratique potentiellement interdite (Art. 5 — à vérifier juridiquement)",
        "high_risk_annex_iii": "Indice de système potentiellement à haut risque (Annexe III — à qualifier)",
        "gpai": "Indice de modèle d'IA à usage général (GPAI — Art. 53/55)",
        "limited_transparency": "Indice d'obligations de transparence (Art. 50)",
        "minimal": "Indice de risque minimal a priori (hors Annexe III)",
        "unknown": "Qualification réglementaire à préciser (rôle / finalité)",
    }
    q_hint = clean_ctx.get("qualification_hint", "unknown")
    if q_hint == "unknown":
        if any(a.concept_id == "concept:SystemeIA:RiskClass:HautRisque" for a in anchors):
            q_hint = "high_risk_annex_iii"
        elif any(a.concept_id == "concept:VoletAttaque:ProhibitedUse" for a in anchors):
            q_hint = "prohibited"

    def _top_items(bucket_names: tuple[str, ...], limit: int = 3) -> list[dict]:
        collected: list[tuple[float, RelevanceItem, str]] = []
        for pr in par_referentiel:
            for bn in bucket_names:
                for it in getattr(pr, bn, []):
                    collected.append((float(it.badges.get("score", 0.0)), it, pr.referentiel))
        collected.sort(key=lambda x: (-x[0], x[1].id))
        return [
            {
                "id": it.id,
                "title": it.title,
                "short_summary": it.short_summary or it.title,
                "referentiel": ref_id,
                "source_ref": it.source_ref,
            }
            for _, it, ref_id in collected[:limit]
        ]

    executive_summary = {
        "role": clean_ctx.get("role_detecte") or "Non précisé",
        "qualification_hint": qual_labels.get(q_hint, qual_labels["unknown"]),
        "directions": [dir_labels.get(d, d) for d in clean_situation.directions],
        "llm_used": bool(clean_ctx.get("llm_used")),
        "top_obligations": _top_items(("obligations_exigences",), 3),
        "top_risks": _top_items(("risques_techniques_attaque", "vulnerabilites", "dommages"), 3),
        "top_measures": _top_items(("mesures", "objectifs_controle"), 3),
        "top_sanctions": _top_items(("sanctions_echeances",), 2),
    }

    # 5. Playbook technique concret regroupé par couche d'architecture (uniquement depuis les mesures réelles du graphe)
    layer_rules: list[tuple[str, str, tuple[str, ...]]] = [
        ("Entrées, Prompts & Sorties", "Filtrage, validation d'entrée/sortie et défense contre l'injection", ("prompt", "input", "output", "sanitiz", "filter", "inject", "jailbreak", "guardrail", "encoding")),
        ("Agents, Outils & Serveurs MCP", "Moindre privilège, sandboxing et contrôle d'exécution d'outils", ("agent", "tool", "mcp", "privilege", "sandbox", "exec", "autonom", "agency", "rce", "least")),
        ("Données, RAG & Embeddings", "Isolation multi-tenant, intégrité des données et prévention des fuites", ("data", "rag", "vector", "embedding", "poison", "privacy", "pii", "leak", "exfiltrat", "memory", "training")),
        ("Accès, Identités & Supply Chain", "Authentification, autorisation, dépendances et provenance modèles", ("access", "auth", "identity", "supply", "third-party", "vendor", "ac-", "ia-", "credential", "token")),
        ("Détection, Journalisation & SOC", "Monitoring continu, télémétrie, détection d'anomalies et réponse", ("monitor", "log", "audit", "detect", "incident", "alert", "siem", "de.", "rs.", "au-", "d3-")),
        ("Gouvernance, Tests & Résilience", "Évaluation adversariale (red-teaming), documentation et cycle de vie", ("govern", "risk", "test", "red team", "robust", "evaluat", "document", "policy", "review", "iso")),
    ]

    layers_map: dict[str, dict] = {
        name: {"layer": name, "focus": focus, "actions": [], "mitigated_risks": []}
        for name, focus, _ in layer_rules
    }
    # Indexer quels risques sont atténués par chaque mesure + quels référentiels sont couverts (effet levier)
    mitigates_targets: dict[str, list[str]] = defaultdict(list)
    linked_refs: dict[str, set[str]] = defaultdict(set)
    for e in traversal.edges:
        if e.type.value == "MITIGATES" and e.target_id in traversal.nodes:
            mitigates_targets[e.source_id].append(traversal.nodes[e.target_id].label_fr[:60])
        if e.source_id in traversal.nodes and e.target_id in traversal.nodes:
            src_ref = traversal.nodes[e.source_id].provenance.source_id
            tgt_ref = traversal.nodes[e.target_id].provenance.source_id
            if src_ref and not src_ref.startswith("terminologie"):
                linked_refs[e.target_id].add(src_ref)
            if tgt_ref and not tgt_ref.startswith("terminologie"):
                linked_refs[e.source_id].add(tgt_ref)

    for pr in par_referentiel:
        for bn in ("mesures", "objectifs_controle"):
            for it in getattr(pr, bn, []):
                blob = f"{it.title} {it.short_summary or ''} {it.source_ref or ''}".lower()
                assigned = None
                for lname, _, kws in layer_rules:
                    if any(kw in blob for kw in kws):
                        assigned = lname
                        break
                if not assigned:
                    assigned = "Gouvernance, Tests & Résilience"
                bucket = layers_map[assigned]
                if len(bucket["actions"]) < 6:
                    cov_refs = sorted(linked_refs.get(it.id, set()) | {pr.referentiel})
                    bucket["actions"].append({
                        "id": it.id,
                        "title": it.title,
                        "short_summary": it.short_summary or it.title,
                        "referentiel": pr.referentiel,
                        "source_ref": it.source_ref,
                        "mitigates": mitigates_targets.get(it.id, [])[:3],
                        "covered_referentiels": cov_refs,
                    })

    technical_playbook = [v for v in layers_map.values() if v["actions"]]

    return AnalyzeResponse(
        situation=clean_situation,
        coverage=coverage,
        executive_summary=executive_summary,
        technical_playbook=technical_playbook,
        par_referentiel=par_referentiel,
        graph=GraphResult(nodes=graph_nodes, edges=graph_edges, family_view=family_view),
        summary=summary,
        questions=_build_questions(clean_situation),
        trace=traversal.trace,
        assumptions=assumptions,
        warnings=all_warnings,
    )
