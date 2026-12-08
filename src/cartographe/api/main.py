"""src/cartographe/api/main.py — FastAPI app : /v1/analyze, /v1/node/{id}, /v1/sources, /v1/glossary, /v1/stats, /v1/health."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import time
from collections import Counter, OrderedDict
from contextlib import asynccontextmanager

import uvicorn
import yaml
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from cartographe.config import settings
from cartographe.ingest.fetchers import load_manifest
from cartographe.ingest.loader import load_into_repo
from cartographe.llm.client import LLMClient
from cartographe.models import (
    AnalyzeRequest,
    AnalyzeResponse,
    AnalyzeV3Request,
    BriefResponse,
    DiffRequest,
    DiffResponse,
    DocExtractRequest,
    DocExtractResponse,
    Family,
    GlossaryEntry,
    HealthResponse,
    NarrateScenariosResponse,
    NodeDetail,
    NodeSummaryRequest,
    NodeSummaryResponse,
    ReferentielSummariesResponse,
    RefineRequest,
    RefineResponse,
    SourceInfo,
    StatsResponse,
    SynthesizeRequest,
)
from cartographe.nlu.doc_extract import extract_document_from_base64, is_ocr_available
from cartographe.nlu.vision_vlm import is_vlm_available
from cartographe.repo import MemoryRepo, Neo4jRepo
from cartographe.repo.base import GraphRepo
from cartographe.retrieve.pipeline import (
    analyze_text,
    generate_brief_for_response,
    generate_referentiel_summaries,
    generate_risk_scenario_narratives,
    generate_structured_overview,
    refine_analysis_live,
    stream_synthesis_markdown,
    summarize_node_plain_french,
    verify_prose_grounding,
)
from cartographe.retrieve.v3_view import build_ontology_graph, build_v3_payload

_repo: GraphRepo | None = None
_llm: LLMClient | None = None

# Cache LRU strictement en RAM (jamais sur disque — R8), indexé par SHA-256, TTL 30 min
_CACHE_MAX = 64
_CACHE_TTL_SECONDS = 1800.0
_analyze_cache: OrderedDict[str, tuple[float, AnalyzeResponse]] = OrderedDict()
_brief_cache: OrderedDict[str, tuple[float, BriefResponse]] = OrderedDict()
_overview_cache: OrderedDict[str, tuple[float, dict]] = OrderedDict()
_refsum_cache: OrderedDict[str, tuple[float, ReferentielSummariesResponse]] = OrderedDict()
_narrate_cache: OrderedDict[str, tuple[float, NarrateScenariosResponse]] = OrderedDict()


def _req_cache_key(request: AnalyzeRequest, *, include_brief_flag: bool) -> str:
    raw = (
        f"{request.text}|{request.options.depth}|{request.options.as_of}|"
        f"{request.options.include_unreviewed}|{request.options.language}|{include_brief_flag}"
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _lru_get(cache: OrderedDict, key: str):
    if key in cache:
        ts, val = cache[key]
        if (time.monotonic() - ts) > _CACHE_TTL_SECONDS:
            cache.pop(key, None)
            return None
        cache.move_to_end(key)
        return val
    return None


def _lru_put(cache: OrderedDict, key: str, value) -> None:
    cache[key] = (time.monotonic(), value)
    cache.move_to_end(key)
    while len(cache) > _CACHE_MAX:
        cache.popitem(last=False)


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
    # Préchargement non-bloquant du modèle local en mémoire Metal (keep_alive=30m)
    warmup_task = asyncio.create_task(_llm.warmup())
    yield
    warmup_task.cancel()
    if _llm is not None:
        await _llm.aclose()
        _llm = None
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
    allow_origins=[
        "http://127.0.0.1:8080",
        "http://localhost:8080",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"],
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
        api_key = request.headers.get("X-API-Key") or ""
        if not hmac.compare_digest(api_key, settings.api_key):
            raise HTTPException(status_code=401, detail="Invalid API key")


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def root():
    index_file = settings.web_path / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse("<h1>Cartographe</h1><p>Interface non construite. Voir /docs pour l'API.</p>")


@app.get("/methode", response_class=HTMLResponse, include_in_schema=False)
async def methode_page():
    page_file = settings.web_path / "methode.html"
    if page_file.exists():
        return FileResponse(page_file)
    raise HTTPException(status_code=404, detail="Page méthode introuvable")


@app.get("/flux", response_class=HTMLResponse, include_in_schema=False)
async def flux_page():
    page_file = settings.web_path.parent / "docs" / "flux_transparent_cartographe.html"
    if page_file.exists():
        return FileResponse(page_file)
    raise HTTPException(status_code=404, detail="Page flux introuvable")


@app.get("/comprendre", response_class=HTMLResponse, include_in_schema=False)
async def comprendre_page():
    page_file = settings.web_path.parent / "docs" / "comprendre_cartographe.html"
    if page_file.exists():
        return FileResponse(page_file)
    raise HTTPException(status_code=404, detail="Page comprendre introuvable")


@app.get("/v1/health", response_model=HealthResponse, tags=["System"])
async def health(repo: GraphRepo = Depends(get_repo_dep), llm: LLMClient = Depends(get_llm_dep)):
    repo_ok = await repo.health_check()
    mlx_ok = await llm.is_mlx_available()
    ollama_ok = await llm.is_ollama_available()
    embed_ok = await llm.is_embeddings_available()
    return HealthResponse(
        status="ok" if repo_ok else "degraded",
        neo4j_connected=repo_ok and isinstance(repo, Neo4jRepo),
        ollama_available=ollama_ok,
        embeddings_available=embed_ok,
        mlx_available=mlx_ok,
        ocr_available=is_ocr_available(),
        vlm_available=is_vlm_available(),
    )


@app.post("/v1/analyze", response_model=AnalyzeResponse, tags=["Analysis"])
async def analyze(
    request: AnalyzeRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    llm: LLMClient = Depends(get_llm_dep),
    _auth=Depends(verify_api_key),
):
    """Analyse rapide (graphe + chaînes + playbook). Si options.include_brief=False, répond en < 100 ms."""
    ckey = _req_cache_key(request, include_brief_flag=request.options.include_brief)
    cached = _lru_get(_analyze_cache, ckey)
    if cached is not None:
        return cached
    resp = await analyze_text(request, repo, llm_client=llm)
    _lru_put(_analyze_cache, ckey, resp)
    return resp


@app.post("/v1/brief", response_model=BriefResponse, tags=["Analysis"])
async def brief_endpoint(
    request: AnalyzeRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    llm: LLMClient = Depends(get_llm_dep),
    _auth=Depends(verify_api_key),
):
    """Génère uniquement la synthèse exécutive en langage naturel (appel asynchrone non-bloquant depuis l'UI)."""
    t0 = time.perf_counter()
    ckey = _req_cache_key(request, include_brief_flag=False)
    cached_brief = _lru_get(_brief_cache, ckey)
    if cached_brief is not None:
        return BriefResponse(
            llm_brief=cached_brief.llm_brief,
            llm_model=cached_brief.llm_model,
            elapsed_ms=int((time.perf_counter() - t0) * 1000),
        )

    # Réutiliser l'analyse déjà en cache RAM si présente (0 ms)
    base_resp = _lru_get(_analyze_cache, ckey)
    if base_resp is None:
        fast_req = request.model_copy(update={"options": request.options.model_copy(update={"include_brief": False})})
        base_resp = await analyze_text(fast_req, repo, llm_client=None)
        _lru_put(_analyze_cache, ckey, base_resp)

    brief = await generate_brief_for_response(request.text, base_resp, llm)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    out = BriefResponse(
        llm_brief=brief,
        llm_model=llm.resolved_model_name if brief else None,
        elapsed_ms=elapsed_ms,
    )
    if brief:
        _lru_put(_brief_cache, ckey, out)
    return out


_node_summary_cache: OrderedDict[str, tuple[float, NodeSummaryResponse]] = OrderedDict()


@app.post("/v1/summarize-node", response_model=NodeSummaryResponse, tags=["Analysis"])
async def summarize_node_endpoint(
    request: NodeSummaryRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    llm: LLMClient = Depends(get_llm_dep),
    _auth=Depends(verify_api_key),
):
    """Résume en 1 à 2 lignes en français clair un élément de référentiel (cache RAM sur node_id, R8)."""
    t0 = time.perf_counter()
    ckey = request.node_id.strip()
    cached = _lru_get(_node_summary_cache, ckey)
    if cached is not None:
        return NodeSummaryResponse(
            summary=cached.summary,
            llm_model=cached.llm_model,
            elapsed_ms=int((time.perf_counter() - t0) * 1000),
        )
    # Anti cache-poisoning : privilégier les champs canoniques issus du graphe local
    node = await repo.get_node(ckey)
    title = node.label_fr if node is not None else request.title
    referentiel = node.provenance.source_id if node is not None else request.referentiel
    source_ref = (node.provenance.source_ref or "") if node is not None else request.source_ref
    excerpt = (
        (node.text or node.definition or request.excerpt)
        if node is not None
        else request.excerpt
    )
    summary, model_name = await summarize_node_plain_french(
        title=title,
        referentiel=referentiel,
        source_ref=source_ref,
        excerpt=excerpt,
        llm_client=llm,
    )
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    out = NodeSummaryResponse(summary=summary, llm_model=model_name, elapsed_ms=elapsed_ms)
    if model_name and node is not None:
        _lru_put(_node_summary_cache, ckey, out)
    return out


@app.post("/v1/referentiel-summaries", response_model=ReferentielSummariesResponse, tags=["Analysis"])
async def referentiel_summaries_endpoint(
    request: AnalyzeRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    llm: LLMClient = Depends(get_llm_dep),
    _auth=Depends(verify_api_key),
):
    """Reformule en langage naturel non juridique ce que chaque référentiel mobilisé demande (appel groupé en arrière-plan)."""
    t0 = time.perf_counter()
    ckey = _req_cache_key(request, include_brief_flag=False)
    cached = _lru_get(_refsum_cache, ckey)
    if cached is not None:
        return ReferentielSummariesResponse(
            summaries=cached.summaries,
            llm_model=cached.llm_model,
            elapsed_ms=int((time.perf_counter() - t0) * 1000),
        )

    base_resp = _lru_get(_analyze_cache, ckey)
    if base_resp is None:
        fast_req = request.model_copy(update={"options": request.options.model_copy(update={"include_brief": False})})
        base_resp = await analyze_text(fast_req, repo, llm_client=None)
        _lru_put(_analyze_cache, ckey, base_resp)

    summaries, model_name = await generate_referentiel_summaries(request.text, base_resp, llm)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    out = ReferentielSummariesResponse(summaries=summaries, llm_model=model_name, elapsed_ms=elapsed_ms)
    if summaries and model_name and model_name != "déterministe":
        _lru_put(_refsum_cache, ckey, out)
    return out


@app.post("/v1/overview", tags=["Analysis"])
async def overview_endpoint(
    request: AnalyzeRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    llm: LLMClient = Depends(get_llm_dep),
    _auth=Depends(verify_api_key),
):
    """Synthèse exécutive structurée en 3 piliers (Conformité / Risques / Mesures), concise et scannable."""
    t0 = time.perf_counter()
    ckey = _req_cache_key(request, include_brief_flag=False)
    cached = _lru_get(_overview_cache, ckey)
    if cached is not None:
        return {**cached, "elapsed_ms": int((time.perf_counter() - t0) * 1000)}

    base_resp = _lru_get(_analyze_cache, ckey)
    if base_resp is None:
        fast_req = request.model_copy(update={"options": request.options.model_copy(update={"include_brief": False})})
        base_resp = await analyze_text(fast_req, repo, llm_client=None)
        _lru_put(_analyze_cache, ckey, base_resp)

    overview, model_name = await generate_structured_overview(request.text, base_resp, llm)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    out = {**overview, "llm_model": model_name, "elapsed_ms": elapsed_ms}
    if model_name and model_name != "déterministe":
        _lru_put(_overview_cache, ckey, out)
    return out


@app.post("/v1/narrate-scenarios", response_model=NarrateScenariosResponse, tags=["Analysis"])
async def narrate_scenarios_endpoint(
    request: AnalyzeRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    llm: LLMClient = Depends(get_llm_dep),
    _auth=Depends(verify_api_key),
):
    """Reformule les scénarios de risque / chemins d'attaque en français limpide adapté à l'architecture (appel en arrière-plan)."""
    t0 = time.perf_counter()
    ckey = _req_cache_key(request, include_brief_flag=False)
    cached = _lru_get(_narrate_cache, ckey)
    if cached is not None:
        return NarrateScenariosResponse(
            narratives=cached.narratives,
            llm_model=cached.llm_model,
            elapsed_ms=int((time.perf_counter() - t0) * 1000),
        )

    base_resp = _lru_get(_analyze_cache, ckey)
    if base_resp is None:
        fast_req = request.model_copy(update={"options": request.options.model_copy(update={"include_brief": False})})
        base_resp = await analyze_text(fast_req, repo, llm_client=None)
        _lru_put(_analyze_cache, ckey, base_resp)

    narratives, model_name = await generate_risk_scenario_narratives(request.text, base_resp, llm)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    out = NarrateScenariosResponse(narratives=narratives, llm_model=model_name, elapsed_ms=elapsed_ms)
    if narratives and model_name and model_name != "déterministe":
        _lru_put(_narrate_cache, ckey, out)
    return out


@app.post("/v1/extract-doc", response_model=DocExtractResponse, tags=["Analysis"])
async def extract_doc_endpoint(
    request: DocExtractRequest,
    _auth=Depends(verify_api_key),
):
    """Extrait le texte d'un support d'architecture (.pptx, .pdf, .png, .jpg, .svg, .drawio, .md, .txt) strictement en RAM (R8)."""
    try:
        doc = await asyncio.to_thread(extract_document_from_base64, request.filename, request.content_base64)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return DocExtractResponse(
        filename=doc.filename,
        kind=doc.kind,
        pages_or_slides=doc.pages_or_slides,
        extracted_text=doc.extracted_text,
        truncated=doc.truncated,
        used_vlm=doc.used_vlm,
    )


@app.get("/v1/ontology-graph", tags=["V3"])
async def ontology_graph_endpoint(
    repo: GraphRepo = Depends(get_repo_dep),
    _auth=Depends(verify_api_key),
):
    """Retourne les 123 concepts typés de l'ontologie (6 familles VONA + arêtes SUBCLASS_OF) pour Cytoscape."""
    return build_ontology_graph(repo)


@app.post("/v1/analyze-v3", tags=["V3"])
async def analyze_v3_endpoint(
    request: AnalyzeV3Request,
    repo: GraphRepo = Depends(get_repo_dep),
    llm: LLMClient = Depends(get_llm_dep),
    _auth=Depends(verify_api_key),
):
    """Analyse rapide V3 : exécute le moteur Graph-Driven + renvoie l'artefact graphe VONA et la trace 5 colonnes."""
    base_req = AnalyzeRequest(
        text=request.text,
        options=request.options.model_copy(update={"include_brief": False}),
    )
    ckey = _req_cache_key(base_req, include_brief_flag=False)
    resp = _lru_get(_analyze_cache, ckey)
    if resp is None:
        resp = await analyze_text(base_req, repo, llm_client=llm)
        _lru_put(_analyze_cache, ckey, resp)
    v3 = build_v3_payload(
        user_text=request.text,
        resp=resp,
        repo=repo,
        used_vlm=request.used_vlm,
        attached_filename=request.attached_filename,
    )
    return {"analysis": resp.model_dump(mode="json"), "v3": v3}


@app.post("/v1/refine-v3", tags=["V3"])
async def refine_v3_endpoint(
    request: RefineRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    llm: LLMClient = Depends(get_llm_dep),
    _auth=Depends(verify_api_key),
):
    """Recalcul What-If en direct pour l'UI V3 : renvoie le delta Avant/Après + le nouvel artefact graphe & traitement."""
    res = await refine_analysis_live(
        base_text=request.base_text,
        refinement=request.refinement,
        options=request.options,
        repo=repo,
        llm_client=llm,
        force_recalculate=request.force_recalculate,
        current_fact_sheet=request.current_fact_sheet,
    )
    v3 = None
    if res.get("analysis") is not None:
        updated_req = AnalyzeRequest(
            text=res["updated_text"],
            options=request.options.model_copy(update={"include_brief": False}),
        )
        ckey = _req_cache_key(updated_req, include_brief_flag=False)
        _lru_put(_analyze_cache, ckey, res["analysis"])
        v3 = build_v3_payload(
            user_text=res["updated_text"],
            resp=res["analysis"],
            repo=repo,
        )
    out = RefineResponse(**res).model_dump(mode="json")
    out["v3"] = v3
    return out


@app.post("/v1/refine", response_model=RefineResponse, tags=["Analysis"])
async def refine_endpoint(
    request: RefineRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    llm: LLMClient = Depends(get_llm_dep),
    _auth=Depends(verify_api_key),
):
    """Détecte si un message de suivi modifie l'architecture/les hypothèses et recalcule en direct
    l'analyse complète + le delta + la cartographie."""
    res = await refine_analysis_live(
        base_text=request.base_text,
        refinement=request.refinement,
        options=request.options,
        repo=repo,
        llm_client=llm,
        force_recalculate=request.force_recalculate,
        current_fact_sheet=request.current_fact_sheet,
    )
    if res.get("analysis") is not None:
        updated_req = AnalyzeRequest(
            text=res["updated_text"],
            options=request.options.model_copy(update={"include_brief": False}),
        )
        ckey = _req_cache_key(updated_req, include_brief_flag=False)
        _lru_put(_analyze_cache, ckey, res["analysis"])
    return RefineResponse(**res)


@app.post("/v1/synthesize/stream", tags=["Analysis"])
async def synthesize_stream(
    request: SynthesizeRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    llm: LLMClient = Depends(get_llm_dep),
    _auth=Depends(verify_api_key),
):
    """Streame en SSE une synthèse rédigée façon assistant (ou réponse à une question de suivi), ancrée sur le graphe."""
    fast_req = AnalyzeRequest(
        text=request.text,
        options=request.options.model_copy(update={"include_brief": False}),
    )
    ckey = _req_cache_key(fast_req, include_brief_flag=False)
    base_resp = _lru_get(_analyze_cache, ckey)
    if base_resp is None:
        base_resp = await analyze_text(fast_req, repo, llm_client=None)
        _lru_put(_analyze_cache, ckey, base_resp)

    async def _event_gen():
        t0 = time.perf_counter()
        chunks: list[str] = []
        used_model = "déterministe"
        last_facts: dict = {}
        async for delta, model_name, facts in stream_synthesis_markdown(
            user_text=request.text,
            resp=base_resp,
            llm_client=llm,
            followup_question=request.followup_question,
            history=request.history,
        ):
            chunks.append(delta)
            used_model = model_name
            last_facts = facts
            yield f"data: {json.dumps({'delta': delta, 'model': model_name}, ensure_ascii=False)}\n\n"

        full_raw = "".join(chunks)
        clean_text = verify_prose_grounding(full_raw, last_facts)
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        yield f"data: {json.dumps({'done': True, 'model': used_model, 'clean_text': clean_text, 'elapsed_ms': elapsed_ms}, ensure_ascii=False)}\n\n"

    return StreamingResponse(_event_gen(), media_type="text/event-stream")


@app.post("/v1/diff", response_model=DiffResponse, tags=["Analysis"])
async def diff_architectures(
    request: DiffRequest,
    repo: GraphRepo = Depends(get_repo_dep),
    _auth=Depends(verify_api_key),
):
    """Compare deux architectures (Avant / Après) sans attendre le LLM (~100 ms)."""
    fast_opts = request.options.model_copy(update={"include_brief": False})
    before, after = await asyncio.gather(
        analyze_text(AnalyzeRequest(text=request.text_before, options=fast_opts), repo, llm_client=None),
        analyze_text(AnalyzeRequest(text=request.text_after, options=fast_opts), repo, llm_client=None),
    )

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

    removed_obligations = [map_b[i] for i in removed_ids if map_b[i]["cat"] == "obligation"]
    removed_risks = [map_b[i] for i in removed_ids if map_b[i]["cat"] == "risk"]
    removed_measures = [map_b[i] for i in removed_ids if map_b[i]["cat"] == "measure"]
    removed_sanctions = [map_b[i] for i in removed_ids if map_b[i]["cat"] == "sanction"]

    headline = (
        f"Arbitrage : +{len(added_risks)} / -{len(removed_risks)} risques, "
        f"+{len(added_obligations)} / -{len(removed_obligations)} obligations, "
        f"+{len(added_measures)} / -{len(removed_measures)} mesures "
        f"({len(unchanged_ids)} inchangés)."
    )
    return DiffResponse(
        before_summary=before.executive_summary,
        after_summary=after.executive_summary,
        added_obligations=added_obligations[:20],
        added_risks=added_risks[:20],
        added_measures=added_measures[:20],
        added_sanctions=added_sanctions[:10],
        removed_obligations=removed_obligations[:20],
        removed_risks=removed_risks[:20],
        removed_measures=removed_measures[:20],
        removed_sanctions=removed_sanctions[:10],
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
