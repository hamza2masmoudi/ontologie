"""src/cartographe/retrieve/traverse.py — Traversée multi-sauts dans GraphRepo (§5.3).

Étapes :
1. Héritage d'ancêtres SUBCLASS_OF à partir des concepts ancrés.
2. Recherche directe fulltext sur le texte saisi et les entités ancrées.
3. Expansion BFS jusqu'à `depth` (1..3) en conservant le chemin explicatif (`pourquoi`)
   et la distance minimale pour chaque nœud atteint.
4. Filtrage temporel (`as_of` sur valid_from/valid_to) et statut de revue (`include_unreviewed`).
"""

from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass
from typing import Any

from cartographe.models import (
    AssertedBy,
    EdgeBase,
    EdgeType,
    EntityAnchor,
    NodeBase,
    ReviewStatus,
    Situation,
)
from cartographe.repo.base import GraphRepo
from cartographe.reasoning.engine import ReasoningResult, is_node_excluded_by_reasoning
from cartographe.retrieve.score import compute_score


@dataclass
class TraversalResult:
    nodes: dict[str, NodeBase]
    edges: list[EdgeBase]
    paths: dict[str, list[str]]        # node_id -> liste d'étapes lisibles
    scores: dict[str, float]           # node_id -> score [0, 1)
    hops: dict[str, int]               # node_id -> distance minimale
    trace: list[dict[str, Any]]
    parent_labels: dict[str, str] | None = None  # subtechnique_id -> parent label
    requested_refs: set[str] | None = None
    pinned_rule_nodes: dict[str, str] | None = None  # rule_id -> exact official node_id


def _is_valid_at(node: NodeBase, as_of: str | None) -> bool:
    if not as_of:
        return True
    vf = node.provenance.valid_from
    vt = node.provenance.valid_to
    if vf and as_of < vf:
        return False
    if vt and as_of > vt:
        return False
    return True


def _edge_allowed(edge: EdgeBase, include_unreviewed: bool) -> bool:
    if include_unreviewed:
        return True
    # Les arêtes issues directement de la source officielle, de la spec, validées par humain,
    # ou les arêtes structurelles déterministes (hors MAPS_TO candidats non revus) passent.
    if edge.provenance.review_status == ReviewStatus.VALIDATED:
        return True
    if edge.provenance.asserted_by in (AssertedBy.SOURCE, AssertedBy.SPEC):
        return True
    if edge.provenance.asserted_by == AssertedBy.RULE and edge.type != EdgeType.MAPS_TO:
        return True
    return False


def _lexical_overlap(query_tokens: set[str], node: NodeBase) -> float:
    if not query_tokens:
        return 0.0
    txt = f"{node.label_fr} {node.label_en or ''} {node.definition or ''}".lower()
    node_tokens = set(re.findall(r"[a-zA-ZÀ-ÿ0-9]{3,}", txt))
    if not node_tokens:
        return 0.0
    inter = query_tokens & node_tokens
    return len(inter) / max(1, min(len(query_tokens), 8))


async def traverse_graph(
    text: str,
    anchors: list[EntityAnchor],
    situation: Situation,
    repo: GraphRepo,
    depth: int = 2,
    include_unreviewed: bool = False,
    as_of: str | None = None,
    reasoning: ReasoningResult | None = None,
) -> TraversalResult:
    """Exécute la traversée déterministe et retourne nœuds, arêtes, chemins et scores."""
    if situation.contexte.get("out_of_scope"):
        return TraversalResult(nodes={}, edges=[], paths={}, scores={}, hops={}, trace=[])

    safe_text = situation.contexte.get("safe_text") or text
    query_tokens = set(re.findall(r"[a-zA-ZÀ-ÿ0-9]{3,}", safe_text.lower()))
    trace: list[dict[str, Any]] = []

    nodes: dict[str, NodeBase] = {}
    edges_map: dict[tuple[str, str, str], EdgeBase] = {}
    paths: dict[str, list[str]] = {}
    hops: dict[str, int] = {}
    anchor_scores: dict[str, float] = {}
    edge_types_path: dict[str, list[str]] = {}

    queue: deque[str] = deque()

    def _register(
        node: NodeBase,
        hop: int,
        path: list[str],
        a_score: float,
        et_path: list[str],
    ) -> None:
        if not _is_valid_at(node, as_of):
            return
        if node.id not in nodes or hop < hops[node.id] or (hop == hops[node.id] and a_score > anchor_scores[node.id]):
            nodes[node.id] = node
            hops[node.id] = hop
            paths[node.id] = path
            anchor_scores[node.id] = a_score
            edge_types_path[node.id] = et_path

    # 1. Enregistrer les ancres + héritage SUBCLASS_OF
    seed_count = 0
    for anc in anchors:
        if not anc.concept_id:
            continue
        node = await repo.get_node(anc.concept_id)
        if not node:
            continue
        _register(node, 0, [f"Ancrage ({anc.anchor_status}) : '{anc.text}' → {node.label_fr}"], anc.score, [])
        queue.append(node.id)
        seed_count += 1

        # Ancêtres SUBCLASS_OF
        ancestors = await repo.get_ancestors_subclass_of(node.id)
        for idx_a, anc_node in enumerate(ancestors, 1):
            _register(
                anc_node,
                idx_a,
                [f"Ancrage '{anc.text}'", f"SUBCLASS_OF → {anc_node.label_fr}"],
                anc.score * 0.85,
                ["SUBCLASS_OF"] * idx_a,
            )
            queue.append(anc_node.id)

    trace.append({"step": "seed_anchors", "anchors": seed_count, "with_ancestors": len(nodes)})

    # 1b. Résolution exacte des règles AI Act prouvées (garantit le VRAI paragraphe juridique, jamais un alinéa au hasard)
    pinned_rule_nodes: dict[str, str] = {}
    if reasoning is not None and reasoning.applicable_rules:
        all_ai_act_nodes: list[NodeBase] = []
        raw_store = getattr(repo, "_nodes", None)
        if isinstance(raw_store, dict):
            all_ai_act_nodes = [
                n for n in raw_store.values()
                if n.provenance.source_id == "ai-act" and not n.id.startswith("concept:")
            ]
        for rule in reasoning.applicable_rules:
            art_num = int(rule.article_num or 0)
            if not art_num:
                continue
            art_pat = re.compile(rf"^Art\.\s*{art_num}(?!\d)", re.I)
            if all_ai_act_nodes:
                cands = [n for n in all_ai_act_nodes if art_pat.search((n.provenance.source_ref or "").strip())]
            else:
                hits = await repo.fulltext_search(f"Art. {art_num}", limit=30)
                cands = [n for n, _ in hits if n.provenance.source_id == "ai-act" and art_pat.search((n.provenance.source_ref or "").strip())]
            if not cands:
                continue

            chosen: NodeBase | None = None
            ref_l = (rule.article_ref or "").lower()
            # Cas spécifique Art. 5(1)(b) (vulnérabilité âge / handicap)
            if art_num == 5 and "(b)" in ref_l:
                for n in cands:
                    body = re.sub(r"\s+", " ", (n.text or n.label_fr or "").replace("\xa0", " ")).lower()
                    if "vulnérabilit" in body or "vulnerabilit" in body:
                        chosen = n
                        break
            if chosen is None:
                m_para = re.search(r"Art\.\s*\d+\((\d+)\)", rule.article_ref or "")
                wanted_para = int(m_para.group(1)) if m_para else 1
                para_pat = re.compile(rf"^\s*{wanted_para}\.\s+")
                # Pour Art. 99 / Art. 101 (amendes), prioriser les nœuds Sanction ;
                # pour Art. 113 (calendrier), écarter les nœuds d'Annexes rangés sous Art. 113(x).
                if art_num == 113:
                    cands = [
                        n for n in cands
                        if re.search(r"(?:applicable|vigueur|2025|2026|2027|2028|application|août|février)", (n.text or n.label_fr or ""), re.I)
                    ] or cands
                if art_num in (99, 101):
                    cands_sorted = sorted(cands, key=lambda n: (0 if n.kind == "Sanction" else (1 if n.kind == "Norm" else 2), n.id))
                else:
                    cands_sorted = sorted(cands, key=lambda n: (0 if n.kind == "Norm" else (1 if n.kind == "Provision" else 2), n.id))
                for n in cands_sorted:
                    body = re.sub(r"\s+", " ", (n.text or "").replace("\xa0", " ")).strip()
                    if para_pat.match(body):
                        chosen = n
                        break
                if chosen is None:
                    p1_pat = re.compile(r"^\s*1\.\s+")
                    for n in cands_sorted:
                        body = re.sub(r"\s+", " ", (n.text or "").replace("\xa0", " ")).strip()
                        if p1_pat.match(body):
                            chosen = n
                            break
                if chosen is None:
                    chosen = cands_sorted[0]

            if chosen is not None and _is_valid_at(chosen, as_of):
                pinned_rule_nodes[rule.rule_id] = chosen.id
                _register(
                    chosen,
                    0,
                    [f"Article AI Act applicable : {rule.article_ref}"],
                    0.96,
                    [],
                )
                queue.append(chosen.id)

    # 2. Recherche directe fulltext sur le texte saisi + expansion bilingue FR->EN + ciblage contextuel
    direct_hits = await repo.fulltext_search(safe_text, limit=30)
    extra_queries = [a.text for a in anchors[:6]]
    from cartographe.nlu.situation import load_cues
    fr_en = load_cues().get("fr_en_expansion", {})
    low_safe = safe_text.lower()
    for fr_term, en_list in fr_en.items():
        if fr_term in low_safe:
            extra_queries.extend(en_list)

    # Détection explicite des référentiels nommés dans la saisie (ne jamais renvoyer 0 quand demandés)
    requested_refs: set[str] = set()
    ref_patterns: list[tuple[str, str, list[str]]] = [
        (r"\bd3fend\b", "mitre-d3fend", ["Network Traffic Analysis", "Operating System Monitoring", "Process Analysis", "System Call Analysis", "Inbound Traffic Filtering", "Decoy"]),
        (r"\b(?:nist\s*)?800-?53\b", "nist-800-53-r5", ["SI-4", "AU-6", "AC-6", "IR-4", "SC-7", "RA-5", "SI-7", "AC-2"]),
        (r"\b(?:iso\s*(?:\/iec\s*)?42001|42001)\b", "iso-42001", ["ISO/IEC 42001 A.", "A.6", "A.7", "A.8", "A.9", "ISO/IEC 42001"]),
        (r"\bowasp\b", "owasp-llm-2026", ["LLM01", "LLM02", "LLM06", "ASI01", "ASI02"]),
        (r"\batlas\b", "mitre-atlas", ["Prompt Injection", "Poison", "Exfiltration"]),
        (r"\b(?:nist\s*)?csf\b", "nist-csf-2-0", ["GV.RM", "DE.CM", "PR.AA", "RS.MI"]),
        (r"\bai\s*act\b", "ai-act", ["Art. 4", "Art. 50"]),
    ]
    for pat, ref_id, ref_queries in ref_patterns:
        if re.search(pat, low_safe):
            requested_refs.add(ref_id)
            extra_queries.extend(ref_queries)

    # Ciblage contextuel par (rôle × qualification) pour aligner l'AI Act et couvrir les risques Annexe III
    q_hint = str(situation.contexte.get("qualification_hint") or "unknown").lower()
    role_str = str(situation.contexte.get("role_detecte") or "").lower()
    if q_hint == "high_risk_annex_iii":
        extra_queries.extend([
            "Harmful Bias", "Data Privacy", "Confabulation", "Human-AI Configuration",
            "Art. 9", "Art. 10", "Art. 13", "Art. 14", "Art. 15", "Art. 16", "Art. 17",
            "Art. 26", "Art. 27",
        ])
    elif q_hint == "prohibited":
        extra_queries.extend(["Art. 5", "pratique interdite"])
    elif q_hint == "gpai":
        extra_queries.extend(["Art. 53", "Art. 55"])
    else:
        if "deploy" in role_str or "déploy" in role_str:
            extra_queries.extend(["Art. 50", "Art. 4", "Art. 26"])
        else:
            extra_queries.extend(["Art. 50", "Art. 4"])

    # Ciblage OWASP Agentic / LLM conditionné à la modalité réelle détectée (évite toute pollution croisée
    # ex: "chariots autonomes" sans agent LLM, ou "faux emails de phishing" en défense externe).
    fs_trav = reasoning.fact_sheet if reasoning is not None else None
    is_ext_def_trav = bool(fs_trav and fs_trav.query_intent == "defend_against_ai_attack")
    comps_trav = set(fs_trav.components) if fs_trav else set()
    has_agent_trav = bool(comps_trav & {"agent_autonomous", "multi_agent", "mcp_tools"})
    has_llm_trav = bool(comps_trav & {"llm", "chatbot", "rag_vector_db", "agent_autonomous", "multi_agent"})
    has_rag_trav = "rag_vector_db" in comps_trav
    if not is_ext_def_trav:
        if has_agent_trav or (not comps_trav and re.search(r"\b(agent\s+ia|mcp|tool\s*use|appel\w*\s+d['’]outils?)\b", low_safe)):
            extra_queries.extend(["ASI01", "ASI02", "ASI03", "ASI05", "Tool Misuse", "Excessive Agency", "Agent Goal Hijack", "Prompt Injection"])
        if has_llm_trav or (not comps_trav and re.search(r"\b(llm|rag|vectoriel|embedding|chatbot|prompt)\b", low_safe)):
            llm_qs = ["LLM01", "LLM02", "LLM03", "Prompt Injection", "Sensitive Information Disclosure"]
            if has_rag_trav:
                llm_qs.extend(["LLM09", "Vector and Embedding"])
            extra_queries.extend(llm_qs)

    # Injecter les requêtes ciblées prouvées par le moteur d'applicabilité (Couche 2)
    if reasoning is not None:
        extra_queries.extend(reasoning.target_queries)

    # Normaliser "Article 53" -> "Art. 53" pour cibler directement les dispositions AI Act
    for art_num in re.findall(r"\b(?:article|art\.?)\s+(\d+)\b", safe_text, re.I):
        extra_queries.append(f"Art. {art_num}")
    # Ajouter les termes techniques EN extraits par le LLM local (si actif)
    for llm_term in situation.contexte.get("search_terms_en", []) or []:
        extra_queries.append(str(llm_term))
    if "defense_cyber_ia" in situation.directions or re.search(r"\b(soc|siem|edr|cti|alerte|confinement)\b", low_safe):
        extra_queries.extend([
            "Network Traffic Analysis", "Operating System Monitoring", "SI-4", "AU-6", "IR-4", "Poison", "evasion",
        ])
    if "attaque_ia" in situation.directions:
        extra_queries.append("phishing abuse misuse")

    seen_eq: set[str] = set()
    for q in extra_queries:
        ql = q.lower().strip()
        if not ql or ql in seen_eq:
            continue
        seen_eq.add(ql)
        for n, sc in await repo.fulltext_search(q, limit=8):
            direct_hits.append((n, sc))

    # 2b. Recherche sémantique hybride bge-m3 (RAM-only, fail-safe si Ollama hors ligne)
    # Permet de capter le vocabulaire métier français implicite tout en passant par les mêmes filtres anti-pollution.
    semantic_added = 0
    if not (fs_trav and fs_trav.query_intent == "regulatory_lookup"):
        from cartographe.repo.semantic_index import semantic_search
        sem_hits = await semantic_search(safe_text, top_k=14, min_sim=0.56)
        for sem_nid, sim_score in sem_hits:
            sem_node = await repo.get_node(sem_nid)
            if not sem_node:
                continue
            if not _is_valid_at(sem_node, as_of):
                continue
            if is_node_excluded_by_reasoning(sem_node, reasoning):
                continue
            if not include_unreviewed and sem_node.provenance.asserted_by not in (AssertedBy.SOURCE, AssertedBy.SPEC) and sem_node.provenance.review_status != ReviewStatus.VALIDATED:
                continue
            # Pondération calibrée : fort rappel sémantique sans écraser les correspondances exactes prouvées
            scaled = min(0.88, max(0.45, float(sim_score)))
            if sem_node.id not in nodes:
                semantic_added += 1
            _register(
                sem_node,
                0,
                [f"Rapprochement sémantique (bge-m3, cos={sim_score:.2f}) dans {sem_node.provenance.source_id} ({sem_node.provenance.source_ref})"],
                scaled,
                [],
            )
            queue.append(sem_node.id)

    direct_added = 0
    for n, raw_sc in direct_hits:
        if n.id.startswith("concept:"):
            continue
        if not _is_valid_at(n, as_of):
            continue
        if is_node_excluded_by_reasoning(n, reasoning):
            continue
        if not include_unreviewed and n.provenance.asserted_by not in (AssertedBy.SOURCE, AssertedBy.SPEC) and n.provenance.review_status != ReviewStatus.VALIDATED:
            continue
        sc = min(0.92, max(0.35, float(raw_sc)))
        if n.id not in nodes:
            direct_added += 1
        _register(
            n,
            0,
            [f"Correspondance directe dans {n.provenance.source_id} ({n.provenance.source_ref})"],
            sc,
            [],
        )
        queue.append(n.id)

    trace.append({
        "step": "direct_fulltext_and_semantic",
        "added_fulltext": direct_added,
        "added_semantic_bge_m3": semantic_added,
        "total_seeds": len(nodes),
        "requested_refs": sorted(requested_refs),
    })

    # 3. Expansion BFS jusqu'à `depth`
    visited_expanded: set[str] = set()
    max_expanded = 320
    while queue and len(nodes) < max_expanded:
        curr_id = queue.popleft()
        curr_hop = hops.get(curr_id, 0)
        if curr_hop >= depth or curr_id in visited_expanded:
            continue
        visited_expanded.add(curr_id)

        neighbors = await repo.get_neighbors(curr_id, direction="both", limit=25)
        for edge, nbr in neighbors:
            if not _edge_allowed(edge, include_unreviewed):
                continue
            if not _is_valid_at(nbr, as_of):
                continue
            if is_node_excluded_by_reasoning(nbr, reasoning):
                continue

            ekey = (edge.source_id, edge.target_id, edge.type.value)
            edges_map[ekey] = edge

            next_hop = curr_hop + 1
            curr_label = nodes[curr_id].label_fr
            step_desc = f"{curr_label} —[{edge.type.value}]→ {nbr.label_fr}"
            new_path = paths[curr_id] + [step_desc]
            new_ets = edge_types_path[curr_id] + [edge.type.value]
            is_new = nbr.id not in nodes
            _register(nbr, next_hop, new_path, anchor_scores[curr_id], new_ets)
            if is_new and next_hop < depth and len(nodes) < max_expanded:
                queue.append(nbr.id)

    # 3b. Garantie 1-saut : récupérer les mitigations OWASP/ATLAS/D3FEND/800-53 liées par MITIGATES + libellé parent des sous-techniques
    parent_labels: dict[str, str] = {}
    owasp_or_sub_ids = [
        nid for nid, n in list(nodes.items())
        if n.provenance.source_id.startswith("owasp-") or n.provenance.source_id == "mitre-atlas" or n.is_subtechnique
    ]
    for nid in owasp_or_sub_ids:
        neighbors = await repo.get_neighbors(nid, direction="both", limit=20)
        for edge, nbr in neighbors:
            if edge.type.value == "PART_OF" and edge.source_id == nid:
                parent_labels[nid] = nbr.label_fr
            if edge.type.value == "MITIGATES" and _edge_allowed(edge, include_unreviewed) and _is_valid_at(nbr, as_of) and not is_node_excluded_by_reasoning(nbr, reasoning):
                ekey = (edge.source_id, edge.target_id, edge.type.value)
                edges_map[ekey] = edge
                if nbr.id not in nodes:
                    step_desc = f"{nodes[nid].label_fr} ←[MITIGATES]— {nbr.label_fr}"
                    _register(
                        nbr,
                        min(depth, hops.get(nid, 0) + 1),
                        paths.get(nid, []) + [step_desc],
                        anchor_scores.get(nid, 0.7),
                        edge_types_path.get(nid, []) + ["MITIGATES"],
                    )

    # 4. Calculer le score déterministe pour chaque nœud (aligné rôle × qualification × référentiels demandés)
    detected_role_cid = situation.contexte.get("role_concept_id")
    roles_by_node: dict[str, set[str]] = {}
    for e in edges_map.values():
        if e.type.value == "IMPOSES_ON":
            roles_by_node.setdefault(e.source_id, set()).add(e.target_id)

    scores: dict[str, float] = {}
    for nid, node in nodes.items():
        lex = _lexical_overlap(query_tokens, node)
        rm = 0
        if detected_role_cid and nid in roles_by_node:
            rm = 1 if detected_role_cid in roles_by_node[nid] else -1
        scores[nid] = compute_score(
            node=node,
            anchor_score=anchor_scores.get(nid, 0.5),
            hops=hops.get(nid, 1),
            edge_types_along_path=edge_types_path.get(nid, []),
            lexical_overlap=lex,
            role_match=rm,
            role_label=situation.contexte.get("role_detecte"),
            qualification_hint=situation.contexte.get("qualification_hint"),
            requested_refs=requested_refs,
        )

    trace.append({
        "step": "bfs_expansion",
        "depth": depth,
        "nodes_reached": len(nodes),
        "edges_traversed": len(edges_map),
    })

    # Ne conserver que les arêtes dont les deux extrémités sont dans `nodes`
    final_edges = [
        e for e in edges_map.values()
        if e.source_id in nodes and e.target_id in nodes
    ]

    return TraversalResult(
        nodes=nodes,
        edges=final_edges,
        paths=paths,
        scores=scores,
        hops=hops,
        trace=trace,
        parent_labels=parent_labels,
        requested_refs=requested_refs,
        pinned_rule_nodes=pinned_rule_nodes,
    )
