"""src/cartographe/retrieve/pipeline.py — Orchestrateur complet du moteur d'analyse (§5)."""

from __future__ import annotations

import json

from cartographe.llm.client import LLMClient
from cartographe.models import AnalyzeRequest, AnalyzeResponse
from cartographe.nlu.anchor import anchor_entities
from cartographe.nlu.situation import extract_situation
from cartographe.repo.base import GraphRepo
from cartographe.retrieve.assemble import _truncate_words, assemble_response
from cartographe.retrieve.traverse import traverse_graph


async def _generate_concise_brief(
    resp: AnalyzeResponse,
    llm_client: LLMClient | None,
) -> dict[str, str] | None:
    """Génère une synthèse ultra-courte (4 phrases max, ≤ 22 mots chacune) strictement ancrée sur les résultats du graphe."""
    if llm_client is None or llm_client.provider in ("none", "off", "disabled", ""):
        return None
    if resp.situation.contexte.get("out_of_scope") or not resp.par_referentiel:
        return None

    exec_sum = resp.executive_summary or {}
    grounded_facts = {
        "role": exec_sum.get("role"),
        "qualification": exec_sum.get("qualification_hint"),
        "directions": exec_sum.get("directions", []),
        "referentiels": [p.referentiel for p in resp.par_referentiel],
        "obligations": [f"{x['referentiel']} {x.get('source_ref', '')}: {x['title'][:70]}" for x in exec_sum.get("top_obligations", [])],
        "risques": [f"{x['referentiel']} {x.get('source_ref', '')}: {x['title'][:70]}" for x in exec_sum.get("top_risks", [])],
        "mesures": [f"{x['referentiel']} {x.get('source_ref', '')}: {x['title'][:70]}" for x in exec_sum.get("top_measures", [])],
        "sanctions": [f"{x['referentiel']} {x.get('source_ref', '')}: {x['title'][:70]}" for x in exec_sum.get("top_sanctions", [])],
    }

    schema = {
        "type": "object",
        "properties": {
            "en_bref": {"type": "string"},
            "gouvernance": {"type": "string"},
            "risques": {"type": "string"},
            "mesures": {"type": "string"},
        },
        "required": ["en_bref", "gouvernance", "risques", "mesures"],
    }
    out = await llm_client.generate_json(
        system_prompt=(
            "Tu es un RSSI / architecte IA senior parlant à un DSI. Rédige en français une synthèse exécutive ULTRA-COURTE en JSON "
            "à partir UNIQUEMENT des données du graphe fournies. "
            "Règles strictes : 1 vraie phrase complète et claire par champ (12 à 22 mots, jamais de style télégraphique), "
            "cite les références exactes présentes dans les données, n'invente RIEN, ne rends aucun avis juridique."
        ),
        user_data=json.dumps(grounded_facts, ensure_ascii=False),
        json_schema=schema,
    )
    if not isinstance(out, dict):
        return None
    brief = {
        k: _truncate_words(str(out.get(k, "")).strip(), 260)
        for k in ("en_bref", "gouvernance", "risques", "mesures")
        if out.get(k)
    }
    return brief if brief else None


async def analyze_text(
    request: AnalyzeRequest,
    repo: GraphRepo,
    llm_client: LLMClient | None = None,
) -> AnalyzeResponse:
    """Exécute le pipeline complet : situation -> ancrage -> traversée -> score -> assemblage -> brief court LLM."""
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
    resp = assemble_response(
        situation=situation,
        anchors=anchors,
        coverage=coverage,
        traversal=traversal,
        warnings=warnings,
        options=request.options,
    )
    brief = await _generate_concise_brief(resp, llm_client)
    if brief:
        resp.executive_summary["llm_brief"] = brief
        resp.executive_summary["llm_used"] = True
    return resp
