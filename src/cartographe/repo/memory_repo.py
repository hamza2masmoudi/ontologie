# src/cartographe/repo/memory_repo.py
# Implémentation en mémoire de GraphRepo — tests, CI sans Docker
# Parité fonctionnelle avec Neo4jRepo

from datetime import datetime
from typing import Any, Literal
from collections import defaultdict
from cartographe.models import (
    NodeBase, EdgeBase, Family, EdgeType, Provenance, Evidence,
    LifecyclePhase, ReviewStatus, AssertedBy
)
from cartographe.repo.base import GraphRepo, GraphRepoError, NodeNotFoundError, ConstraintViolationError


class MemoryRepo(GraphRepo):
    """Repository en mémoire pour tests et CI.
    Même interface que Neo4jRepo, stockage dans dicts Python.
    """

    def __init__(self):
        self._nodes: dict[str, NodeBase] = {}
        self._edges: list[EdgeBase] = []
        self._adjacency: dict[str, list[EdgeBase]] = defaultdict(list)
        self._reverse_adjacency: dict[str, list[EdgeBase]] = defaultdict(list)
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
        """Recherche textuelle simple (substring matching) avec score basique."""
        query_lower = query.lower()
        results = []

        for node in self._nodes.values():
            if families and node.family not in families:
                continue
            if kinds and node.kind not in kinds:
                continue

            # Calcul score basique
            score = 0.0
            searchable = " ".join(filter(None, [
                node.label_fr, node.label_en, node.definition, node.text
            ])).lower()

            if query_lower in searchable:
                # Score basé sur position et fréquence
                score = 1.0 - (searchable.find(query_lower) / max(len(searchable), 1)) * 0.5
                score += searchable.count(query_lower) * 0.1
                score = min(score, 1.0)
                results.append((node, score))

        # Trier par score décroissant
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

    # ===== INDEX (no-op en mémoire) =====

    async def ensure_constraints_and_indexes(self) -> None:
        pass

    async def drop_all_indexes(self) -> None:
        pass