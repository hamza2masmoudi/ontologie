"""tests/contract/test_api_contract.py — Tests de contrat API FastAPI (/v1/*)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from cartographe.api.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_root_serves_html(client: TestClient):
    r = client.get("/")
    assert r.status_code == 200
    assert "Cartographe" in r.text
    assert "Aide à l'analyse, pas un avis juridique" in r.text


def test_health_endpoint(client: TestClient):
    r = client.get("/v1/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "neo4j_connected" in data
    assert "ollama_available" in data


def test_sources_endpoint(client: TestClient):
    r = client.get("/v1/sources")
    assert r.status_code == 200
    sources = r.json()
    assert len(sources) >= 8
    by_id = {s["source_id"]: s for s in sources}
    assert by_id["nist-ai-rmf"]["loaded_count"] == 701
    assert by_id["mitre-atlas"]["loaded_count"] == 358
    assert by_id["ai-act"]["status"] == "loaded"
    assert by_id["ai-act"]["loaded_count"] > 1000


def test_glossary_endpoint(client: TestClient):
    r = client.get("/v1/glossary")
    assert r.status_code == 200
    entries = r.json()
    assert len(entries) >= 30
    assert all(e["id"].startswith("concept:") and e["label_fr"] for e in entries)


def test_stats_endpoint(client: TestClient):
    r = client.get("/v1/stats")
    assert r.status_code == 200
    data = r.json()
    assert data["node_counts"]["total"] >= 1500
    assert data["edge_counts"]["total"] >= 3200


def test_analyze_in_scope(client: TestClient):
    r = client.post(
        "/v1/analyze",
        json={
            "text": "Chatbot RAG interne sur un LLM exposé via API. Quels risques de prompt injection et quelles mesures ?",
            "options": {"depth": 2, "include_unreviewed": True, "language": "fr"},
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["situation"]["contexte"]["out_of_scope"] is False
    assert len(data["par_referentiel"]) >= 2
    assert len(data["graph"]["family_view"]) == 6
    assert "pas un avis juridique" in data["summary"].lower()


def test_analyze_out_of_scope(client: TestClient):
    r = client.post(
        "/v1/analyze",
        json={"text": "Recette de crêpes bretonnes au beurre salé", "options": {"depth": 2}},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["situation"]["contexte"]["out_of_scope"] is True
    assert data["par_referentiel"] == []
    assert data["graph"]["nodes"] == []


def test_node_detail_endpoint(client: TestClient):
    r = client.get("/v1/node/nist-ai-rmf:1.0:subcategory-GOVERN-1.1")
    assert r.status_code == 200
    data = r.json()
    assert data["node"]["id"] == "nist-ai-rmf:1.0:subcategory-GOVERN-1.1"
    assert len(data["incoming_edges"]) + len(data["outgoing_edges"]) > 0


def test_node_not_found(client: TestClient):
    r = client.get("/v1/node/does-not-exist:1.0:999")
    assert r.status_code == 404
