"""src/cartographe/retrieve/pipeline.py — Orchestrateur rapide du moteur d'analyse (§5).

Optimisations latence :
- Extraction de situation déterministe en 0 ms (repli LLM uniquement si 0 ancrage et rôle inconnu).
- Brief exécutif LLM compact (`format: "json"`, keep_alive=30m, num_predict=260) découplable via
  `options.include_brief=False` + endpoint asynchrone `POST /v1/brief`.
- Garde-fou anti-hallucination post-LLM (`_verify_brief_grounding`).
"""

from __future__ import annotations

import json
import re
from collections.abc import AsyncIterator

from cartographe.llm.client import LLMClient
from cartographe.models import AnalyzeRequest, AnalyzeResponse
from cartographe.nlu.anchor import anchor_entities
from cartographe.nlu.situation import extract_situation
from cartographe.repo.base import GraphRepo
from cartographe.retrieve.assemble import _truncate_words, assemble_response
from cartographe.retrieve.traverse import traverse_graph


async def generate_brief_for_response(
    user_text: str,
    resp: AnalyzeResponse,
    llm_client: LLMClient | None,
) -> dict[str, str] | None:
    """Génère une synthèse exécutive concise en français naturel, sans jargon brut, ancrée sur le graphe."""
    if llm_client is None or llm_client.provider in ("none", "off", "disabled", ""):
        return None
    if resp.situation.contexte.get("out_of_scope") or not resp.par_referentiel:
        return None

    exec_sum = resp.executive_summary or {}

    def _fmt_fact(item: dict) -> str:
        title = (item.get("title") or "").strip()
        # Nettoyer le préfixe code brut en début de titre pour éviter que le 3B le recopie tel quel
        title_clean = re.sub(r"^(?:ASI|LLM)\d{2}\s*[—:-]\s*", "", title).strip()
        ref = item.get("referentiel", "")
        sref = item.get("source_ref", "")
        if ref == "ai-act" and sref:
            return f"{title_clean} (AI Act, {sref})"
        return title_clean or title

    playbook_hints: list[str] = []
    for layer in (resp.technical_playbook or [])[:3]:
        acts = [a.get("title", "")[:55] for a in layer.get("actions", [])[:2]]
        if acts:
            playbook_hints.append(f"{layer['layer']}: {', '.join(acts)}")

    grounded_facts = {
        "situation": user_text.strip()[:260],
        "role": exec_sum.get("role"),
        "qualification": exec_sum.get("qualification_hint"),
        "obligations": [_fmt_fact(x) for x in exec_sum.get("top_obligations", [])[:3]],
        "risques": [_fmt_fact(x) for x in exec_sum.get("top_risks", [])[:3]],
        "mesures": [_fmt_fact(x) for x in exec_sum.get("top_measures", [])[:3]],
        "playbook": playbook_hints,
    }

    system_prompt = (
        "Tu es un RSSI / architecte IA parlant à un DSI. Réponds UNIQUEMENT en JSON avec 4 chaînes de texte simples (jamais de tableau/liste) : "
        "\"en_bref\", \"gouvernance\", \"risques\", \"mesures\".\n"
        "Règles strictes :\n"
        "- Chaque valeur est UNE vraie phrase complète en français naturel et clair (15 à 28 mots, jamais de style télégraphique ni de crochets).\n"
        "- Traduis tout en langage concret pour un décideur ; cite les articles AI Act uniquement dans \"gouvernance\" entre parenthèses.\n"
        "- Aucun avis juridique définitif, n'invente aucune référence absente des faits."
    )
    out = await llm_client.generate_json(
        system_prompt=system_prompt,
        user_data=json.dumps(grounded_facts, ensure_ascii=False),
        max_tokens=260,
        use_strict_schema=False,
    )
    if not isinstance(out, dict):
        return None

    def _to_prose(val: object) -> str:
        if isinstance(val, list):
            parts = [str(x).strip().rstrip(".") for x in val if str(x).strip()]
            return ("; ".join(parts) + ".") if parts else ""
        return str(val or "").strip()

    brief = {
        k: _truncate_words(_to_prose(out.get(k)), 340)
        for k in ("en_bref", "gouvernance", "risques", "mesures")
        if out.get(k)
    }
    return _verify_brief_grounding(brief, exec_sum, grounded_facts)


# Alias conservé pour compatibilité interne
_generate_concise_brief = generate_brief_for_response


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
        if field_name == "mesures":
            text = re.sub(r"\s*\([^)]*AI[\s-]?Act[^)]*\)", "", text, flags=re.I)

        def _check_paren(m: re.Match) -> str:
            inner = m.group(0)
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
        for code in set(re.findall(r"\b(AML\.[A-Z]+\d+(?:\.\d+)?|LLM\d{2}|ASI\d{2}|D3-[A-Z]+)\b", text)):
            if code not in allowed_codes:
                text = text.replace(code, "").replace("  ", " ")
        text = re.sub(r"\s+([.,;:])", r"\1", text)
        text = re.sub(r"\s{2,}", " ", text).strip()
        return text

    cleaned = {k: _clean_field(k, v) for k, v in brief.items()}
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
    """Exécute le pipeline rapide : situation (0 ms) -> ancrage -> traversée -> score -> assemblage -> brief optionnel."""
    # 1. Extraction déterministe instantanée (0 ms) ; évite ~4,7 s d'appel LLM redondant
    situation, warnings = await extract_situation(request.text, llm_client=None)
    anchors, coverage = await anchor_entities(request.text, situation, repo, llm_client=None)

    # Repli LLM d'extraction uniquement si la saisie est dans le périmètre mais sans aucun ancrage exact
    if (
        llm_client is not None
        and not situation.contexte.get("out_of_scope")
        and coverage.exact == 0
        and not situation.contexte.get("role_detecte")
    ):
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
    if request.options.include_brief and llm_client is not None:
        brief = await generate_brief_for_response(request.text, resp, llm_client)
        if brief:
            resp.executive_summary["llm_brief"] = brief
            resp.executive_summary["llm_used"] = True
            resp.executive_summary["llm_model"] = llm_client.resolved_model_name
    return resp


def _build_synthesis_facts(user_text: str, resp: AnalyzeResponse) -> dict:
    """Assemble un dossier factuel compact et strictement ancré sur le graphe pour la synthèse conversationnelle."""
    exec_sum = resp.executive_summary or {}

    def _clean_ref_item(it: dict) -> str:
        title = (it.get("title") or "").strip()
        sref = (it.get("source_ref") or "").strip()
        ref = (it.get("referentiel") or "").strip()
        summ = (it.get("short_summary") or "").strip()
        extra = f" — {summ[:120]}" if summ and summ != title else ""
        return f"{title} ({ref}, {sref}){extra}".strip()

    chains_summary = []
    for c in (resp.attack_chains or [])[:4]:
        th = c.get("threat") or {}
        bars = [f"{b.get('title')} [{b.get('priority')}, {b.get('owner')}]" for b in (c.get("barriers") or [])[:2]]
        chains_summary.append({
            "surface": c.get("surface"),
            "menace": f"{th.get('title', '')} ({th.get('referentiel', '')} {th.get('source_ref', '')})",
            "barrieres": bars,
        })

    actions_summary = []
    for layer in (resp.technical_playbook or [])[:5]:
        for act in (layer.get("actions") or [])[:2]:
            actions_summary.append(
                f"[{act.get('priority', 'P1')}] {act.get('title')} — Équipe : {act.get('owner', '')} "
                f"({act.get('referentiel', '')} {act.get('source_ref', '')}) · Critère : {act.get('acceptance_criterion', '')}"
            )

    return {
        "demande_utilisateur": user_text.strip()[:500],
        "role_detecte": exec_sum.get("role") or "Non précisé",
        "qualification_indicative": exec_sum.get("qualification_hint") or "À préciser",
        "referentiels_mobilises": [p.referentiel for p in resp.par_referentiel],
        "obligations_cles": [_clean_ref_item(x) for x in (exec_sum.get("top_obligations") or [])[:4]],
        "sanctions_jalons": [_clean_ref_item(x) for x in (exec_sum.get("top_sanctions") or [])[:2]],
        "chaines_attaque": chains_summary,
        "actions_prioritaires": actions_summary[:7],
    }


def verify_prose_grounding(prose: str, facts: dict) -> str:
    """Vérificateur anti-hallucination post-génération sur la synthèse Markdown :
    retire les numéros d'articles ou codes techniques inventés absents des faits du graphe.
    """
    if not prose:
        return prose
    facts_blob = json.dumps(facts, ensure_ascii=False)
    allowed_articles = set(re.findall(r"Art\.\s*(\d+)", facts_blob))
    allowed_codes = set(
        re.findall(r"\b(AML\.[A-Z]+\d+(?:\.\d+)?|LLM\d{2}|ASI\d{2}|D3-[A-Z]+|[A-Z]{2}-\d+)\b", facts_blob)
    )

    def _check_paren(m: re.Match) -> str:
        inner = m.group(0)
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

    cleaned = re.sub(r"\s*\([^)\n]{2,90}\)", _check_paren, prose)
    for code in set(re.findall(r"\b(AML\.[A-Z]+\d+(?:\.\d+)?|LLM\d{2}|ASI\d{2}|D3-[A-Z]+)\b", cleaned)):
        if code not in allowed_codes:
            cleaned = cleaned.replace(code, "")
    cleaned = re.sub(r"[ \t]+([.,;:])", r"\1", cleaned)
    return cleaned.strip()


def render_deterministic_synthesis(resp: AnalyzeResponse) -> str:
    """Synthèse rédigée proprement en français si aucun LLM local n'est actif."""
    if resp.situation.contexte.get("out_of_scope") or not resp.par_referentiel:
        return resp.summary
    exec_sum = resp.executive_summary or {}
    role = exec_sum.get("role") or "Non précisé"
    qual = exec_sum.get("qualification_hint") or "À préciser"
    lines = [
        "### En résumé",
        f"Pour ce cas d'usage (**rôle : {role}**), le repère réglementaire indicatif est : **{qual}** (*aide à l'analyse, pas un avis juridique*). "
        f"L'analyse croise **{len(resp.par_referentiel)} référentiels officiels** afin d'isoler vos principaux points d'exposition et actions prioritaires.",
        "",
    ]
    if resp.attack_chains:
        lines.append("### Principaux risques identifiés")
        for c in resp.attack_chains[:3]:
            th = c.get("threat") or {}
            lines.append(f"- **{c.get('surface')}** — {th.get('title', '')} (*{th.get('source_ref', '')}*)")
        lines.append("")
    if exec_sum.get("top_obligations"):
        lines.append("### Cadre réglementaire à anticiper")
        for o in exec_sum["top_obligations"][:3]:
            lines.append(f"- **{o.get('source_ref', '')}** — {o.get('title', '')}")
        lines.append("")
    all_acts = [a for l in (resp.technical_playbook or []) for a in (l.get("actions") or [])]
    if all_acts:
        lines.append("### Actions prioritaires")
        for a in all_acts[:4]:
            lines.append(f"- **[{a.get('priority', 'P1')}]** {a.get('title', '')} — *{a.get('owner', '')}*")
    return "\n".join(lines)


async def stream_synthesis_markdown(
    user_text: str,
    resp: AnalyzeResponse,
    llm_client: LLMClient | None,
    followup_question: str | None = None,
    history: list[dict[str, str]] | None = None,
) -> AsyncIterator[tuple[str, str, dict]]:
    """Streame une synthèse rédigée façon assistant expert (Claude-like), ancrée sur les faits du graphe.
    Yield (delta_text, model_name, facts_dict).
    """
    facts = _build_synthesis_facts(user_text, resp)

    if resp.situation.contexte.get("out_of_scope") or not resp.par_referentiel:
        yield resp.summary, "déterministe", facts
        return

    if llm_client is None or llm_client.provider in ("none", "off", "disabled", ""):
        yield render_deterministic_synthesis(resp), "déterministe", facts
        return

    if followup_question:
        system_prompt = (
            "Tu es Cartographe, un conseiller senior en cybersécurité IA et gouvernance s'adressant à un RSSI ou un DSI.\n"
            "Réponds en français naturel, clair, structuré et directement utile à la question de suivi de l'utilisateur, "
            "en t'appuyant UNIQUEMENT sur les faits issus du graphe fournis dans le contexte.\n"
            "Règles impératives :\n"
            "- Style fluide, humain et concis (120 à 220 mots), avec des puces courtes si utile.\n"
            "- Traduis toujours le jargon technique en impact métier concret ; ne récite jamais de listes brutes de codes.\n"
            "- Ne cite QUE les articles et références présents dans les faits fournis ; n'invente rien.\n"
            "- Ne rends jamais d'avis juridique définitif (rappelle qu'il s'agit d'une aide à l'analyse si pertinent).\n"
            "- Si la question sort des faits présents, dis-le honnêtement en une phrase."
        )
        user_payload = json.dumps(
            {"question_de_suivi": followup_question.strip(), "faits_du_graphe": facts},
            ensure_ascii=False,
        )
    else:
        system_prompt = (
            "Tu es Cartographe, un conseiller senior en cybersécurité IA et gouvernance qui présente une analyse à un manager / DSI / RSSI.\n"
            "Rédige en français impeccable une synthèse claire, structurée en Markdown (200 à 300 mots maximum), "
            "strictement ancrée sur les faits du graphe fournis.\n\n"
            "STRUCTURE EXACTE À SUIVRE :\n"
            "1. Un court paragraphe d'ouverture (2-3 phrases fluides) qui répond directement à la situation décrite, précise le rôle et l'enjeu principal.\n"
            "2. **### Ce qui vous expose concrètement** : 2 à 3 puces expliquant en langage courant les menaces réelles (jamais de liste sèche de codes).\n"
            "3. **### Repères réglementaires** : 2 à 3 puces claires alignées sur le rôle détecté, avec les articles exacts entre parenthèses uniquement s'ils figurent dans les faits.\n"
            "4. **### Par où commencer cette semaine** : 3 à 4 actions prioritaires concrètes en précisant qui agit (Tech / RSSI / DPO).\n\n"
            "RÈGLES STRICTES :\n"
            "- Français éditorial naturel et fluide (zéro style télégraphique, zéro liste brute de slugs de référentiels, zéro emoji).\n"
            "- N'invente AUCUN article, AUCUN code et AUCUN risque absent des faits fournis.\n"
            "- Pas de verdict juridique définitif (formulation prudente : « à qualifier », « repère indicatif »).\n"
            "- N'emploie jamais les mots « 100 % », « certifié », « vérifié » ou « industriel »."
        )
        user_payload = json.dumps(facts, ensure_ascii=False)

    emitted = False
    async for delta, model_name in llm_client.stream_markdown(
        system_prompt=system_prompt,
        user_data=user_payload,
        history=(history or [])[-2:] if followup_question else None,
        max_tokens=340 if followup_question else 520,
    ):
        emitted = True
        yield delta, model_name, facts

    if not emitted:
        yield render_deterministic_synthesis(resp), "déterministe", facts
