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
    EntityAnchor,
    NodeBase,
    ReviewStatus,
    Situation,
)
from cartographe.repo.base import GraphRepo
from cartographe.retrieve.score import compute_score


@dataclass
class TraversalResult:
    nodes: dict[str, NodeBase]
    edges: list[EdgeBase]
    paths: dict[str, list[str]]        # node_id -> liste d'étapes lisibles
    scores: dict[str, float]           # node_id -> score [0, 1]
    hops: dict[str, int]               # node_id -> distance minimale
    trace: list[dict[str, Any]]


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
    # Les arêtes issues directement de la source officielle ou validées par humain passent ;
    # les assertions inférées (rule/llm) non revues sont masquées si include_unreviewed=False.
    if edge.provenance.review_status == ReviewStatus.VALIDATED:
        return True
    if edge.provenance.asserted_by in (AssertedBy.SOURCE, AssertedBy.SPEC):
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

    # 2. Recherche directe fulltext sur le texte saisi + expansion bilingue FR->EN
    direct_hits = await repo.fulltext_search(safe_text, limit=30)
    extra_queries = [a.text for a in anchors[:6]]
    from cartographe.nlu.situation import load_cues
    fr_en = load_cues().get("fr_en_expansion", {})
    low_safe = safe_text.lower()
    for fr_term, en_list in fr_en.items():
        if fr_term in low_safe:
            extra_queries.extend(en_list)
    # Normaliser "Article 53" -> "Art. 53" pour cibler directement les dispositions AI Act
    for art_num in re.findall(r"\b(?:article|art\.?)\s+(\d+)\b", safe_text, re.I):
        extra_queries.append(f"Art. {art_num}")
    # Ajouter les termes techniques EN extraits par le LLM local (si actif)
    for llm_term in situation.contexte.get("search_terms_en", []) or []:
        extra_queries.append(str(llm_term))
    if "defense_cyber_ia" in situation.directions:
        extra_queries.extend(["detection monitoring incident", "network traffic analysis"])
    if "attaque_ia" in situation.directions:
        extra_queries.append("phishing abuse misuse")

    seen_eq: set[str] = set()
    for q in extra_queries:
        ql = q.lower().strip()
        if not ql or ql in seen_eq:
            continue
        seen_eq.add(ql)
        for n, sc in await repo.fulltext_search(q, limit=10):
            direct_hits.append((n, sc))

    direct_added = 0
    for n, raw_sc in direct_hits:
        if n.id.startswith("concept:"):
            continue
        if not _is_valid_at(n, as_of):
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

    trace.append({"step": "direct_fulltext", "added": direct_added, "total_seeds": len(nodes)})

    # 3. Expansion BFS jusqu'à `depth`
    visited_expanded: set[str] = set()
    max_expanded = 250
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

    # 4. Calculer le score déterministe pour chaque nœud (avec pondération par rôle détecté)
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
    )
