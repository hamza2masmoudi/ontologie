"""src/cartographe/retrieve/pipeline.py — Orchestrateur complet du moteur d'analyse (§5)."""

from __future__ import annotations

from cartographe.llm.client import LLMClient
from cartographe.models import AnalyzeRequest, AnalyzeResponse
from cartographe.nlu.anchor import anchor_entities
from cartographe.nlu.situation import extract_situation
from cartographe.repo.base import GraphRepo
from cartographe.retrieve.assemble import assemble_response
from cartographe.retrieve.traverse import traverse_graph


async def analyze_text(
    request: AnalyzeRequest,
    repo: GraphRepo,
    llm_client: LLMClient | None = None,
) -> AnalyzeResponse:
    """Exécute le pipeline complet : situation -> ancrage -> traversée -> score -> assemblage."""
    situation, warnings = await extract_situation(request.text, llm_client=llm_client)
    anchors, coverage = await anchor_entities(request.text, situation, repo, llm_client=llm_client)
    traversal = await traverse_graph(
        text=request.text,
        anchors=anchors,
        situation=situation,
        repo=repo,
        depth=request.options.depth,
        include_unreviewed=request.options.include_unreviewed,
        as_of=request.options.as_of,
    )
    return assemble_response(
        situation=situation,
        anchors=anchors,
        coverage=coverage,
        traversal=traversal,
        warnings=warnings,
        options=request.options,
    )
