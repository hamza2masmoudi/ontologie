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
from cartographe.reasoning.engine import ReasoningResult, is_node_excluded_by_reasoning
from cartographe.retrieve.fr_labels import format_display_title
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


def _clean_text(s: str) -> str:
    """Nettoie les espaces insécables (\xa0) et retours multiples."""
    import re as _re
    return _re.sub(r"\s+", " ", (s or "").replace("\xa0", " ")).strip()


def _truncate_words(s: str, max_len: int) -> str:
    s = _clean_text(s)
    if len(s) <= max_len:
        return s
    cut = s[:max_len].rsplit(" ", 1)[0].rstrip(" ,;:—-")
    return (cut or s[:max_len]) + "…"


def _clean_title(node: NodeBase, language: str = "fr", parent_label: str | None = None) -> tuple[str, str | None]:
    raw = node.label_fr if language == "fr" else (node.label_en or node.label_fr)
    if language == "fr":
        fr_title, official = format_display_title(
            node.provenance.source_id,
            node.provenance.source_ref,
            raw,
            parent_label=parent_label,
            raw_text=node.text or node.definition or "",
        )
        return _truncate_words(fr_title, 92), (_truncate_words(official, 96) if official else None)
    clean = _clean_text(raw)
    return _truncate_words(clean, 92), None


def _trust_metadata(node: NodeBase) -> tuple[str, str]:
    """Distingue clairement : Validé humain / Source officielle / Lien inféré (à vérifier)."""
    if node.provenance.review_status == ReviewStatus.VALIDATED:
        return "validated", "Validé humain"
    if node.provenance.asserted_by.value in ("source", "spec"):
        return "official", "Source officielle"
    return "inferred", "Lien inféré (à vérifier)"


def _playbook_enrichment(layer_name: str, title: str, ref_id: str, source_ref: str) -> tuple[str, str, str, str]:
    """Attribue (priority, priority_label, owner, acceptance_criterion) à une action du playbook."""
    blob = f"{layer_name} {title} {ref_id} {source_ref}".lower()
    if any(k in blob for k in ("agent", "mcp", "tool", "prompt", "guardrail", "injection", "access control", "ac-6", "ac-2", "asi0", "llm01", "llm06", "droit")):
        prio, prio_lbl = "P0", "P0 · Bloquant"
    elif any(k in blob for k in ("monitor", "telemetry", "logging", "siem", "edr", "d3-", "si-4", "au-6", "ir-4", "data", "rag", "vector", "poison", "alignment", "output", "privacy")):
        prio, prio_lbl = "P1", "P1 · Court terme"
    else:
        prio, prio_lbl = "P2", "P2 · Maturité"

    if layer_name == "Agents, Outils & Serveurs MCP" or layer_name == "Entrées, Prompts & Sorties":
        owner = "Dev IA / Architecte"
        crit = "Tests d'injection directe et indirecte exécutés en CI ; liste blanche stricte et validation humaine sur les actions critiques."
    elif layer_name == "Détection, Journalisation & SOC":
        owner = "RSSI / SecOps"
        crit = "Journaux d'inférence, d'appels d'outils et d'anomalies corrélés dans le SIEM avec alerte et procédure d'escalade."
    elif layer_name == "Données, RAG & Embeddings":
        owner = "Data / Dev IA"
        crit = "Cloisonnement des droits par utilisateur sur l'index vectoriel, contrôle d'intégrité des sources et filtrage PII en sortie."
    elif layer_name == "Accès, Identités & Supply Chain":
        owner = "Infra / Cloud & RSSI"
        crit = "Moindre privilège sur les comptes de service IA, authentification forte et inventaire AI-BOM à jour avant mise en service."
    else:
        owner = "DPO / Gouvernance IA"
        crit = "Documentation de gouvernance, matrice de risques et preuves de sensibilisation archivées et revues en comité."
    return prio, prio_lbl, owner, crit


def _short_summary(node: NodeBase) -> str:
    """Résumé court et lisible (1 ligne ≤ 115 car.) coupé proprement aux limites de mots."""
    raw = _clean_text(node.definition or node.text or node.label_fr or "")
    for prefix in (node.label_fr, node.label_en or "", node.provenance.source_ref):
        p_clean = _clean_text(prefix)
        if p_clean and raw.lower().startswith(p_clean.lower()):
            raw = raw[len(p_clean):].lstrip(" :-—\n\t")
    import re as _re
    raw = _re.sub(r"^\d+\.\s*", "", raw)
    first_sent = raw.split(". ")[0].strip()
    return _truncate_words(first_sent or node.label_fr, 115)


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
    reasoning: ReasoningResult | None = None,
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

    # 1. Regrouper les nœuds de référentiels par (source_id, source_version) — filtrés par le moteur d'applicabilité
    # + Déduplication fondée sur les vraies arêtes SUPERSEDES du graphe (ex. OWASP LLM 2026 remplace OWASP LLM 2025)
    superseded_ids: set[str] = {
        e.target_id
        for e in traversal.edges
        if e.type.value == "SUPERSEDES" and e.source_id in traversal.nodes
    }
    has_owasp_2026 = any(
        n.provenance.source_id == "owasp-llm-2026"
        for n in traversal.nodes.values()
        if not n.id.startswith("concept:")
    )

    pinned_rule_map = traversal.pinned_rule_nodes or {}
    pinned_ids = set(pinned_rule_map.values())
    ref_nodes = [
        n for n in traversal.nodes.values()
        if not n.id.startswith("concept:")
        and (n.id in pinned_ids or not is_node_excluded_by_reasoning(n, reasoning))
        and n.id not in superseded_ids
        and not (has_owasp_2026 and n.provenance.source_id == "owasp-llm-2025")
    ]
    ref_nodes.sort(key=lambda n: (0 if n.id in pinned_ids else 1, -traversal.scores.get(n.id, 0.0), n.id))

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

    has_inferred = False
    parent_labels = traversal.parent_labels or {}
    for node in ref_nodes:
        trust_tier, trust_label = _trust_metadata(node)
        if trust_tier == "inferred":
            has_inferred = True
        key = (node.provenance.source_id, node.provenance.source_version)
        bucket = _bucket_for_node(node)
        if len(grouped[key][bucket]) >= max_per_cat and node.id not in pinned_ids:
            continue
        path = traversal.paths.get(node.id, [])
        excerpt = (node.text or node.definition or "")[:max_excerpt] or None
        disp_title, official_sub = _clean_title(node, options.language, parent_label=parent_labels.get(node.id))
        badges = {
            "kind": node.kind,
            "family": node.family.value,
            "force": node.force.value if node.force else None,
            "review_status": node.provenance.review_status.value,
            "asserted_by": node.provenance.asserted_by.value,
            "trust_tier": trust_tier,
            "trust_label": trust_label,
            "official_title": official_sub,
            "version": node.provenance.source_version,
            "score": traversal.scores.get(node.id, 0.0),
        }
        item = RelevanceItem(
            id=node.id,
            title=disp_title,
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
    # Préserver les nœuds Pilotage (sanctions/jalons) et les extrémités d'arêtes clés (MITIGATES/SANCTIONED_BY)
    for n in ref_nodes:
        if n.family == Family.PILOTAGE:
            top_node_ids.add(n.id)
    for e in traversal.edges:
        if e.type.value in ("MITIGATES", "SANCTIONED_BY") and (e.source_id in top_node_ids or e.target_id in top_node_ids):
            if len(top_node_ids) < max_graph_nodes + 25:
                top_node_ids.add(e.source_id)
                top_node_ids.add(e.target_id)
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
    if reasoning is not None:
        for notice in (reasoning.r9_notices + reasoning.scope_notices):
            if notice not in all_warnings:
                all_warnings.append(notice)
    has_inferred_maps = any(
        e.type.value == "MAPS_TO"
        and e.provenance.asserted_by.value not in ("source", "spec")
        and e.provenance.review_status != ReviewStatus.VALIDATED
        for e in traversal.edges
    )
    if has_inferred_maps:
        all_warnings.append(
            "Certains ponts inter-référentiels (MAPS_TO) sont inférés automatiquement et signalés « à vérifier » ; les extraits de textes officiels portent le badge « Source officielle »."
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
        "high_risk_annex_i": "Indice de composant de sécurité produit potentiellement à haut risque (Annexe I — Art. 6(1))",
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

    def _top_items(bucket_names: tuple[str, ...], limit: int = 3, exclude_kinds: tuple[str, ...] = ()) -> list[dict]:
        collected: list[tuple[int, float, RelevanceItem, str]] = []
        for pr in par_referentiel:
            for bn in bucket_names:
                for it in getattr(pr, bn, []):
                    k = it.badges.get("kind", "")
                    if k in exclude_kinds:
                        continue
                    # Les études de cas (Incident) et tactiques génériques (Tactic) passent après les Techniques/Vulnérabilités/Dommages
                    tier = 1 if k in ("Incident", "Tactic") else 0
                    collected.append((tier, -float(it.badges.get("score", 0.0)), it, pr.referentiel))
        collected.sort(key=lambda x: (x[0], x[1], x[2].id))
        out_items: list[dict] = []
        seen_refs: set[tuple[str, str]] = set()
        for _, _, it, ref_id in collected:
            key = (ref_id, (it.source_ref or it.id).strip().lower())
            if key in seen_refs:
                continue
            seen_refs.add(key)
            out_items.append({
                "id": it.id,
                "title": it.title,
                "short_summary": it.short_summary or it.title,
                "referentiel": ref_id,
                "source_ref": it.source_ref,
            })
            if len(out_items) >= limit:
                break
        return out_items

    excl_risk = () if q_hint == "prohibited" else ("ProhibitedUse",)
    qual_display = reasoning.qualification_label if reasoning is not None else qual_labels.get(q_hint, qual_labels["unknown"])
    executive_summary = {
        "role": clean_ctx.get("role_detecte") or "Non précisé",
        "qualification_hint": qual_display,
        "compliance_posture": reasoning.compliance_posture if reasoning is not None else "",
        "directions": [dir_labels.get(d, d) for d in clean_situation.directions],
        "llm_used": bool(clean_ctx.get("llm_used")),
        "top_obligations": _top_items(("obligations_exigences",), 3),
        "top_risks": _top_items(("risques_techniques_attaque", "vulnerabilites", "dommages"), 3, exclude_kinds=excl_risk),
        "top_measures": _top_items(("mesures", "objectifs_controle"), 3),
        "top_sanctions": _top_items(("sanctions_echeances",), 2),
    }

    # 5. Playbook technique exécutable par couche d'architecture (P0/P1/P2 + Owner RACI + Critère d'acceptation)
    import re as _re
    layer_rules: list[tuple[str, str, str]] = [
        ("Détection, Journalisation & SOC", "Monitoring continu, télémétrie, détection réseau/OS et réponse", r"\b(monitor\w*|telemetry|logging|siem|edr|incident|alert\w*|network traffic|operating system|d3-nta|d3-osm|d3-da|d3-pa|d3-sca|de\.\w+|rs\.\w+|au-\d+|si-4|ir-4)\b"),
        ("Agents, Outils & Serveurs MCP", "Moindre privilège, sandboxing et contrôle d'exécution d'outils", r"\b(agent\w*|mcp|tool\w*|sandbox\w*|code execution|rce|least privilege|excessive agency|segmentation of ai agent|asi0\d)\b"),
        ("Entrées, Prompts & Sorties", "Filtrage, validation d'entrée/sortie et défense contre l'injection", r"\b(prompt\w*|guardrail\w*|input|output|sanitiz\w*|filter\w*|inject\w*|jailbreak\w*|alignment|llm01|llm05)\b"),
        ("Accès, Identités & Supply Chain", "Authentification, autorisation, dépendances et provenance modèles", r"\b(access control|authenticat\w*|authoriz\w*|identity|supply chain|third-party|vendor|sbom|bill of materials|system use notification|ac-\d+|ia-\d+|gv\.sc|sc-7|ra-5|si-7)\b"),
        ("Données, RAG & Embeddings", "Isolation multi-tenant, intégrité des données et prévention des fuites", r"\b(rag|vector\w*|embedding\w*|poison\w*|privacy|pii|leak\w*|exfiltrat\w*|memory|training data|data access|models and data|artifact|llm02|llm08)\b"),
        ("Gouvernance, Tests & Résilience", "Politiques, formation, évaluation adversariale et cycle de vie", r"\b(govern\w*|policy|risk|user training|red team|robust\w*|evaluat\w*|iso|clause|threat intelligence|formation)\b"),
    ]

    layers_map: dict[str, dict] = {
        name: {"layer": name, "focus": focus, "actions": [], "mitigated_risks": []}
        for name, focus, _ in layer_rules
    }
    # Indexer les relations riches du graphe : MITIGATES, CAUSES, ACHIEVES_TACTIC, EVIDENCED_BY, SANCTIONED_BY
    mitigates_targets: dict[str, list[str]] = defaultdict(list)
    mitigated_by_risk: dict[str, list[str]] = defaultdict(list)
    harms_by_attack: dict[str, list[str]] = defaultdict(list)
    tactics_by_attack: dict[str, list[str]] = defaultdict(list)
    evidences_by_defense: dict[str, list[str]] = defaultdict(list)
    sanctions_by_norm: dict[str, list[str]] = defaultdict(list)
    linked_refs: dict[str, set[str]] = defaultdict(set)
    for e in traversal.edges:
        if e.source_id not in traversal.nodes or e.target_id not in traversal.nodes:
            continue
        et = e.type.value
        sn = traversal.nodes[e.source_id]
        tn = traversal.nodes[e.target_id]
        if et == "MITIGATES":
            mitigates_targets[e.source_id].append(tn.label_fr[:60])
            mitigated_by_risk[e.target_id].append(e.source_id)
        elif et == "CAUSES":
            disp_h, _ = _clean_title(tn, options.language)
            if disp_h not in harms_by_attack[e.source_id]:
                harms_by_attack[e.source_id].append(disp_h)
        elif et == "ACHIEVES_TACTIC":
            if tn.label_fr not in tactics_by_attack[e.source_id]:
                tactics_by_attack[e.source_id].append(tn.label_fr)
        elif et == "EVIDENCED_BY":
            if tn.label_fr not in evidences_by_defense[e.source_id]:
                evidences_by_defense[e.source_id].append(tn.label_fr)
        elif et == "SANCTIONED_BY":
            sref_s = tn.provenance.source_ref or tn.label_fr
            if sref_s not in sanctions_by_norm[e.source_id]:
                sanctions_by_norm[e.source_id].append(sref_s)
        src_ref = sn.provenance.source_id
        tgt_ref = tn.provenance.source_id
        if src_ref and not src_ref.startswith("terminologie"):
            linked_refs[e.target_id].add(src_ref)
        if tgt_ref and not tgt_ref.startswith("terminologie"):
            linked_refs[e.source_id].add(tgt_ref)

    action_by_id: dict[str, dict] = {}
    for pr in par_referentiel:
        for bn in ("mesures", "objectifs_controle"):
            for it in getattr(pr, bn, []):
                blob = f"{it.title} {it.badges.get('official_title') or ''} {it.short_summary or ''} {it.source_ref or ''}".lower()
                assigned = None
                for lname, _, pat in layer_rules:
                    if _re.search(pat, blob, _re.I):
                        assigned = lname
                        break
                if not assigned:
                    assigned = "Gouvernance, Tests & Résilience"
                bucket = layers_map[assigned]
                prio, prio_lbl, owner, crit = _playbook_enrichment(assigned, it.title, pr.referentiel, it.source_ref)
                cov_refs = sorted(linked_refs.get(it.id, set()) | {pr.referentiel})
                act_obj = {
                    "id": it.id,
                    "title": it.title,
                    "official_title": it.badges.get("official_title"),
                    "short_summary": it.short_summary or it.title,
                    "referentiel": pr.referentiel,
                    "source_ref": it.source_ref,
                    "priority": prio,
                    "priority_label": prio_lbl,
                    "owner": owner,
                    "acceptance_criterion": crit,
                    "trust_tier": it.badges.get("trust_tier", "official"),
                    "trust_label": it.badges.get("trust_label", "Source officielle"),
                    "mitigates": mitigates_targets.get(it.id, [])[:3],
                    "covered_referentiels": cov_refs,
                    "_score": float(it.badges.get("score", 0.0)),
                    "_layer": assigned,
                }
                action_by_id[it.id] = act_obj
                bucket["actions"].append(act_obj)

    prio_rank = {"P0": 0, "P1": 1, "P2": 2}
    technical_playbook: list[dict] = []
    for v in layers_map.values():
        if not v["actions"]:
            continue
        v["actions"].sort(key=lambda a: (prio_rank.get(a["priority"], 2), -a["_score"], a["id"]))
        v["actions"] = [{k: val for k, val in a.items() if not k.startswith("_")} for a in v["actions"][:6]]
        technical_playbook.append(v)

    # 6. Chaînes d'attaque -> Contre-mesures (vue linéaire 3 colonnes lisible en CODIR)
    def _infer_surface(risk_blob: str) -> str:
        rb = risk_blob.lower()
        if any(k in rb for k in ("tool", "agent", "mcp", "asi0", "agency", "rce", "privilege")):
            return "Agents, Outils & APIs (MCP)"
        if any(k in rb for k in ("prompt", "indirect", "jailbreak", "llm01", "llm05", "llm07", "injection")):
            return "Entrées utilisateur & Prompts"
        if any(k in rb for k in ("rag", "vector", "embedding", "poison", "privacy", "data", "leak", "exfiltrat", "llm02", "llm08")):
            return "Données, RAG & Confidentialité"
        if any(k in rb for k in ("bias", "discriminat", "confabulat", "hallucinat", "llm09", "human-ai", "scoring")):
            return "Modèle, Décision & Supervision humaine"
        return "Infrastructure IA & Détection SOC"

    surface_to_layer = {
        "Agents, Outils & APIs (MCP)": "Agents, Outils & Serveurs MCP",
        "Entrées utilisateur & Prompts": "Entrées, Prompts & Sorties",
        "Données, RAG & Confidentialité": "Données, RAG & Embeddings",
        "Modèle, Décision & Supervision humaine": "Gouvernance, Tests & Résilience",
        "Infrastructure IA & Détection SOC": "Détection, Journalisation & SOC",
    }

    top_risks_full = _top_items(("risques_techniques_attaque", "vulnerabilites", "dommages"), 5, exclude_kinds=excl_risk)
    top_obl_list = executive_summary.get("top_obligations", [])
    attack_chains: list[dict] = []
    for idx_c, rk in enumerate(top_risks_full):
        surface = _infer_surface(f"{rk['title']} {rk.get('source_ref', '')} {rk.get('short_summary', '')}")
        # 1) Barrières reliées directement par MITIGATES
        barriers: list[dict] = []
        seen_b: set[str] = set()
        for mid in mitigated_by_risk.get(rk["id"], []):
            if mid in action_by_id and mid not in seen_b:
                a = action_by_id[mid]
                barriers.append({
                    "id": a["id"], "title": a["title"], "referentiel": a["referentiel"],
                    "source_ref": a["source_ref"], "priority": a["priority"], "owner": a["owner"],
                    "link_type": "direct",
                })
                seen_b.add(mid)
            if len(barriers) >= 2:
                break
        # 2) Compléter avec les meilleures actions de la couche correspondante si < 2
        if len(barriers) < 2:
            target_layer = surface_to_layer.get(surface, "Gouvernance, Tests & Résilience")
            for pb in technical_playbook:
                if pb["layer"] == target_layer:
                    for a in pb["actions"]:
                        if a["id"] not in seen_b:
                            barriers.append({
                                "id": a["id"], "title": a["title"], "referentiel": a["referentiel"],
                                "source_ref": a["source_ref"], "priority": a["priority"], "owner": a["owner"],
                                "link_type": "layer",
                            })
                            seen_b.add(a["id"])
                        if len(barriers) >= 2:
                            break
        obl_link = top_obl_list[idx_c % len(top_obl_list)] if top_obl_list else None
        attack_chains.append({
            "surface": surface,
            "threat": rk,
            "barriers": barriers,
            "obligation": obl_link,
        })

    # 7. Couche 3 : Résoudre les règles, menaces et actions prouvées dans le graphe officiel + construire le Graphe Décisionnel
    def _find_node_by_code(code_hint: str, prefer_source: str | None = None) -> NodeBase | None:
        cl = code_hint.lower().strip()
        if not cl:
            return None
        # Frontière anti-collision numérique : "Art. 5" ne doit JAMAIS matcher "Art. 50" ni "Art. 53" !
        code_pat = _re.compile(rf"(?<!\w){_re.escape(cl)}(?!\d)", _re.I)
        best: NodeBase | None = None
        best_sc = -1.0
        for n in ref_nodes:
            if prefer_source and n.provenance.source_id != prefer_source:
                continue
            sref_l = (n.provenance.source_ref or "").lower()
            lbl_l = f"{n.label_fr} {n.label_en or ''}".lower()
            in_sref = bool(code_pat.search(sref_l))
            in_lbl = bool(code_pat.search(lbl_l))
            if in_sref or in_lbl:
                sc = traversal.scores.get(n.id, 0.0) + (0.6 if in_sref and sref_l.startswith(cl) else (0.3 if in_sref else 0.0))
                if sc > best_sc:
                    best_sc = sc
                    best = n
        return best

    def _find_ai_act_rule_node(rule) -> NodeBase | None:
        """Résout une règle AI Act sur le VRAI paragraphe légal dans le texte officiel
        (évite le décalage d'index <p> HTML où Art. 50(2) porte en réalité le texte '1. ...')."""
        art_num = int(rule.article_num or 0)
        if not art_num:
            return _find_node_by_code(rule.article_ref, prefer_source="ai-act")
        art_pat = _re.compile(rf"^Art\.\s*{art_num}(?!\d)", _re.I)
        cands = [
            n for n in ref_nodes
            if n.provenance.source_id == "ai-act" and art_pat.search((n.provenance.source_ref or "").strip())
        ]
        if not cands:
            return None

        # 1. Alinéas spécifiques Art. 5(1)(b) (vulnérabilités âge/handicap) ou Art. 5(1)(ba)/(bb)
        ref_l = (rule.article_ref or "").lower()
        if art_num == 5 and "(b)" in ref_l:
            for n in cands:
                body = _re.sub(r"\s+", " ", (n.text or n.label_fr or "").replace("\xa0", " ")).lower()
                if "vulnérabilit" in body or "vulnerabilit" in body:
                    return n

        # 2. Numéro de paragraphe légal explicite dans rule.article_ref (ex: Art. 50(1) -> texte commençant par "1. ")
        m_para = _re.search(r"Art\.\s*\d+\((\d+)\)", rule.article_ref or "")
        wanted_para = int(m_para.group(1)) if m_para else 1
        para_pat = _re.compile(rf"^\s*{wanted_para}\.\s+")
        norm_first = sorted(cands, key=lambda n: (0 if n.kind == "Norm" else 1, -traversal.scores.get(n.id, 0.0)))
        for n in norm_first:
            body = _re.sub(r"\s+", " ", (n.text or "").replace("\xa0", " ")).strip()
            if para_pat.match(body):
                return n
        # Repli sur le paragraphe 1. de l'article si le paragraphe exact n'est pas dans ref_nodes
        p1_pat = _re.compile(r"^\s*1\.\s+")
        for n in norm_first:
            body = _re.sub(r"\s+", " ", (n.text or "").replace("\xa0", " ")).strip()
            if p1_pat.match(body):
                return n
        return norm_first[0]

    reasoning_report: dict = {}
    if reasoning is not None:
        for rule in reasoning.applicable_rules:
            pinned_nid = pinned_rule_map.get(rule.rule_id)
            nd = traversal.nodes.get(pinned_nid) if pinned_nid else _find_ai_act_rule_node(rule)
            if nd:
                rule.node_id = nd.id
                rule.source_url = nd.provenance.source_url

        for th in reasoning.proven_threats:
            for code in th.framework_codes:
                nd = _find_node_by_code(code)
                if nd and nd.id not in th.node_ids:
                    th.node_ids.append(nd.id)

        for act in reasoning.recommended_actions:
            # Prioriser les codes défensifs/normatifs (AML.M*, D3-*, NIST 800-53, Art.*) avant les codes d'attaque (ASI/LLM/AML.T*)
            def _code_priority(src_code: str) -> int:
                if _re.search(r"\b(AML\.M\d+|D3-[A-Z]+|[A-Z]{2}-\d+|Art\.\s*\d+|ISO/IEC 42001)\b", src_code):
                    return 0
                return 1

            for src_code in sorted(act.sources_cited, key=_code_priority):
                m_c = _re.search(r"(AML\.[A-Z]+\d+(?:\.\d+)?|D3-[A-Z]+|ASI\d{2}|LLM\d{2}(?::202[56])?|[A-Z]{2}-\d+|Art\.\s*\d+(?:\(\d+\))?|NIST AI 600-1|ISO/IEC 42001)", src_code)
                tok = m_c.group(1) if m_c else src_code
                nd = _find_node_by_code(tok)
                if nd:
                    act.node_id = nd.id
                    act.referentiel = nd.provenance.source_id
                    act.source_ref = nd.provenance.source_ref
                    break

        reasoning_report = {
            "fact_sheet": reasoning.fact_sheet.model_dump(),
            "display_mode": reasoning.display_mode,
            "qualification_code": reasoning.qualification_code,
            "qualification_label": reasoning.qualification_label,
            "compliance_posture": reasoning.compliance_posture,
            "applicable_rules": [r.model_dump() for r in reasoning.applicable_rules],
            "excluded_reasons": reasoning.excluded_reasons,
            "proven_threats": [t.model_dump() for t in reasoning.proven_threats],
            "blind_spots": reasoning.blind_spots,
            "recommended_actions": [a.model_dump() for a in reasoning.recommended_actions],
            "r9_notices": reasoning.r9_notices,
            "scope_notices": reasoning.scope_notices,
            "graph_driven_evidence": reasoning.graph_driven_evidence,
            "role_profile": reasoning.role_profile,
        }

    # 7b. PIPELINE INVERSÉ : Construire les Scénarios de Risque & Chemins d'Attaque compréhensibles
    # directement ancrés sur les vrais nœuds (MITRE ATLAS / OWASP / NIST) et leurs arêtes MITIGATES du graphe.
    intent = reasoning.fact_sheet.query_intent if reasoning is not None else "build_or_deploy_ai"
    display_mode = reasoning.display_mode if reasoning is not None else "risk_direct"
    risk_scenarios: list[dict] = []
    covered_attack_nids: set[str] = set()

    if intent != "regulatory_lookup":
        actions_by_threat: dict[str, list] = defaultdict(list)
        if reasoning is not None:
            for act in reasoning.recommended_actions:
                for lt in act.linked_threat_ids:
                    actions_by_threat[lt].append(act)

        # (a) Scénarios issus des menaces combinatoires + vraies arêtes MITIGATES du graphe
        for idx_t, th in enumerate((reasoning.proven_threats if reasoning is not None else [])[:5], 1):
            src_nodes: list[dict] = []
            graph_mitigations: list[dict] = []
            seen_mit_ids: set[str] = set()

            for nid in th.node_ids:
                covered_attack_nids.add(nid)
                nd = traversal.nodes.get(nid)
                if nd:
                    disp, _ = _clean_title(nd, options.language, parent_label=parent_labels.get(nid))
                    src_nodes.append({
                        "id": nid,
                        "referentiel": nd.provenance.source_id,
                        "source_ref": nd.provenance.source_ref,
                        "title": disp,
                    })
                    # Traverser les vraies arêtes MITIGATES du graphe pour ce nœud d'attaque
                    for mid in mitigated_by_risk.get(nid, []):
                        if mid in action_by_id and mid not in seen_mit_ids:
                            ma = action_by_id[mid]
                            seen_mit_ids.add(mid)
                            graph_mitigations.append({
                                "title": ma["title"],
                                "priority": ma["priority"],
                                "owner": ma["owner"],
                                "referentiel": ma["referentiel"],
                                "source_ref": ma["source_ref"],
                                "node_id": ma["id"],
                                "link_type": "mitigates_edge",
                            })
                        if len(graph_mitigations) >= 2:
                            break

            # Combiner l'action prioritaire contextualisée + les contre-mesures directes du graphe (MITIGATES)
            direct_mits: list[dict] = []
            for act in actions_by_threat.get(th.threat_id, [])[:2]:
                direct_mits.append({
                    "title": act.title_fr,
                    "rationale": act.rationale_fr,
                    "priority": act.priority,
                    "owner": act.owner,
                    "scope": act.scope,
                    "referentiel": act.referentiel or "",
                    "source_ref": ", ".join(act.sources_cited[:2]),
                    "node_id": act.node_id,
                    "link_type": "action",
                })
                if act.node_id:
                    seen_mit_ids.add(act.node_id)
            for gm in graph_mitigations:
                if len(direct_mits) >= 3:
                    break
                direct_mits.append(gm)

            # Garantir au moins 2 mesures issues de la couche technique si aucune arête MITIGATES directe
            if not direct_mits:
                target_layer = surface_to_layer.get(th.surface, "Accès, Identités & Supply Chain")
                for pb in technical_playbook:
                    if pb["layer"] == target_layer or target_layer not in {p["layer"] for p in technical_playbook}:
                        for ma in pb["actions"][:2]:
                            direct_mits.append({
                                "title": ma["title"],
                                "priority": ma["priority"],
                                "owner": ma["owner"],
                                "referentiel": ma["referentiel"],
                                "source_ref": ma["source_ref"],
                                "node_id": ma["id"],
                                "link_type": "layer",
                            })
                        if direct_mits:
                            break

            codes_str = " · ".join(th.framework_codes[:3])
            step_1 = th.entry_point_fr or f"Exploitation de la surface « {th.surface} » via les entrées exposées."
            step_2 = th.trigger_logic + (f" ({codes_str})" if codes_str else "")
            step_3 = th.impact_fr or "Compromission de la confidentialité, de l'intégrité des actions ou de la fiabilité du système."

            risk_scenarios.append({
                "id": f"SC-{idx_t:02d}",
                "threat_id": th.threat_id,
                "title": th.title_fr,
                "severity": th.severity,
                "surface": th.surface,
                "step_1_entry": step_1,
                "step_2_exploit": step_2,
                "step_3_impact": step_3,
                "blind_spot": th.blind_spot_note,
                "framework_codes": th.framework_codes,
                "source_nodes": src_nodes[:4],
                "direct_mitigations": direct_mits[:3],
                "origin": "graph_and_reasoning",
            })

        # (b) Découverte pure depuis le graphe (pipeline inversé) : garantit de vrais scénarios MITRE ATLAS / OWASP
        # même sur un sujet technique inédit qui n'aurait déclenché aucune règle combinatoire.
        generic_section_re = _re.compile(
            r"\b(attack\s+classification|terminology|introduction|overview|taxonomy\s+overview|"
            r"obtain\s+capabilities|indicator\s+removal|active\s+scanning|acquire\s+public|"
            r"acquire\s+infrastructure|stage\s+capabilities|establish\s+accounts|"
            r"search\s+open|discover\s+ai\s+artifacts|effacement\s+de\s+traces|"
            r"acquisition\s+de\s+capacit|acquisition\s+d'artefacts|scan\s+actif)\b",
            _re.I,
        )
        ext_def_allow_re = _re.compile(
            r"\b(phishing|spearphishing|hameçonnage|deepfake|impersonation|usurpation|"
            r"social\s+engineering|ingénierie\s+sociale|clonage\s+vocal|voice|vishing|masquerading)\b",
            _re.I,
        )
        if len(risk_scenarios) < 3:
            for rk in top_risks_full:
                if len(risk_scenarios) >= 4:
                    break
                rk_id = rk["id"]
                rk_blob = f"{rk.get('title') or ''} {rk.get('short_summary') or ''}"
                if rk_id in covered_attack_nids or generic_section_re.search(rk_blob):
                    continue
                if intent == "defend_against_ai_attack" and not ext_def_allow_re.search(rk_blob):
                    continue
                covered_attack_nids.add(rk_id)
                surf = _infer_surface(f"{rk['title']} {rk.get('source_ref', '')} {rk.get('short_summary', '')}")
                mits: list[dict] = []
                for mid in mitigated_by_risk.get(rk_id, [])[:3]:
                    if mid in action_by_id:
                        ma = action_by_id[mid]
                        mits.append({
                            "title": ma["title"],
                            "priority": ma["priority"],
                            "owner": ma["owner"],
                            "referentiel": ma["referentiel"],
                            "source_ref": ma["source_ref"],
                            "node_id": ma["id"],
                            "link_type": "mitigates_edge",
                        })
                if not mits:
                    target_layer = surface_to_layer.get(surf, "Gouvernance, Tests & Résilience")
                    for pb in technical_playbook:
                        if pb["layer"] == target_layer:
                            for ma in pb["actions"][:2]:
                                mits.append({
                                    "title": ma["title"],
                                    "priority": ma["priority"],
                                    "owner": ma["owner"],
                                    "referentiel": ma["referentiel"],
                                    "source_ref": ma["source_ref"],
                                    "node_id": ma["id"],
                                    "link_type": "layer",
                                })
                            break

                sc_idx = len(risk_scenarios) + 1
                ref_tag = f"{rk['referentiel']} {rk.get('source_ref', '')}".strip()
                tactics = tactics_by_attack.get(rk_id, [])
                harms = harms_by_attack.get(rk_id, [])
                tactic_note = f" — tactique {tactics[0]}" if tactics else ""
                harm_note = (
                    f"Impact relié dans le graphe : {', '.join(harms[:2])}."
                    if harms
                    else f"Compromission directe de la surface « {surf} » (intégrité, confidentialité ou disponibilité)."
                )
                for m in mits:
                    evs = evidences_by_defense.get(m.get("node_id") or "", [])
                    if evs:
                        m["evidence_type"] = evs[0]
                risk_scenarios.append({
                    "id": f"SC-{sc_idx:02d}",
                    "threat_id": f"G-{sc_idx:02d}",
                    "title": rk["title"],
                    "severity": "elevee",
                    "surface": surf,
                    "step_1_entry": f"Exploitation ciblant la surface « {surf} »{tactic_note}.",
                    "step_2_exploit": f"{rk.get('short_summary') or rk['title']} ({ref_tag}).",
                    "step_3_impact": harm_note,
                    "blind_spot": None,
                    "framework_codes": [rk.get("source_ref") or rk["referentiel"]],
                    "source_nodes": [{"id": rk_id, "referentiel": rk["referentiel"], "source_ref": rk.get("source_ref", ""), "title": rk["title"]}],
                    "direct_mitigations": mits[:3],
                    "origin": "graph_discovery",
                })

    # Graphe décisionnel prouvé (8-12 nœuds CONCRETS en français, reliés aux sources officielles)
    dg_nodes: list[dict] = []
    dg_edges: list[dict] = []
    dg_seen: set[str] = set()

    def _add_dg_node(nid: str, label: str, col: int, role_kind: str, **meta) -> None:
        if nid in dg_seen:
            return
        dg_seen.add(nid)
        dg_nodes.append({
            "id": nid,
            "label": _truncate_words(label, 52),
            "col": col,
            "role_kind": role_kind,
            **meta,
        })

    def _add_dg_edge(src: str, tgt: str, label: str, kind: str) -> None:
        dg_edges.append({"source": src, "target": tgt, "label": label, "kind": kind})

    role_name = executive_summary.get("role") or "Système IA"
    root_ctx_id = "dg:context"
    if intent == "regulatory_lookup":
        root_label = "Question réglementaire\n(AI Act)"
    elif intent == "defend_against_ai_attack":
        root_label = "Votre organisation\n(Défense externe)"
    elif intent == "shadow_ai_governance":
        root_label = "Usages internes\n(Shadow AI)"
    else:
        root_label = f"Votre système\n({role_name})" if role_name != "Non précisé" else "Votre système IA"

    _add_dg_node(
        root_ctx_id,
        root_label,
        col=0,
        role_kind="context",
        referentiel="saisie",
    )

    if reasoning is not None and (risk_scenarios or reasoning.applicable_rules):
        surface_ids: dict[str, str] = {}
        threat_dg_ids: dict[str, str] = {}

        if intent == "regulatory_lookup":
            pilotage_nodes = [
                n for n in ref_nodes
                if n.family == Family.PILOTAGE and (
                    n.kind == "Sanction"
                    or any(yr in n.label_fr for yr in ("2025", "2026", "2027"))
                )
            ]
            sanc_nodes = [n for n in pilotage_nodes if n.kind == "Sanction"][:2]
            mile_nodes = [n for n in pilotage_nodes if n.kind == "Milestone"][:2]
            for pn in sanc_nodes + mile_nodes:
                pid = f"dg:pil:{pn.id}"
                disp, _ = _clean_title(pn, options.language)
                _add_dg_node(
                    pid,
                    disp,
                    col=1,
                    role_kind="sanction" if pn.kind == "Sanction" else "obligation",
                    item_id=pn.id,
                    referentiel=pn.provenance.source_id,
                    source_ref=pn.provenance.source_ref,
                )
                _add_dg_edge(root_ctx_id, pid, "encadre", "legal")
        else:
            for sc in risk_scenarios[:4]:
                surf = sc["surface"]
                if surf not in surface_ids:
                    sid = f"dg:surf:{len(surface_ids)}"
                    surface_ids[surf] = sid
                    _add_dg_node(sid, surf, col=0, role_kind="surface", referentiel="saisie")
                    _add_dg_edge(root_ctx_id, sid, "expose", "context")
                sid = surface_ids[surf]

                tid = f"dg:threat:{sc['threat_id']}"
                threat_dg_ids[sc["threat_id"]] = tid
                first_sn = (sc.get("source_nodes") or [{}])[0]
                _add_dg_node(
                    tid,
                    sc["title"],
                    col=1,
                    role_kind="threat",
                    item_id=first_sn.get("id"),
                    referentiel=first_sn.get("referentiel", ""),
                    source_ref=", ".join((sc.get("framework_codes") or [])[:2]),
                )
                _add_dg_edge(sid, tid, "menace", "attack")

        if reasoning.recommended_actions:
            for act in reasoning.recommended_actions[:4]:
                aid = f"dg:act:{act.code}"
                _add_dg_node(
                    aid,
                    f"{act.code} · {act.title_fr}",
                    col=2,
                    role_kind="barrier",
                    item_id=act.node_id,
                    referentiel=act.referentiel or "",
                    source_ref=", ".join(act.sources_cited[:2]),
                    priority=act.priority,
                    owner=act.owner,
                )
                linked_any = False
                for lt in act.linked_threat_ids:
                    if lt in threat_dg_ids:
                        _add_dg_edge(aid, threat_dg_ids[lt], "atténue", "defense")
                        linked_any = True
                if not linked_any:
                    _add_dg_edge(aid, root_ctx_id, "encadre", "defense")
        else:
            # Si actions vides (sujet inédit découvert dans le graphe), afficher directement les mitigations MITIGATES
            for idx_s, sc in enumerate(risk_scenarios[:3]):
                for m in (sc.get("direct_mitigations") or [])[:1]:
                    aid = f"dg:gmit:{idx_s}"
                    _add_dg_node(
                        aid,
                        m["title"],
                        col=2,
                        role_kind="barrier",
                        item_id=m.get("node_id"),
                        referentiel=m.get("referentiel", ""),
                        source_ref=m.get("source_ref", ""),
                        priority=m.get("priority", "P1"),
                        owner=m.get("owner", ""),
                    )
                    if sc["threat_id"] in threat_dg_ids:
                        _add_dg_edge(aid, threat_dg_ids[sc["threat_id"]], "atténue", "defense")

        obl_anchor = list(surface_ids.values())[:1] or [root_ctx_id]
        for rule in reasoning.applicable_rules[:3]:
            rid = f"dg:rule:{rule.rule_id}"
            _add_dg_node(
                rid,
                rule.title_fr,
                col=3,
                role_kind="sanction" if rule.severity == "alerte_critique" else "obligation",
                item_id=rule.node_id,
                referentiel="ai-act",
                source_ref=rule.article_ref,
            )
            _add_dg_edge(rid, obl_anchor[0], "impose", "legal")
    else:
        for m in (executive_summary.get("top_measures") or [])[:3]:
            _add_dg_node(m["id"], m.get("title") or "Mesure", col=2, role_kind="barrier", item_id=m["id"], referentiel=m.get("referentiel", ""))
            _add_dg_edge(root_ctx_id, m["id"], "recommande", "defense")

    if intent == "regulatory_lookup":
        dg_cols = [
            {"index": 0, "title": "Question"},
            {"index": 1, "title": "Sanctions & jalons"},
            {"index": 2, "title": "Priorités gouvernance"},
            {"index": 3, "title": "Articles AI Act"},
        ]
    else:
        dg_cols = [
            {"index": 0, "title": "Votre architecture"},
            {"index": 1, "title": "Scénarios de risque"},
            {"index": 2, "title": "Sécurisation directe"},
            {"index": 3, "title": "Obligations AI Act"},
        ]

    decision_graph = {
        "columns": dg_cols,
        "nodes": dg_nodes,
        "edges": dg_edges,
    }

    # Garantir que TOUT item_id cliquable dans decision_graph ou risk_scenarios figure dans par_referentiel (zéro clic mort / incohérent)
    indexed_ids: set[str] = set()
    for pr in par_referentiel:
        for b in ("obligations_exigences", "recommandations_methodes", "risques_techniques_attaque", "vulnerabilites", "dommages", "objectifs_controle", "mesures", "sanctions_echeances"):
            for it in getattr(pr, b, []):
                indexed_ids.add(it.id)
    referenced_click_ids: set[str] = set()
    for dn in dg_nodes:
        if dn.get("item_id"):
            referenced_click_ids.add(dn["item_id"])
    for sc in risk_scenarios:
        for sn in (sc.get("source_nodes") or []):
            if sn.get("id"):
                referenced_click_ids.add(sn["id"])
        for m in (sc.get("direct_mitigations") or []):
            if m.get("node_id"):
                referenced_click_ids.add(m["node_id"])
    if reasoning is not None:
        for r in reasoning.applicable_rules:
            if r.node_id:
                referenced_click_ids.add(r.node_id)
        for act in reasoning.recommended_actions:
            if act.node_id:
                referenced_click_ids.add(act.node_id)
    missing_click_ids = [cid for cid in referenced_click_ids if cid not in indexed_ids and cid in traversal.nodes]
    if missing_click_ids:
        pr_by_src = {pr.referentiel: pr for pr in par_referentiel}
        for cid in missing_click_ids:
            node = traversal.nodes[cid]
            trust_tier, trust_label = _trust_metadata(node)
            bucket = _bucket_for_node(node)
            path = traversal.paths.get(node.id, [])
            excerpt = (node.text or node.definition or "")[:max_excerpt] or None
            disp_title, official_sub = _clean_title(node, options.language, parent_label=parent_labels.get(node.id))
            item = RelevanceItem(
                id=node.id,
                title=disp_title,
                short_summary=_short_summary(node),
                badges={
                    "kind": node.kind,
                    "family": node.family.value,
                    "force": node.force.value if node.force else None,
                    "review_status": node.provenance.review_status.value,
                    "asserted_by": node.provenance.asserted_by.value,
                    "trust_tier": trust_tier,
                    "trust_label": trust_label,
                    "official_title": official_sub,
                    "version": node.provenance.source_version,
                    "score": traversal.scores.get(node.id, 0.0),
                },
                relevance_phrase=_template_relevance_phrase(node, path, options.language),
                source_excerpt=excerpt,
                source_ref=node.provenance.source_ref,
                source_url=node.provenance.source_url,
                retrieved_at=node.provenance.retrieved_at.isoformat() if node.provenance.retrieved_at else None,
                review_status=node.provenance.review_status,
                pourquoi=path,
            )
            pr_obj = pr_by_src.get(node.provenance.source_id)
            if pr_obj is None:
                pr_obj = ParReferentiel(referentiel=node.provenance.source_id, version=node.provenance.source_version)
                par_referentiel.append(pr_obj)
                pr_by_src[node.provenance.source_id] = pr_obj
            getattr(pr_obj, bucket).append(item)

    return AnalyzeResponse(
        situation=clean_situation,
        coverage=coverage,
        display_mode=display_mode,
        executive_summary=executive_summary,
        reasoning_report=reasoning_report,
        risk_scenarios=risk_scenarios,
        technical_playbook=technical_playbook,
        attack_chains=attack_chains,
        decision_graph=decision_graph,
        par_referentiel=par_referentiel,
        graph=GraphResult(nodes=graph_nodes, edges=graph_edges, family_view=family_view),
        summary=summary,
        questions=_build_questions(clean_situation),
        trace=traversal.trace,
        assumptions=assumptions,
        warnings=all_warnings,
    )
