# src/cartographe/api/main.py
# FastAPI app — endpoints: /v1/analyze, /v1/node/{id}, /v1/sources, /v1/glossary, /v1/stats, /v1/health

from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

from cartographe.config import settings
from cartographe.repo import Neo4jRepo, MemoryRepo, get_repo
from cartographe.models import (
    AnalyzeRequest, AnalyzeResponse, NodeDetail, SourceInfo,
    GlossaryEntry, StatsResponse, HealthResponse
)


# ===== LIFESPAN =====

_repo: Neo4jRepo | MemoryRepo | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _repo
    # Startup
    _repo = Neo4jRepo(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)
    await _repo.connect()
    yield
    # Shutdown
    await _repo.close()


app = FastAPI(
    title="Cartographe API",
    description="IA × Cyber ontology mapper — Aide à l'analyse, pas un avis juridique",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files (web UI)
app.mount("/static", StaticFiles(directory=settings.web_path), name="static")


# ===== DEPENDENCIES =====

async def get_repo_dep() -> Neo4jRepo | MemoryRepo:
    if _repo is None:
        raise HTTPException(status_code=503, detail="Repository not initialized")
    return _repo


def verify_api_key(request: Request):
    if settings.api_key:
        api_key = request.headers.get("X-API-Key")
        if api_key != settings.api_key:
            raise HTTPException(status_code=401, detail="Invalid API key")


# ===== ROUTES =====

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def root():
    """Sert l'interface web."""
    index_file = settings.web_path / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse("<h1>Cartographe</h1><p>Interface non construite. Voir /docs pour l'API.</p>")


@app.get("/v1/health", response_model=HealthResponse, tags=["System"])
async def health(repo=Depends(get_repo_dep)):
    """Health check."""
    neo4j_ok = await repo.health_check()
    return HealthResponse(
        status="ok" if neo4j_ok else "degraded",
        neo4j_connected=neo4j_ok,
        ollama_available=False,  # TODO: check Ollama
        embeddings_available=False,  # TODO: check embeddings
    )


@app.post("/v1/analyze", response_model=AnalyzeResponse, tags=["Analysis"])
async def analyze(
    request: AnalyzeRequest,
    repo=Depends(get_repo_dep),
    _auth=Depends(verify_api_key),
):
    """Analyse un texte libre et retourne obligations, risques, mesures, graphe, etc."""
    # TODO: Implémenter pipeline complet (situation, anchor, traverse, score, assemble)
    # Pour l'instant, retourne structure vide
    return AnalyzeResponse(
        situation=request.text,  # type: ignore - placeholder
        coverage={"exact": 0, "approx": 0, "non_couvert": 0, "concepts_non_couverts": []},
        par_referentiel=[],
        graph={"nodes": [], "edges": [], "family_view": []},
        summary="Pipeline non implémenté",
        questions=[],
        trace=[],
        assumptions=[],
        warnings=["Pipeline d'analyse non implémenté — retourne structure vide"],
    )


@app.get("/v1/node/{node_id}", response_model=NodeDetail, tags=["Graph"])
async def get_node(node_id: str, repo=Depends(get_repo_dep)):
    """Récupère un nœud avec ses arêtes entrantes/sortantes."""
    node = await repo.get_node(node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")

    incoming = await repo.get_neighbors(node_id, direction="incoming", limit=100)
    outgoing = await repo.get_neighbors(node_id, direction="outgoing", limit=100)

    return NodeDetail(
        node=node,
        incoming_edges=[e for e, _ in incoming],
        outgoing_edges=[e for e, _ in outgoing],
    )


@app.get("/v1/sources", response_model=list[SourceInfo], tags=["Sources"])
async def list_sources(repo=Depends(get_repo_dep)):
    """Liste les sources avec statut et comptages."""
    # TODO: Implémenter depuis manifest.yaml + comptages Neo4j
    return []


@app.get("/v1/glossary", response_model=list[GlossaryEntry], tags=["Glossary"])
async def glossary(repo=Depends(get_repo_dep)):
    """Glossaire des concepts canoniques (asserted_by=spec)."""
    # TODO: Query nodes with asserted_by=spec
    return []


@app.get("/v1/stats", response_model=StatsResponse, tags=["Stats"])
async def stats(repo=Depends(get_repo_dep)):
    """Statistiques globales: comptages nœuds/arêtes par famille, distribution review_status."""
    # TODO: Implémenter
    return StatsResponse(
        sources=[],
        node_counts={},
        edge_counts={},
        review_status_distribution={},
    )


if __name__ == "__main__":
    uvicorn.run(app, host=settings.host, port=settings.port)