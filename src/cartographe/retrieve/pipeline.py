"""src/cartographe/retrieve/pipeline.py — Orchestrateur complet du moteur d'analyse (§5)."""

from __future__ import annotations

import json
import re

from cartographe.llm.client import LLMClient
from cartographe.models import AnalyzeRequest, AnalyzeResponse
from cartographe.nlu.anchor import anchor_entities
from cartographe.nlu.situation import extract_situation
from cartographe.repo.base import GraphRepo
from cartographe.retrieve.assemble import _truncate_words, assemble_response
from cartographe.retrieve.traverse import traverse_graph


async def _generate_concise_brief(
    user_text: str,
    resp: AnalyzeResponse,
    llm_client: LLMClient | None,
) -> dict[str, str] | None:
    """Génère une synthèse exécutive en français naturel, sans jargon brut, ancrée sur les résultats du graphe."""
    if llm_client is None or llm_client.provider in ("none", "off", "disabled", ""):
        return None
    if resp.situation.contexte.get("out_of_scope") or not resp.par_referentiel:
        return None

    exec_sum = resp.executive_summary or {}

    def _fmt_fact(item: dict) -> str:
        title = (item.get("title") or "").strip()
        summary = (item.get("short_summary") or "").strip()
        ref = item.get("referentiel", "")
        sref = item.get("source_ref", "")
        body = summary if (summary and summary != title) else title
        return f"[{ref} {sref}] {title} — {body[:160]}".strip()

    # Préférer les couches concrètes du playbook technique pour des mesures parlantes
    playbook_hints: list[str] = []
    for layer in (resp.technical_playbook or [])[:4]:
        acts = [a.get("title", "")[:60] for a in layer.get("actions", [])[:2]]
        if acts:
            playbook_hints.append(f"{layer['layer']}: {', '.join(acts)}")

    grounded_facts = {
        "situation_utilisateur": user_text.strip()[:350],
        "role_detecte": exec_sum.get("role"),
        "qualification_indicative": exec_sum.get("qualification_hint"),
        "obligations_cles": [_fmt_fact(x) for x in exec_sum.get("top_obligations", [])[:3]],
        "risques_cles": [_fmt_fact(x) for x in exec_sum.get("top_risks", [])[:3]],
        "mesures_cles": [_fmt_fact(x) for x in exec_sum.get("top_measures", [])[:3]],
        "couches_techniques": playbook_hints,
        "sanctions_cles": [_fmt_fact(x) for x in exec_sum.get("top_sanctions", [])[:2]],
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
    system_prompt = (
        "Tu es un RSSI et architecte IA senior qui briefe un DSI en langage clair et naturel.\n"
        "Ta mission : traduire les résultats bruts du graphe en une synthèse exécutive en français fluide, "
        "concrète et immédiatement compréhensible par un décideur qui ne connaît pas les codes des référentiels.\n\n"
        "RÈGLES STRICTES :\n"
        "1. LANGAGE NATUREL D'ABORD : explique concrètement ce que cela implique pour le système décrit par l'utilisateur. "
        "NE JAMAIS lister des codes secs sans les traduire en français courant (ex: INTERDIT d'écrire « Techniques AML.T0002.002, AML.T0006 » ou « Conformité à ai-act Art. 10(3), 13(2) »).\n"
        "2. ZÉRO LISTE DE SLUGS : n'énumère JAMAIS les noms techniques des référentiels (interdit : « mitre-atlas, nist-800-53-r5, owasp-llm-2025 »).\n"
        "3. RÉFÉRENCES DISCRÈTES : si tu cites un article ou une norme, mets-la brièvement entre parenthèses à la fin d'une explication claire (ex: « … (AI Act, Art. 13-14) »).\n"
        "4. ANCRAGE STRICT & R7 : appuie-toi UNIQUEMENT sur les faits fournis, n'invente rien et ne rends aucun avis juridique définitif.\n"
        "5. FORMAT DES 4 CHAMPS (JSON strict) :\n"
        "   - en_bref : 1 à 2 phrases fluides résumant l'enjeu principal pour CE projet précis.\n"
        "   - gouvernance : 1 phrase expliquant concrètement ce qu'il faut documenter, encadrer ou superviser.\n"
        "   - risques : 1 phrase expliquant en clair les menaces ou vulnérabilités concrètes à craindre.\n"
        "   - mesures : 1 phrase donnant les 2 à 3 actions prioritaires à mettre en place.\n\n"
        "EXEMPLE DE STYLE ATTENDU (format uniquement, ne copie pas son contenu) :\n"
        "{\"en_bref\": \"Votre assistant connecté aux données internes présente surtout un risque de détournement d'actions et de fuite de données, avec des exigences de transparence et de supervision humaine à cadrer.\", "
        "\"gouvernance\": \"Il faut documenter la qualité des données, fournir une notice claire aux utilisateurs et formaliser la validation humaine sur les actions sensibles (AI Act, Art. 10, 13, 14).\", "
        "\"risques\": \"Les principales menaces concernent la manipulation de la configuration de l'agent et la découverte de vos services IA exposés par un attaquant.\", "
        "\"mesures\": \"En priorité, restreignez strictement les droits des outils appelés par l'agent, contrôlez les accès aux données et sensibilisez les utilisateurs aux manipulations de prompts.\"}"
    )
    out = await llm_client.generate_json(
        system_prompt=system_prompt,
        user_data=json.dumps(grounded_facts, ensure_ascii=False),
        json_schema=schema,
    )
    if not isinstance(out, dict):
        return None
    brief = {
        k: _truncate_words(str(out.get(k, "")).strip(), 360)
        for k in ("en_bref", "gouvernance", "risques", "mesures")
        if out.get(k)
    }
    return _verify_brief_grounding(brief, exec_sum, grounded_facts)


def _verify_brief_grounding(
    brief: dict[str, str],
    exec_sum: dict,
    grounded_facts: dict,
) -> dict[str, str] | None:
    """Garde-fou anti-hallucination post-LLM (R1/R4) :
    - Supprime toute référence (Art. X-Y, AML.T..., LLMxx, ASIxx) absente des faits du graphe.
    - Interdit d'inventer des risques quand `top_risks` est vide.
    - Nettoie les citations AI Act glissées par erreur dans la rubrique `mesures`.
    """
    if not brief:
        return None

    facts_blob = json.dumps(grounded_facts, ensure_ascii=False)
    allowed_articles = set(re.findall(r"Art\.\s*(\d+)", facts_blob))
    allowed_codes = set(
        re.findall(r"\b(AML\.[A-Z]+\d+(?:\.\d+)?|LLM\d{2}|ASI\d{2}|D3-[A-Z]+|[A-Z]{2}-\d+)\b", facts_blob)
    )

    def _clean_field(field_name: str, text: str) -> str:
        if not text:
            return text
        # 1. Retirer toute parenthèse citant AI Act dans `mesures` (hors rubrique)
        if field_name == "mesures":
            text = re.sub(r"\s*\([^)]*AI[\s-]?Act[^)]*\)", "", text, flags=re.I)

        # 2. Vérifier les citations d'articles entre parenthèses (ex: "(AI Act, Art. 13-20)")
        def _check_paren(m: re.Match) -> str:
            inner = m.group(0)
            # Plage inventée (ex: Art. 13-20) -> vérifier que les deux bornes existent dans allowed_articles
            for a1, a2 in re.findall(r"Art\.\s*(\d+)\s*[-–]\s*(\d+)", inner):
                if a1 not in allowed_articles or a2 not in allowed_articles:
                    return ""
            cited_arts = re.findall(r"Art\.\s*(\d+)", inner)
            if cited_arts and any(a not in allowed_articles for a in cited_arts):
                return ""
            cited_codes = re.findall(r"\b(AML\.[A-Z]+\d+(?:\.\d+)?|LLM\d{2}|ASI\d{2}|D3-[A-Z]+)\b", inner)
            if cited_codes and any(c not in allowed_codes for c in cited_codes):
                return ""
            return inner

        text = re.sub(r"\s*\([^)]*\)", _check_paren, text)
        # 3. Retirer aussi toute citation hors parenthèse d'un code inventé
        for code in set(re.findall(r"\b(AML\.[A-Z]+\d+(?:\.\d+)?|LLM\d{2}|ASI\d{2}|D3-[A-Z]+)\b", text)):
            if code not in allowed_codes:
                text = text.replace(code, "").replace("  ", " ")
        # Nettoyage ponctuation résiduelle
        text = re.sub(r"\s+([.,;:])", r"\1", text)
        text = re.sub(r"\s{2,}", " ", text).strip()
        return text

    cleaned = {k: _clean_field(k, v) for k, v in brief.items()}

    # 4. Si le graphe n'a retourné aucun risque concret, interdire au LLM d'en inventer
    if not exec_sum.get("top_risks"):
        cleaned["risques"] = (
            "Aucun scénario d'attaque technique spécifique n'a été remonté pour cette saisie ; "
            "précisez les composants techniques (modèle, données, API ou agent) pour affiner la surface de risque."
        )
    return cleaned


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
    brief = await _generate_concise_brief(request.text, resp, llm_client)
    if brief:
        resp.executive_summary["llm_brief"] = brief
        resp.executive_summary["llm_used"] = True
    return resp
