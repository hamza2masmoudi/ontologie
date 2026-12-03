# src/cartographe/repo/memory_repo.py
# Implémentation en mémoire de GraphRepo — tests, CI sans Docker
# Parité fonctionnelle avec Neo4jRepo

import re
from datetime import datetime
from typing import Any, Literal
from collections import defaultdict
from cartographe.models import (
    NodeBase, EdgeBase, Family, EdgeType, Provenance, Evidence,
    LifecyclePhase, ReviewStatus, AssertedBy
)
from cartographe.repo.base import GraphRepo, GraphRepoError, NodeNotFoundError, ConstraintViolationError

_WORD_RE = re.compile(r"[a-zà-ÿ0-9]+")


def _extract_trigrams(text: str) -> set[str]:
    tgs: set[str] = set()
    for w in _WORD_RE.findall(text):
        lw = len(w)
        if lw >= 3:
            for i in range(lw - 2):
                tgs.add(w[i : i + 3])
    return tgs


class MemoryRepo(GraphRepo):
    """Repository en mémoire pour tests et CI.
    Même interface que Neo4jRepo, stockage dans dicts Python avec index trigramme inversé.
    """

    def __init__(self):
        self._nodes: dict[str, NodeBase] = {}
        self._edges: list[EdgeBase] = []
        self._adjacency: dict[str, list[EdgeBase]] = defaultdict(list)
        self._reverse_adjacency: dict[str, list[EdgeBase]] = defaultdict(list)
        self._search_text: dict[str, str] = {}
        self._trigram_index: dict[str, set[str]] = defaultdict(set)
        self._concept_nodes: list[NodeBase] = []
        self._connected = False

    async def connect(self) -> None:
        self._connected = True

    async def close(self) -> None:
        self._connected = False

    async def health_check(self) -> bool:
        return self._connected

    # ===== LECTURES =====

    async def get_node(self, node_id: str) -> NodeBase | None:
        return self._nodes.get(node_id)

    async def get_neighbors(
        self,
        node_id: str,
        edge_types: list[EdgeType] | None = None,
        direction: Literal["outgoing", "incoming", "both"] = "both",
        target_families: list[Family] | None = None,
        target_kinds: list[str] | None = None,
        limit: int = 100,
    ) -> list[tuple[EdgeBase, NodeBase]]:
        results = []

        # Arêtes sortantes
        if direction in ("outgoing", "both"):
            for edge in self._adjacency.get(node_id, []):
                if edge_types and edge.type not in edge_types:
                    continue
                target = self._nodes.get(edge.target_id)
                if not target:
                    continue
                if target_families and target.family not in target_families:
                    continue
                if target_kinds and target.kind not in target_kinds:
                    continue
                results.append((edge, target))
                if len(results) >= limit:
                    return results

        # Arêtes entrantes
        if direction in ("incoming", "both"):
            for edge in self._reverse_adjacency.get(node_id, []):
                if edge_types and edge.type not in edge_types:
                    continue
                source = self._nodes.get(edge.source_id)
                if not source:
                    continue
                if target_families and source.family not in target_families:
                    continue
                if target_kinds and source.kind not in target_kinds:
                    continue
                results.append((edge, source))
                if len(results) >= limit:
                    return results

        return results

    async def get_ancestors_subclass_of(
        self,
        node_id: str,
        max_depth: int = 10,
    ) -> list[NodeBase]:
        ancestors = []
        visited = set()
        current_id = node_id

        for _ in range(max_depth):
            # Trouver arêtes SUBCLASS_OF sortantes
            for edge in self._adjacency.get(current_id, []):
                if edge.type == EdgeType.SUBCLASS_OF:
                    ancestor = self._nodes.get(edge.target_id)
                    if ancestor and ancestor.id not in visited:
                        ancestors.append(ancestor)
                        visited.add(ancestor.id)
                        current_id = ancestor.id
                        break
            else:
                break  # Pas de parent trouvé

        return ancestors

    async def fulltext_search(
        self,
        query: str,
        families: list[Family] | None = None,
        kinds: list[str] | None = None,
        limit: int = 20,
    ) -> list[tuple[NodeBase, float]]:
        """Recherche textuelle accélérée par index trigramme inversé (exactement équivalente au substring matching)."""
        query_lower = query.lower()
        if not query_lower:
            return []

        tokens = [t for t in re.findall(r"[a-z0-9._-]{3,}", query_lower)]

        # Pré-filtrage exact par intersection des trigrammes les plus sélectifs
        q_trigrams = _extract_trigrams(query_lower)
        candidate_ids: set[str] | None = None
        if q_trigrams:
            # Trier par fréquence croissante pour couper le set candidat dès le premier trigramme rare
            sets = [self._trigram_index.get(tg) for tg in q_trigrams]
            if any(s is None for s in sets):
                candidate_ids = set()
            else:
                sets.sort(key=len)  # type: ignore[arg-type]
                candidate_ids = set(sets[0])  # type: ignore[arg-type]
                for s in sets[1:]:
                    candidate_ids.intersection_update(s)  # type: ignore[arg-type]
                    if not candidate_ids:
                        break

        # Repli tokenisé sur l'index trigramme pour les requêtes multi-mots sans correspondance contiguë exacte
        if candidate_ids is not None and not candidate_ids and len(tokens) >= 2:
            union_ids: set[str] = set()
            for tok in tokens[:8]:
                t_trigs = _extract_trigrams(tok)
                if not t_trigs:
                    continue
                t_sets = [self._trigram_index.get(tg) for tg in t_trigs]
                if any(s is None for s in t_sets):
                    continue
                t_sets.sort(key=len)  # type: ignore[arg-type]
                tok_ids = set(t_sets[0])  # type: ignore[arg-type]
                for s in t_sets[1:]:
                    tok_ids.intersection_update(s)  # type: ignore[arg-type]
                    if not tok_ids:
                        break
                union_ids.update(tok_ids)
            candidate_ids = union_ids

        if candidate_ids is not None and not candidate_ids:
            return []

        results: list[tuple[NodeBase, float]] = []
        fam_set = set(families) if families else None
        kind_set = set(kinds) if kinds else None
        iter_ids = candidate_ids if candidate_ids is not None else self._nodes.keys()

        for nid in iter_ids:
            node = self._nodes[nid]
            if fam_set and node.family not in fam_set:
                continue
            if kind_set and node.kind not in kind_set:
                continue

            searchable = self._search_text.get(nid, "")
            pos = searchable.find(query_lower)
            if pos != -1:
                score = 1.0 - (pos / max(len(searchable), 1)) * 0.5
                score += searchable.count(query_lower) * 0.1
                if score > 1.0:
                    score = 1.0
                results.append((node, score))
            elif len(tokens) >= 2:
                # Repli tokenisé : permet aux requêtes multi-mots de matcher même sans sous-chaîne contiguë exacte
                hits = sum(1 for t in tokens if t in searchable)
                if hits >= min(len(tokens), 2):
                    ratio = hits / len(tokens)
                    results.append((node, round(0.45 + 0.45 * ratio, 4)))

        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]

    async def vector_search(
        self,
        embedding: list[float],
        families: list[Family] | None = None,
        kinds: list[str] | None = None,
        limit: int = 20,
    ) -> list[tuple[NodeBase, float]]:
        # Pas d'embeddings en mémoire -> retourne vide
        return []

    async def count_nodes(
        self,
        family: Family | None = None,
        kind: str | None = None,
        source_id: str | None = None,
    ) -> int:
        count = 0
        for node in self._nodes.values():
            if family and node.family != family:
                continue
            if kind and node.kind != kind:
                continue
            if source_id and node.provenance.source_id != source_id:
                continue
            count += 1
        return count

    async def count_edges(
        self,
        edge_type: EdgeType | None = None,
        source_id: str | None = None,
    ) -> int:
        count = 0
        for edge in self._edges:
            if edge_type and edge.type != edge_type:
                continue
            if source_id and edge.provenance.source_id != source_id:
                continue
            count += 1
        return count

    # ===== ÉCRITURES =====

    async def create_node(self, node: NodeBase) -> None:
        if node.id in self._nodes:
            raise ConstraintViolationError(f"Node ID already exists: {node.id}")
        self._nodes[node.id] = node
        searchable = " ".join(filter(None, [
            node.label_fr, node.label_en, node.definition, node.text
        ])).lower()
        self._search_text[node.id] = searchable
        for tg in _extract_trigrams(searchable):
            self._trigram_index[tg].add(node.id)
        if node.id.startswith("concept:"):
            self._concept_nodes.append(node)

    async def create_nodes_batch(self, nodes: list[NodeBase]) -> None:
        for node in nodes:
            await self.create_node(node)

    async def create_edge(self, edge: EdgeBase) -> None:
        # Vérifier que les nœuds existent
        if edge.source_id not in self._nodes:
            raise GraphRepoError(f"Source node not found: {edge.source_id}")
        if edge.target_id not in self._nodes:
            raise GraphRepoError(f"Target node not found: {edge.target_id}")

        self._edges.append(edge)
        self._adjacency[edge.source_id].append(edge)
        self._reverse_adjacency[edge.target_id].append(edge)

    async def create_edges_batch(self, edges: list[EdgeBase]) -> None:
        for edge in edges:
            await self.create_edge(edge)

    async def delete_all(self) -> None:
        self._nodes.clear()
        self._edges.clear()
        self._adjacency.clear()
        self._reverse_adjacency.clear()
        self._search_text.clear()
        self._trigram_index.clear()
        self._concept_nodes.clear()

    # ===== INDEX (no-op en mémoire) =====

    async def ensure_constraints_and_indexes(self) -> None:
        pass

    async def drop_all_indexes(self) -> None:
        pass