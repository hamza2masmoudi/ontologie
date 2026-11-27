# src/cartographe/repo/base.py
# Interface GraphRepo — ≈ 8 méthodes abstraites
# Implémentations: Neo4jRepo (prod), MemoryRepo (tests/CI)

from abc import ABC, abstractmethod
from typing import Any, Literal
from cartographe.models import NodeBase, EdgeBase, Family, EdgeType


class GraphRepo(ABC):
    """Interface abstraite pour l'accès au graphe de connaissances.
    Seules des lectures (execute_read, requêtes paramétrées) sont utilisées par le chemin applicatif.
    """

    @abstractmethod
    async def connect(self) -> None:
        """Établit la connexion."""
        pass

    @abstractmethod
    async def close(self) -> None:
        """Ferme la connexion."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Vérifie la connectivité."""
        pass

    # ===== LECTURES (chemin applicatif) =====

    @abstractmethod
    async def get_node(self, node_id: str) -> NodeBase | None:
        """Récupère un nœud par son ID."""
        pass

    @abstractmethod
    async def get_neighbors(
        self,
        node_id: str,
        edge_types: list[EdgeType] | None = None,
        direction: Literal["outgoing", "incoming", "both"] = "both",
        target_families: list[Family] | None = None,
        target_kinds: list[str] | None = None,
        limit: int = 100,
    ) -> list[tuple[EdgeBase, NodeBase]]:
        """Récupère les voisins d'un nœud avec les arêtes.
        Returns: liste de (edge, neighbor_node)
        """
        pass

    @abstractmethod
    async def get_ancestors_subclass_of(
        self,
        node_id: str,
        max_depth: int = 10,
    ) -> list[NodeBase]:
        """Récupère les ancêtres par SUBCLASS_OF (hiérarchie)."""
        pass

    @abstractmethod
    async def fulltext_search(
        self,
        query: str,
        families: list[Family] | None = None,
        kinds: list[str] | None = None,
        limit: int = 20,
    ) -> list[tuple[NodeBase, float]]:
        """Recherche fulltext (index Neo4j) avec score de pertinence.
        Returns: liste de (node, score)
        """
        pass

    @abstractmethod
    async def vector_search(
        self,
        embedding: list[float],
        families: list[Family] | None = None,
        kinds: list[str] | None = None,
        limit: int = 20,
    ) -> list[tuple[NodeBase, float]]:
        """Recherche vectorielle (index Neo4j) avec score de similarité.
        Returns: liste de (node, score)
        """
        pass

    @abstractmethod
    async def count_nodes(
        self,
        family: Family | None = None,
        kind: str | None = None,
        source_id: str | None = None,
    ) -> int:
        """Compte les nœuds (pour stats/verify)."""
        pass

    @abstractmethod
    async def count_edges(
        self,
        edge_type: EdgeType | None = None,
        source_id: str | None = None,
    ) -> int:
        """Compte les arêtes (pour stats/verify)."""
        pass

    # ===== ÉCRITURES (ingestion/load) =====

    @abstractmethod
    async def create_node(self, node: NodeBase) -> None:
        """Crée un nœud (avec contraintes d'unicité sur id)."""
        pass

    @abstractmethod
    async def create_nodes_batch(self, nodes: list[NodeBase]) -> None:
        """Crée des nœuds en batch."""
        pass

    @abstractmethod
    async def create_edge(self, edge: EdgeBase) -> None:
        """Crée une arête."""
        pass

    @abstractmethod
    async def create_edges_batch(self, edges: list[EdgeBase]) -> None:
        """Crée des arêtes en batch."""
        pass

    @abstractmethod
    async def delete_all(self) -> None:
        """Supprime tout le graphe (pour rebuild)."""
        pass

    # ===== INDEX / CONTRAINTES =====

    @abstractmethod
    async def ensure_constraints_and_indexes(self) -> None:
        """Crée les contraintes d'unicité et index fulltext/vector."""
        pass

    @abstractmethod
    async def drop_all_indexes(self) -> None:
        """Supprime tous les index (pour rebuild propre)."""
        pass


# ===== EXCEPTIONS =====

class GraphRepoError(Exception):
    """Erreur générique du repository."""
    pass


class NodeNotFoundError(GraphRepoError):
    """Nœud non trouvé."""
    pass


class ConstraintViolationError(GraphRepoError):
    """Violation de contrainte (ex: ID dupliqué)."""
    pass


class ConnectionError(GraphRepoError):
    """Erreur de connexion."""
    pass