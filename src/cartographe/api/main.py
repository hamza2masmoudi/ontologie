"""src/cartographe/api/main.py — FastAPI app : /v1/analyze, /v1/node/{id}, /v1/sources, /v1/glossary, /v1/stats, /v1/health."""

from __future__ import annotations

from collections import Counter
from contextlib import asynccontextmanager

import uvicorn
import yaml
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from cartographe.config import settings
from cartographe.ingest.fetchers import load_manifest
from cartographe.ingest.loader import load_into_repo
from cartographe.llm.client import LLMClient
from cartographe.models import (
    AnalyzeRequest,
    AnalyzeResponse,
    DiffRequest,
    DiffResponse,
    Family,
    GlossaryEntry,
    HealthResponse,
    NodeDetail,
    SourceInfo,
    StatsResponse,
)
from cartographe.repo import MemoryRepo, Neo4jRepo
from cartographe.repo.base import GraphRepo
from cartographe.retrieve.pipeline import analyze_text

_repo: GraphRepo | None = None
_llm: LLMClient | None = None


async def _init_repo() -> GraphRepo:
    """Connecte Neo4j si disponible, sinon repli sur MemoryRepo chargé depuis ontology/curated/."""
    try:
        neo = Neo4jRepo(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)
        await neo.connect()
        if await neo.health_check():
            return neo
        await neo.close()
    except Exception:
        pass

    mem = MemoryRepo()
    await mem.connect()
    await load_into_repo(mem, validate=False)
    return mem


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _repo, _llm
    _repo = await _init_repo()
    _llm = LLMClient()
    yield
    if _repo is not None:
        await _repo.close()
        _repo = None


app = FastAPI(
    title="Cartographe API",
    description="IA × Cyber ontology mapper — Aide à l'analyse, pas un avis juridique",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if settings.web_path.exists():
    app.mount("/static", StaticFiles(directory=settings.web_path), name="static")


async def get_repo_dep() -> GraphRepo:
    global _repo
    if _repo is None:
        _repo = await _init_repo()
    return _repo


def get_llm_dep() -> LLMClient:
    global _llm
    if _llm is None:
        _llm = LLMClient()
    return _llm


def verify_api_key(request: Request):
    if settings.api_key:
        api_key = request.headers.get("X-API-Key")
        if api_key != settings.api_key:
            raise HTTPException(status_code=401, detail="Invalid API key")


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def root():
    index_file = settings.web_path / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse("<h1>Cartographe</h1><p>Interface non construite. Voir /docs pour l'API.</p>")


@app.get("/v1/health", response_model=HealthResponse, tags=["System"])
async def health(repo: GraphRepo = Depends(get_repo_dep), llm: LLMClient = Depends(get_llm_dep)):
    repo_ok = await repo.health_check()
    ollama_ok = await llm.is_ollama_available()
    embed_ok = await llm.is_embeddings_available()
    return HealthResponse(
        status="ok" if repo_ok else "degraded",
        neo4j_connected=repo_ok and isinstance(repo, Neo4jRepo),
        ollama_available=ollama_ok,
        embeddings_available=embed_ok,
    )


@app.post("/v1/analyze", response_model=AnalyzeResponse, tags=["Analysis"])
async def analyze(
    request: AnalyzeRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    llm: LLMClient = Depends(get_llm_dep),
    _auth=Depends(verify_api_key),
):
    """Analyse un texte libre et retourne obligations, risques, mesures, graphe, trace."""
    return await analyze_text(request, repo, llm_client=llm)


@app.post("/v1/diff", response_model=DiffResponse, tags=["Analysis"])
async def diff_architectures(
    request: DiffRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    llm: LLMClient = Depends(get_llm_dep),
    _auth=Depends(verify_api_key),
):
    """Compare deux architectures (Avant / Après) et retourne le delta exact de risques, obligations et mesures."""
    before = await analyze_text(AnalyzeRequest(text=request.text_before, options=request.options), repo, llm_client=llm)
    after = await analyze_text(AnalyzeRequest(text=request.text_after, options=request.options), repo, llm_client=llm)

    def _collect(resp: AnalyzeResponse) -> dict[str, dict]:
        out: dict[str, dict] = {}
        buckets = (
            ("obligations_exigences", "obligation"),
            ("risques_techniques_attaque", "risk"),
            ("vulnerabilites", "risk"),
            ("dommages", "risk"),
            ("mesures", "measure"),
            ("objectifs_controle", "measure"),
            ("sanctions_echeances", "sanction"),
        )
        for pr in resp.par_referentiel:
            for bname, cat in buckets:
                for it in getattr(pr, bname, []):
                    out[it.id] = {
                        "id": it.id,
                        "cat": cat,
                        "title": it.title,
                        "short_summary": it.short_summary or it.title,
                        "referentiel": pr.referentiel,
                        "source_ref": it.source_ref,
                    }
        return out

    map_b = _collect(before)
    map_a = _collect(after)
    added_ids = [i for i in map_a if i not in map_b]
    removed_ids = [i for i in map_b if i not in map_a]
    unchanged_ids = [i for i in map_a if i in map_b]

    added_obligations = [map_a[i] for i in added_ids if map_a[i]["cat"] == "obligation"]
    added_risks = [map_a[i] for i in added_ids if map_a[i]["cat"] == "risk"]
    added_measures = [map_a[i] for i in added_ids if map_a[i]["cat"] == "measure"]
    added_sanctions = [map_a[i] for i in added_ids if map_a[i]["cat"] == "sanction"]

    headline = (
        f"Évolution détectée : +{len(added_risks)} nouveau(x) risque(s), "
        f"+{len(added_obligations)} nouvelle(s) obligation(s), "
        f"+{len(added_measures)} nouvelle(s) mesure(s), "
        f"+{len(added_sanctions)} sanction(s)/échéance(s) "
        f"({len(unchanged_ids)} inchangés, {len(removed_ids)} retirés)."
    )
    return DiffResponse(
        before_summary=before.executive_summary,
        after_summary=after.executive_summary,
        added_obligations=added_obligations[:20],
        added_risks=added_risks[:20],
        added_measures=added_measures[:20],
        added_sanctions=added_sanctions[:10],
        removed_count=len(removed_ids),
        unchanged_count=len(unchanged_ids),
        delta_headline=headline,
    )


@app.get("/v1/node/{node_id:path}", response_model=NodeDetail, tags=["Graph"])
async def get_node(node_id: str, repo: GraphRepo = Depends(get_repo_dep)):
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
async def list_sources(repo: GraphRepo = Depends(get_repo_dep)):
    """Liste les sources depuis manifest.yaml avec comptages en direct depuis le repo."""
    manifest = load_manifest()
    out: list[SourceInfo] = []
    for e in manifest.get("sources", []):
        sid = e["source_id"]
        live_count = await repo.count_nodes(source_id=sid)
        out.append(SourceInfo(
            source_id=sid,
            name=str(e.get("name", sid)),
            editor=str(e.get("editor", "")),
            tier=int(e.get("tier", 3)),
            version=str(e.get("version", "")),
            publication_date=str(e.get("publication_date", "")),
            licence=str(e.get("licence", "")),
            status=str(e.get("status", "not_loaded")),
            expected_count=str(e.get("expected_count", "")),
            loaded_count=live_count if live_count > 0 else int(e.get("loaded_count", 0)),
            reason=e.get("reason"),
        ))
    return out


@app.get("/v1/glossary", response_model=list[GlossaryEntry], tags=["Glossary"])
async def glossary():
    """Glossaire des concepts canoniques tirés de l'ontologie (ontology/concepts/*.yaml)."""
    cdir = settings.ontology_path / "concepts"
    entries: list[GlossaryEntry] = []
    if cdir.exists():
        for yaml_file in sorted(cdir.glob("*.yaml")):
            with open(yaml_file, encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            for c in data.get("concepts", []):
                entries.append(GlossaryEntry(
                    id=c["id"],
                    label_fr=c["label_fr"],
                    label_en=c.get("label_en"),
                    definition=c.get("definition"),
                    aliases=c.get("aliases", []),
                    authority=c.get("authority"),
                    rationale=c.get("rationale"),
                ))
    return entries


from pydantic import BaseModel, Field
from cartographe.review import load_human_reviews, record_human_review


class ReviewRequest(BaseModel):
    target_id: str = Field(..., min_length=1)
    decision: str = Field(..., pattern="^(validated|needs_human_review|rejected)$")
    reviewer: str = Field(default="human", max_length=80)
    note: str = Field(default="", max_length=300)


@app.post("/v1/review", tags=["Review"])
async def submit_review(
    req: ReviewRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    _auth=Depends(verify_api_key),
):
    """Enregistre une revue humaine explicite (R6) et met à jour le nœud en mémoire si chargé."""
    entry = record_human_review(req.target_id, req.decision, req.reviewer, req.note)
    if hasattr(repo, "_nodes") and req.target_id in repo._nodes:  # type: ignore[attr-defined]
        from cartographe.models import ReviewStatus
        if req.decision == "validated":
            repo._nodes[req.target_id].provenance.review_status = ReviewStatus.VALIDATED  # type: ignore[attr-defined]
    return {"status": "recorded", "review": entry}


@app.get("/v1/reviews", tags=["Review"])
async def list_reviews():
    """Liste les revues humaines enregistrées."""
    return {"reviews": load_human_reviews()}


@app.get("/v1/stats", response_model=StatsResponse, tags=["Stats"])
async def stats(repo: GraphRepo = Depends(get_repo_dep)):
    """Statistiques globales : sources, comptages nœuds/arêtes par famille, distribution review_status."""
    sources = await list_sources(repo)
    node_counts: dict[str, int] = {}
    for fam in Family:
        node_counts[fam.value] = await repo.count_nodes(family=fam.value)
    node_counts["total"] = await repo.count_nodes()

    edge_counts: dict[str, int] = {"total": await repo.count_edges()}
    review_dist: Counter[str] = Counter()
    if hasattr(repo, "_nodes"):
        for n in repo._nodes.values():  # type: ignore[attr-defined]
            review_dist[n.provenance.review_status.value] += 1

    return StatsResponse(
        sources=sources,
        node_counts=node_counts,
        edge_counts=edge_counts,
        review_status_distribution=dict(review_dist),
    )


if __name__ == "__main__":
    uvicorn.run(app, host=settings.host, port=settings.port)
