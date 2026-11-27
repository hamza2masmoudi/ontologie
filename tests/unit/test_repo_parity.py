# tests/unit/test_repo_parity.py
# Test de parité Neo4jRepo vs MemoryRepo — mêmes requêtes, mêmes résultats

import os
import pytest
import pytest_asyncio
from cartographe.repo import Neo4jRepo, MemoryRepo
from cartographe.models import (
    NodeBase, EdgeBase, Provenance,
    Family, EdgeType,
)


@pytest_asyncio.fixture
async def memory_repo():
    repo = MemoryRepo()
    await repo.connect()
    yield repo
    await repo.close()


@pytest_asyncio.fixture(params=["memory", "neo4j"])
async def repo(request):
    if request.param == "memory":
        r = MemoryRepo()
        await r.connect()
        yield r
        await r.close()
    else:
        if not os.getenv("NEO4J_URI"):
            pytest.skip("NEO4J_URI not set")
        r = Neo4jRepo(
            os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            os.getenv("NEO4J_USER", "neo4j"),
            os.getenv("NEO4J_PASSWORD", "password"),
        )
        await r.connect()
        await r.delete_all()
        yield r
        await r.close()


SAMPLE_NODES = [
    NodeBase(
        id="test:prov:1",
        label_fr="Article 5",
        family=Family.ELEMENT,
        kind="Provision",
        number="Art. 5",
        text="Les pratiques interdites sont...",
        provenance=Provenance(
            source_id="ai-act", source_version="2024-1689",
            source_ref="Art. 5", source_url="https://eur-lex.europa.eu",
        ),
    ),
    NodeBase(
        id="test:norm:1",
        label_fr="Interdiction manipulation subliminale",
        family=Family.ELEMENT,
        kind="Norm",
        force="Obligation légale",
        authority="UE",
        text="Interdit les systèmes utilisant techniques subliminales",
        provenance=Provenance(
            source_id="ai-act", source_version="2024-1689",
            source_ref="Art. 5(1)a", source_url="https://eur-lex.europa.eu",
        ),
    ),
    NodeBase(
        id="test:prohibited:1",
        label_fr="Manipulation subliminale",
        family=Family.VOLET_ATTAQUE,
        kind="ProhibitedUse",
        text="Pratique interdite Art. 5(1)a",
        provenance=Provenance(
            source_id="ai-act", source_version="2024-1689",
            source_ref="Art. 5(1)a", source_url="https://eur-lex.europa.eu",
        ),
    ),
]

SAMPLE_EDGES = [
    EdgeBase(
        source_id="test:prov:1",
        target_id="test:norm:1",
        type=EdgeType.EXPRESSES,
        modality_marker="shall_be_prohibited",
        provenance=Provenance(
            source_id="ai-act", source_version="2024-1689",
            source_ref="Art. 5(1)a", source_url="https://eur-lex.europa.eu",
        ),
    ),
    EdgeBase(
        source_id="test:norm:1",
        target_id="test:prohibited:1",
        type=EdgeType.PART_OF,
        provenance=Provenance(
            source_id="ai-act", source_version="2024-1689",
            source_ref="Art. 5(1)a", source_url="https://eur-lex.europa.eu",
        ),
    ),
]


async def _populate_repo(repo):
    for node in SAMPLE_NODES:
        await repo.create_node(node)
    for edge in SAMPLE_EDGES:
        await repo.create_edge(edge)


class TestRepoParity:
    """Tests qui s'exécutent sur les DEUX repos et vérifient résultats identiques."""

    async def test_get_node(self, repo):
        await _populate_repo(repo)
        node = await repo.get_node("test:prov:1")
        assert node is not None
        assert node.id == "test:prov:1"
        assert node.label_fr == "Article 5"
        assert node.family == Family.ELEMENT
        assert node.kind == "Provision"

    async def test_get_node_not_found(self, repo):
        node = await repo.get_node("nonexistent")
        assert node is None

    async def test_get_neighbors_outgoing(self, repo):
        await _populate_repo(repo)
        neighbors = await repo.get_neighbors("test:prov:1", direction="outgoing")
        assert len(neighbors) == 1
        edge, target = neighbors[0]
        assert edge.type == EdgeType.EXPRESSES
        assert target.id == "test:norm:1"

    async def test_get_neighbors_incoming(self, repo):
        await _populate_repo(repo)
        neighbors = await repo.get_neighbors("test:norm:1", direction="incoming")
        assert len(neighbors) == 1
        edge, source = neighbors[0]
        assert edge.type == EdgeType.EXPRESSES
        assert source.id == "test:prov:1"

    async def test_get_neighbors_filter_by_type(self, repo):
        await _populate_repo(repo)
        neighbors = await repo.get_neighbors(
            "test:prov:1", direction="outgoing", edge_types=[EdgeType.EXPRESSES],
        )
        assert len(neighbors) == 1

        neighbors = await repo.get_neighbors(
            "test:prov:1", direction="outgoing", edge_types=[EdgeType.PART_OF],
        )
        assert len(neighbors) == 0

    async def test_get_neighbors_filter_by_family(self, repo):
        await _populate_repo(repo)
        neighbors = await repo.get_neighbors(
            "test:prov:1", direction="outgoing", target_families=[Family.ELEMENT],
        )
        assert len(neighbors) == 1
        assert neighbors[0][1].family == Family.ELEMENT

        neighbors = await repo.get_neighbors(
            "test:prov:1", direction="outgoing", target_families=[Family.VOLET_ATTAQUE],
        )
        assert len(neighbors) == 0

    async def test_get_ancestors_subclass_of(self, repo):
        child = NodeBase(
            id="test:child",
            label_fr="Enfant", family=Family.SYSTEME_IA, kind="Model",
            provenance=Provenance(source_id="test", source_version="1", source_ref="x", source_url="x"),
        )
        parent = NodeBase(
            id="test:parent",
            label_fr="Parent", family=Family.SYSTEME_IA, kind="Model",
            provenance=Provenance(source_id="test", source_version="1", source_ref="x", source_url="x"),
        )
        await repo.create_node(child)
        await repo.create_node(parent)
        await repo.create_edge(EdgeBase(
            source_id="test:child", target_id="test:parent",
            type=EdgeType.SUBCLASS_OF,
            provenance=Provenance(source_id="test", source_version="1", source_ref="x", source_url="x"),
        ))

        ancestors = await repo.get_ancestors_subclass_of("test:child", max_depth=5)
        assert len(ancestors) == 1
        assert ancestors[0].id == "test:parent"

    async def test_fulltext_search(self, repo):
        await _populate_repo(repo)
        results = await repo.fulltext_search("manipulation", limit=10)
        assert len(results) >= 1
        node, score = results[0]
        assert "manipulation" in (node.text or "").lower() or "manipulation" in node.label_fr.lower()
        assert 0 <= score <= 1

    async def test_count_nodes(self, repo):
        await _populate_repo(repo)
        assert await repo.count_nodes() == 3
        assert await repo.count_nodes(family=Family.ELEMENT) == 2
        assert await repo.count_nodes(family=Family.VOLET_ATTAQUE) == 1

    async def test_count_edges(self, repo):
        await _populate_repo(repo)
        assert await repo.count_edges() == 2
        assert await repo.count_edges(edge_type=EdgeType.EXPRESSES) == 1


class TestMemoryRepoOnly:
    """Tests spécifiques à MemoryRepo (pas de Neo4j requis)."""

    async def test_vector_search_returns_empty(self, memory_repo):
        results = await memory_repo.vector_search([0.1] * 10, limit=5)
        assert results == []

    async def test_delete_all(self, memory_repo):
        await _populate_repo(memory_repo)
        await memory_repo.delete_all()
        assert await memory_repo.count_nodes() == 0
        assert await memory_repo.count_edges() == 0

    async def test_constraint_violation_duplicate_id(self, memory_repo):
        node = SAMPLE_NODES[0]
        await memory_repo.create_node(node)
        with pytest.raises(Exception):
            await memory_repo.create_node(node)

    async def test_edge_requires_existing_nodes(self, memory_repo):
        edge = EdgeBase(
            source_id="nonexistent", target_id="test:norm:1",
            type=EdgeType.EXPRESSES,
            provenance=Provenance(source_id="test", source_version="1", source_ref="x", source_url="x"),
        )
        with pytest.raises(Exception):
            await memory_repo.create_edge(edge)
