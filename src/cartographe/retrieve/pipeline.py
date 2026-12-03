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
from cartographe.reasoning.engine import run_reasoning_engine
from cartographe.reasoning.facts import (
    SystemFactSheet,
    extract_fact_sheet,
    extract_fact_sheet_semantic,
    patch_fact_sheet,
)
from cartographe.repo.base import GraphRepo
from cartographe.retrieve.assemble import _truncate_words, assemble_response
from cartographe.retrieve.traverse import traverse_graph


async def summarize_node_plain_french(
    title: str,
    referentiel: str,
    source_ref: str,
    excerpt: str,
    llm_client: LLMClient | None,
) -> tuple[str, str | None]:
    """Résume en 1 à 2 phrases claires en français naturel ce que demande ou décrit un élément de référentiel."""
    clean_excerpt = re.sub(r"\s+", " ", (excerpt or "").strip())
    fallback = (
        _truncate_words(clean_excerpt, 240)
        if clean_excerpt and "Extrait non affiché" not in clean_excerpt
        else f"Élément « {title} » ({referentiel} {source_ref}). Consultez le texte officiel pour le détail complet."
    )
    if llm_client is None or llm_client.provider in ("none", "off", "disabled", "") or not clean_excerpt:
        return fallback, None

    system_prompt = (
        "Tu es un expert cybersécurité IA et conformité parlant à un décideur francophone. "
        "Réponds UNIQUEMENT en JSON : {\"summary\": \"...\"}.\n"
        "Règles strictes :\n"
        "- Rédige 1 à 2 phrases courtes en français naturel et concret (20 à 42 mots max) expliquant ce que ce point de référentiel exige, couvre ou recommande.\n"
        "- Ne recopie pas de flèches de graphe, ni de métadonnées techniques, ni d'anglais brut.\n"
        "- Aucun avis juridique définitif, n'emploie jamais les mots « 100 % », « certifié », « vérifié » ou « industriel »."
    )
    user_payload = json.dumps(
        {
            "referentiel": referentiel,
            "reference": source_ref,
            "titre": title[:200],
            "extrait_officiel": clean_excerpt[:900],
        },
        ensure_ascii=False,
    )
    out = await llm_client.generate_json(
        system_prompt=system_prompt,
        user_data=user_payload,
        max_tokens=115,
        use_strict_schema=False,
    )
    if isinstance(out, dict) and out.get("summary"):
        raw = str(out["summary"]).strip()
        if len(raw) >= 18 and not _R6_R7_FORBIDDEN_RE.search(raw):
            return _truncate_words(raw, 280), llm_client.resolved_model_name
    return fallback, None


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


async def generate_structured_overview(
    user_text: str,
    resp: AnalyzeResponse,
    llm_client: LLMClient | None,
) -> tuple[dict, str]:
    """Génère une synthèse exécutive ultra-scannable en 3 piliers distincts (Conformité / Risques / Mesures),
    strictement ancrée sur les faits du graphe, avec repli déterministe instantané.
    """
    rr = resp.reasoning_report or {}
    exec_sum = resp.executive_summary or {}
    role = exec_sum.get("role") or "Organisation"
    qual = rr.get("qualification_label") or exec_sum.get("qualification_hint") or "Système IA à qualifier"
    rules = rr.get("applicable_rules") or []
    scenarios = resp.risk_scenarios or []
    actions = rr.get("recommended_actions") or []

    # 1. Socle déterministe propre (0 ms, sources officielles et node_id préservés)
    det_headline = f"{role} — {qual}."
    if rules and scenarios:
        det_headline = f"{role} ({qual}) : {len(rules)} repère(s) conformité et {len(scenarios)} risque(s) cyber prioritaires identifiés."
    elif rules:
        det_headline = f"{role} ({qual}) : {len(rules)} repère(s) réglementaire(s) AI Act identifié(s)."
    elif scenarios:
        det_headline = f"{role} : {len(scenarios)} scénario(s) d'attaque IA × Cyber prioritaire(s) à traiter."

    def _clean_rule_title(t: str) -> str:
        t = re.sub(r"^Art\.\s*[\d()a-zA-Z&,\s]+(?:Annexe\s+[IVX]+)?\s*[—:-]\s*", "", t or "").strip()
        return _truncate_words(t, 95)

    def _clean_sc_title(t: str) -> str:
        t = re.sub(r"^(?:(?:ASI|LLM)\d{2}(?::\d{4})?\s*[—:-]\s*|202[56]\s*[—:-]\s*)", "", t or "").strip()
        return _truncate_words(t, 95)

    det_conf: list[dict] = []
    for r in rules[:3]:
        det_conf.append({
            "point": _clean_rule_title(r.get("title_fr") or r.get("gap_note") or ""),
            "ref": r.get("article_ref") or "AI Act",
            "node_id": r.get("node_id") or "",
            "critical": r.get("severity") == "alerte_critique",
        })

    det_risks: list[dict] = []
    for sc in scenarios[:3]:
        first_sn = (sc.get("source_nodes") or [{}])[0]
        codes = sc.get("framework_codes") or []
        det_risks.append({
            "point": _clean_sc_title(sc.get("title") or ""),
            "ref": codes[0] if codes else (first_sn.get("source_ref") or "Risque IA"),
            "node_id": first_sn.get("id") or "",
            "critical": (sc.get("severity") or "").lower() == "critique",
        })

    det_measures: list[dict] = []
    for a in actions[:3]:
        srcs = a.get("sources_cited") or []
        det_measures.append({
            "point": _truncate_words(a.get("title_fr") or "", 95),
            "owner": a.get("owner") or "Équipe",
            "priority": a.get("priority") or "P1",
            "ref": srcs[0] if srcs else "",
            "node_id": a.get("node_id") or "",
        })

    det_conf_syn = (
        " ; ".join(f"{c['point']} ({c['ref']})" for c in det_conf[:2]) + "."
        if det_conf
        else "Aucune obligation AI Act spécifique détectée sur cette saisie."
    )
    det_risk_syn = (
        " ; ".join(r["point"] for r in det_risks[:2]) + "."
        if det_risks
        else "Question réglementaire pure — décrivez une architecture technique pour évaluer les risques cyber."
    )
    det_meas_syn = (
        " ; ".join(m["point"] for m in det_measures[:2]) + "."
        if det_measures
        else "Consultez les référentiels officiels pour sélectionner les mesures adaptées."
    )

    fallback = {
        "headline": det_headline,
        "conformite_synthese": det_conf_syn,
        "risques_synthese": det_risk_syn,
        "mesures_synthese": det_meas_syn,
        "conformite": det_conf,
        "risques": det_risks,
        "mesures": det_measures,
    }

    if llm_client is None or llm_client.provider in ("none", "off", "disabled", ""):
        return fallback, "déterministe"
    if resp.situation.contexte.get("out_of_scope") or not resp.par_referentiel:
        return fallback, "déterministe"

    # 2. Synthèse MLX dédiée et contextualisée pour le chapeau + chacun des 3 piliers
    # (Conformité / Risques / Mesures), strictement ancrée sur les faits du graphe.
    llm_input = {
        "projet_utilisateur": user_text.strip()[:300],
        "role": role,
        "qualification": qual,
        "faits_conformite": [
            f"{r.get('article_ref', '')} — {r.get('title_fr', '')} : {(r.get('gap_note') or '')[:110]}"
            for r in rules[:3]
        ],
        "faits_risques": [
            f"{sc.get('title', '')} — {(sc.get('step_3_impact') or '')[:100]}"
            for sc in scenarios[:3]
        ],
        "faits_mesures": [
            f"[{a.get('priority', 'P1')} · {a.get('owner', '')}] {a.get('title_fr', '')}"
            for a in actions[:3]
        ],
    }

    system_prompt = (
        "Tu es Cartographe, conseiller senior IA × Cyber parlant à un décideur francophone. "
        "Réponds UNIQUEMENT par un objet JSON avec ces 4 clés exactes :\n"
        "- \"headline\" : 1 phrase directe et personnalisée (14 à 24 mots) résumant le rôle, le statut et l'enjeu majeur du projet décrit.\n"
        "- \"conformite_synthese\" : 1 à 2 phrases courtes en français naturel (22 à 40 mots) expliquant concrètement ce que la réglementation impose à CE projet (s'il n'y a aucun fait conformité, dis-le simplement).\n"
        "- \"risques_synthese\" : 1 à 2 phrases courtes en français concret (22 à 40 mots) expliquant ce qu'un attaquant peut vraiment compromettre sur CE système et quel serait l'impact métier (s'il n'y a aucun fait risque, dis-le simplement).\n"
        "- \"mesures_synthese\" : 1 à 2 phrases courtes orientées action (22 à 40 mots) indiquant par quelles actions concrètes commencer dès cette semaine.\n"
        "Règles strictes :\n"
        "- Ne recopie jamais mot pour mot les titres des faits : synthétise-les en langage clair, fluide et contextualisé au projet.\n"
        "- Formule toujours en exigences ou points de vigilance (« doit vérifier… », « implique de… », « à mettre en place… ») — jamais comme si le projet était déjà conforme.\n"
        "- Zéro franglais, zéro jargon brut, zéro liste à puces, zéro code technique (les badges s'affichent à part).\n"
        "- N'invente AUCUN article, AUCUN risque et AUCUNE mesure absents des faits fournis.\n"
        "- Pas d'avis juridique définitif ni les mots « 100 % », « certifié », « vérifié », « industriel »."
    )

    out = await llm_client.generate_json(
        system_prompt=system_prompt,
        user_data=json.dumps(llm_input, ensure_ascii=False),
        max_tokens=320,
        use_strict_schema=False,
    )
    if not isinstance(out, dict):
        return fallback, "déterministe"

    facts_for_guard = _build_synthesis_facts(user_text, resp)

    def _safe_prose(raw: object, fb: str, max_chars: int = 340, min_words: int = 7) -> str:
        s = str(raw or "").strip()
        s = re.sub(r"^[-•*]\s+", "", s).strip()
        if len(s) < 30 or len(s.split()) < min_words or _R6_R7_FORBIDDEN_RE.search(s):
            return fb
        clean = verify_prose_grounding(s, facts_for_guard)
        return _truncate_words(clean, max_chars) if len(clean) >= 30 else fb

    result = {
        **fallback,
        "headline": _safe_prose(out.get("headline"), det_headline, max_chars=210, min_words=7),
        "conformite_synthese": _safe_prose(out.get("conformite_synthese"), det_conf_syn) if det_conf else det_conf_syn,
        "risques_synthese": _safe_prose(out.get("risques_synthese"), det_risk_syn) if det_risks else det_risk_syn,
        "mesures_synthese": _safe_prose(out.get("mesures_synthese"), det_meas_syn) if det_measures else det_meas_syn,
    }
    return result, llm_client.resolved_model_name


_R6_R7_FORBIDDEN_RE = re.compile(
    r"\b(100\s*%|certifi[ée]s?|vérifi[ée]s?|industriel(?:le)?s?|officiellement\s+conforme|exempt\s+de\s+tout\s+risque\s+juridique|conforme\s+ai\s*act|certification\s+iso\s*27001\s+obligatoire)\b",
    re.I,
)


def _strip_ungrounded_citations_and_r6(text: str, allowed_articles: set[str], allowed_codes: set[str], facts_blob: str) -> str:
    """Filtre dur post-LLM (R1/R4/R6/R7) :
    - Supprime toute citation d'article AI Act (dans OU hors parenthèses) absente des faits du graphe.
    - Supprime tout code ATLAS/OWASP/D3FEND absent des faits.
    - Supprime toute clause ISO payante ou montant d'amende inventé absent des faits.
    - Neutralise tout verdict juridique absolu ou terme interdit R6.
    """
    if not text:
        return text

    # 1. Supprimer les parenthèses contenant des articles ou codes non autorisés
    def _check_paren(m: re.Match) -> str:
        inner = m.group(0)
        for a1, a2 in re.findall(r"(?:Art\.?|Article)\s*(\d+)\s*[-–]\s*(\d+)", inner, re.I):
            if a1 not in allowed_articles or a2 not in allowed_articles:
                return ""
        cited_arts = re.findall(r"(?:Art\.?|Article)\s*(\d+)", inner, re.I)
        if cited_arts and any(a not in allowed_articles for a in cited_arts):
            return ""
        cited_codes = re.findall(r"\b(AML\.[A-Z]+\d+(?:\.\d+)?|LLM\d{2}|ASI\d{2}|D3-[A-Z]+)\b", inner)
        if cited_codes and any(c not in allowed_codes for c in cited_codes):
            return ""
        return inner

    text = re.sub(r"\s*\([^)\n]{2,110}\)", _check_paren, text)

    # 2. Supprimer les codes techniques non autorisés hors parenthèses
    for code in set(re.findall(r"\b(AML\.[A-Z]+\d+(?:\.\d+)?|LLM\d{2}|ASI\d{2}|D3-[A-Z]+)\b", text)):
        if code not in allowed_codes:
            text = text.replace(code, "")

    # 3. Filtrer phrase par phrase les articles hors parenthèses, clauses ISO, amendes inventées et violations R6/R7
    allowed_money = set(re.findall(r"\b\d+(?:[.,]\d+)?\s*(?:M€|millions?\s*d['’]euros?)\b", facts_blob, re.I))
    allowed_iso_clauses = set(re.findall(r"\bclause\s+\d+(?:\.\d+)?\b", facts_blob, re.I))
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    kept: list[str] = []
    for sent in sentences:
        if not sent.strip():
            continue
        # R6 / R7 : écarter toute phrase formulant un verdict juridique absolu ou un terme interdit R6
        if _R6_R7_FORBIDDEN_RE.search(sent):
            continue
        # Articles AI Act en prose libre non présents dans les faits
        free_arts = re.findall(r"\b(?:Art\.?|Article)\s*(\d+)\b", sent, re.I)
        if free_arts and any(a not in allowed_articles for a in free_arts):
            continue
        # Clauses ISO inventées
        iso_clauses = re.findall(r"\bclause\s+\d+(?:\.\d+)?\b", sent, re.I)
        if iso_clauses and any(c.lower() not in {x.lower() for x in allowed_iso_clauses} for c in iso_clauses):
            continue
        # Montants d'amende inventés
        moneys = re.findall(r"\b\d+(?:[.,]\d+)?\s*(?:M€|millions?\s*d['’]euros?)\b", sent, re.I)
        if moneys and any(m.lower() not in {x.lower() for x in allowed_money} for m in moneys):
            continue
        kept.append(sent)

    cleaned = " ".join(kept)
    cleaned = re.sub(r"[ \t]+([.,;:])", r"\1", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned


def _verify_brief_grounding(
    brief: dict[str, str],
    exec_sum: dict,
    grounded_facts: dict,
) -> dict[str, str] | None:
    """Garde-fou anti-hallucination post-LLM (R1/R4/R6/R7) sur le brief exécutif."""
    if not brief:
        return None

    facts_blob = json.dumps(grounded_facts, ensure_ascii=False)
    allowed_articles = set(re.findall(r"(?:Art\.?|Article)\s*(\d+)", facts_blob, re.I))
    allowed_codes = set(
        re.findall(r"\b(AML\.[A-Z]+\d+(?:\.\d+)?|LLM\d{2}|ASI\d{2}|D3-[A-Z]+|[A-Z]{2}-\d+)\b", facts_blob)
    )

    cleaned: dict[str, str] = {}
    for field_name, text in brief.items():
        t = text or ""
        if field_name == "mesures":
            t = re.sub(r"\s*\([^)]*AI[\s-]?Act[^)]*\)", "", t, flags=re.I)
        cleaned[field_name] = _strip_ungrounded_citations_and_r6(t, allowed_articles, allowed_codes, facts_blob)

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
    precomputed_facts: SystemFactSheet | None = None,
) -> AnalyzeResponse:
    """Exécute le pipeline rapide : situation (0 ms) -> ancrage -> traversée -> score -> assemblage -> brief optionnel."""
    # 1. Extraction déterministe instantanée (0 ms) + filet de rattrapage sémantique uniquement si rejet lexical
    situation, warnings = await extract_situation(request.text, llm_client=None)
    if situation.contexte.get("out_of_scope") and llm_client is not None:
        situation, warnings = await extract_situation(request.text, llm_client=llm_client)
    reasoning = None
    if not situation.contexte.get("out_of_scope"):
        facts = precomputed_facts if precomputed_facts is not None else await extract_fact_sheet_semantic(request.text, llm_client=llm_client)
        reasoning = run_reasoning_engine(request.text, facts=facts)
        # Synchroniser rôle, qualification et purger les inconnues déjà résolues (zéro contradiction)
        role_map = {"provider": "Fournisseur", "deployer": "Deployeur", "importer": "Importateur", "distributor": "Distributeur"}
        inconnues = list(situation.inconnues or [])
        if reasoning.fact_sheet.actor_role in role_map:
            situation.contexte["role_detecte"] = role_map[reasoning.fact_sheet.actor_role]
            inconnues = [x for x in inconnues if x != "role_acteur"]
        if reasoning.fact_sheet.annex_iii_domain != "none" or reasoning.fact_sheet.org_type != "unknown" or reasoning.fact_sheet.components:
            inconnues = [x for x in inconnues if x != "secteur_finalite"]
        if reasoning.fact_sheet.jurisdiction != "unknown":
            inconnues = [x for x in inconnues if x != "juridiction"]
        if reasoning.fact_sheet.query_intent in ("regulatory_lookup", "defend_against_ai_attack", "shadow_ai_governance"):
            inconnues = []
        situation = situation.model_copy(update={"inconnues": inconnues})
        situation.contexte["qualification_hint"] = reasoning.qualification_code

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
        reasoning=reasoning,
    )
    resp = assemble_response(
        situation=situation,
        anchors=anchors,
        coverage=coverage,
        traversal=traversal,
        warnings=warnings,
        options=request.options,
        reasoning=reasoning,
    )
    if request.options.include_brief and llm_client is not None:
        brief = await generate_brief_for_response(request.text, resp, llm_client)
        if brief:
            resp.executive_summary["llm_brief"] = brief
            resp.executive_summary["llm_used"] = True
            resp.executive_summary["llm_model"] = llm_client.resolved_model_name
    return resp


def _build_synthesis_facts(user_text: str, resp: AnalyzeResponse) -> dict:
    """Assemble un dossier factuel strictement ancré sur le raisonnement prouvé + le graphe officiel."""
    exec_sum = resp.executive_summary or {}
    rr = resp.reasoning_report or {}

    applicable = [
        f"{r['article_ref']} — {r['title_fr']} (motif : {r['condition_matched']} ; statut : {r['compliance_status']} ; écart : {r['gap_note']})"
        for r in (rr.get("applicable_rules") or [])
    ]
    threats = [
        f"{t['title_fr']} [{t['severity']}] ({', '.join(t.get('framework_codes') or [])}) — {t['trigger_logic']}"
        + (f" | ANGLE MORT : {t['blind_spot_note']}" if t.get("blind_spot_note") else "")
        for t in (rr.get("proven_threats") or [])
    ]
    actions = [
        f"Action {a['code']} [{a['priority']} · {a['owner']} · {a['status']}] : {a['title_fr']} — {a['rationale_fr']} (selon {', '.join(a.get('sources_cited') or [])})"
        for a in (rr.get("recommended_actions") or [])
    ]

    return {
        "demande_utilisateur": user_text.strip()[:500],
        "role_detecte": exec_sum.get("role") or "Non précisé",
        "qualification_indicative": rr.get("qualification_label") or exec_sum.get("qualification_hint") or "À préciser",
        "posture_conformite": rr.get("compliance_posture") or "",
        "obligations_applicables_prouvees": applicable,
        "articles_volontairement_ecartes": (rr.get("excluded_reasons") or [])[:4],
        "menaces_prouvees": threats,
        "angles_morts_controles_existants": rr.get("blind_spots") or [],
        "actions_a_b_c_d": actions,
    }


def verify_prose_grounding(prose: str, facts: dict) -> str:
    """Vérificateur anti-hallucination post-génération (R1/R4/R6/R7) sur la synthèse Markdown :
    filtre les articles hors parenthèses, codes techniques, clauses ISO, montants inventés et violations R6/R7.
    """
    if not prose:
        return prose
    facts_blob = json.dumps(facts, ensure_ascii=False)
    allowed_articles = set(re.findall(r"(?:Art\.?|Article)\s*(\d+)", facts_blob, re.I))
    allowed_codes = set(
        re.findall(r"\b(AML\.[A-Z]+\d+(?:\.\d+)?|LLM\d{2}|ASI\d{2}|D3-[A-Z]+|[A-Z]{2}-\d+)\b", facts_blob)
    )
    out_lines: list[str] = []
    for line in prose.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            out_lines.append(line)
            continue
        cleaned_line = _strip_ungrounded_citations_and_r6(line, allowed_articles, allowed_codes, facts_blob)
        if cleaned_line:
            out_lines.append(cleaned_line)
    return "\n".join(out_lines).strip()


def render_deterministic_synthesis(resp: AnalyzeResponse) -> str:
    """Synthèse rédigée proprement en français à partir du moteur de raisonnement (si aucun LLM local actif)."""
    if resp.situation.contexte.get("out_of_scope") or not resp.par_referentiel:
        return resp.summary
    rr = resp.reasoning_report or {}
    exec_sum = resp.executive_summary or {}
    role = exec_sum.get("role") or "Non précisé"
    qual = rr.get("qualification_label") or exec_sum.get("qualification_hint") or "À préciser"
    posture = rr.get("compliance_posture") or ""
    lines = [
        f"Pour ce système (**rôle : {role}**), le repère réglementaire indicatif est : **{qual}** (*aide à l'analyse, pas un avis juridique*). {posture}",
        "",
    ]
    if rr.get("blind_spots"):
        lines.append("### Angles morts sur vos contrôles actuels")
        for bs in rr["blind_spots"]:
            lines.append(f"- {bs}")
        lines.append("")
    if rr.get("proven_threats"):
        lines.append("### Ce qui vous expose concrètement")
        for t in rr["proven_threats"][:4]:
            codes = ", ".join(t.get("framework_codes") or [])
            lines.append(f"- **{t['title_fr']}** ({codes}) — {t['trigger_logic']}")
        lines.append("")
    if rr.get("applicable_rules"):
        lines.append("### Obligations applicables à votre cas")
        for r in rr["applicable_rules"][:4]:
            lines.append(f"- **{r['title_fr']}** — {r['gap_note']}")
        lines.append("")
    if rr.get("recommended_actions"):
        lines.append("### Ce qu'il faut faire en priorité (A, B, C, D)")
        for a in rr["recommended_actions"]:
            srcs = ", ".join(a.get("sources_cited") or [])
            lines.append(f"- **{a['code']}. [{a['priority']}] {a['title_fr']}** (*{a['owner']}* — selon {srcs}) : {a['rationale_fr']}")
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


async def generate_referentiel_summaries(
    user_text: str,
    resp: AnalyzeResponse,
    llm_client: LLMClient | None,
) -> tuple[dict[str, str], str]:
    """Génère en 1 appel groupé un résumé court (1-2 phrases en français naturel non juridique)
    pour CHACUN des référentiels mobilisés, strictement ancré sur les éléments retenus du graphe.
    """
    if resp.situation.contexte.get("out_of_scope") or not resp.par_referentiel:
        return {}, "déterministe"

    rr = resp.reasoning_report or {}
    buckets = (
        "obligations_exigences", "risques_techniques_attaque", "vulnerabilites",
        "dommages", "mesures", "objectifs_controle", "recommandations_methodes", "sanctions_echeances",
    )

    def _strip_codes(s: str) -> str:
        s = re.sub(r"^(?:ASI|LLM)\d{2}(?::\d{4})?\s*(?:Mesure\s*\d+\s*:\s*|[—:-]\s*)", "", s, flags=re.I)
        s = re.sub(r"^(?:AML\.[A-Z]+\d+(?:\.\d+)?|D3-[A-Z]+|[A-Z]{2}-\d+)\s*[—:-]\s*", "", s)
        s = re.sub(r"\((?:AML\.[A-Z0-9.]+|ASI\d+|LLM\d+|D3-[A-Z]+)\)", "", s)
        return re.sub(r"\s{2,}", " ", s).strip()

    # 1. Repli déterministe propre par référentiel (toujours disponible en 0 ms)
    fallback: dict[str, str] = {}
    facts_by_ref: dict[str, list[str]] = {}
    for pr in resp.par_referentiel:
        rid = pr.referentiel
        top_items: list[str] = []
        for bn in buckets:
            for it in getattr(pr, bn, [])[:2]:
                clean_lbl = _strip_codes(it.title)
                if clean_lbl and clean_lbl not in top_items:
                    top_items.append(clean_lbl[:95])
                if len(top_items) >= 4:
                    break
            if len(top_items) >= 4:
                break

        if rid == "ai-act" and rr.get("applicable_rules"):
            rule_bits = [f"{r['title_fr']} — {r['gap_note'][:85]}" for r in rr["applicable_rules"][:3]]
            facts_by_ref[rid] = rule_bits
            fallback[rid] = " ; ".join(r["title_fr"] for r in rr["applicable_rules"][:3]) + "."
        else:
            facts_by_ref[rid] = top_items[:4]
            fallback[rid] = ("À retenir : " + " · ".join(top_items[:2]) + ".") if top_items else "Bonnes pratiques de sécurisation IA mobilisées."

    if llm_client is None or llm_client.provider in ("none", "off", "disabled", ""):
        return fallback, "déterministe"

    lines_for_llm = [
        f"Projet : {user_text.strip()[:220]}",
        f"Rôle : {(resp.executive_summary or {}).get('role') or 'Non précisé'}",
        "Référentiels à résumer (1 phrase simple en français courant par clé) :",
    ]
    for rid, items in facts_by_ref.items():
        lines_for_llm.append(f"- {rid}: {' ; '.join(items[:3])}")

    system_prompt = (
        "Tu es un conseiller cybersécurité qui explique en langage simple et non juridique ce que chaque référentiel demande pour ce projet.\n"
        "Réponds UNIQUEMENT par un objet JSON PLAT où chaque clé est un identifiant de la liste (ex: \"ai-act\", \"mitre-atlas\") "
        "et chaque valeur est UNE seule phrase claire en français naturel (14 à 24 mots, jamais un tableau ni une recopie de la liste).\n"
        "Règles : traduis l'anglais en français naturel, n'écris pas de codes techniques secs, n'invente rien, pas d'avis juridique définitif."
    )
    out = await llm_client.generate_json(
        system_prompt=system_prompt,
        user_data="\n".join(lines_for_llm),
        max_tokens=760,
        use_strict_schema=False,
    )
    if not isinstance(out, dict):
        return fallback, "déterministe"
    if isinstance(out.get("referentiels"), dict):
        out = out["referentiels"]

    merged: dict[str, str] = {}
    for rid, fb in fallback.items():
        val = out.get(rid)
        if isinstance(val, list):
            val = "; ".join(str(x).strip() for x in val if str(x).strip())
        clean = _truncate_words(str(val or "").strip(), 240)
        merged[rid] = clean if len(clean) >= 18 else fb

    return merged, llm_client.resolved_model_name


async def generate_risk_scenario_narratives(
    user_text: str,
    resp: AnalyzeResponse,
    llm_client: LLMClient | None,
) -> tuple[dict[str, dict[str, str]], str]:
    """Reformule en 1 appel groupé chaque scénario de risque / chemin d'attaque en français
    immédiatement compréhensible (RSSI, DSI, consultant, ingénieur), strictement ancré sur les nœuds du graphe.
    """
    scenarios = resp.risk_scenarios or []
    if resp.situation.contexte.get("out_of_scope") or not scenarios:
        return {}, "déterministe"

    # Repli déterministe propre toujours disponible en 0 ms
    fallback: dict[str, dict[str, str]] = {}
    for sc in scenarios:
        first_mit = (sc.get("direct_mitigations") or [{}])[0]
        fallback[sc["id"]] = {
            "plain_title": sc["title"],
            "step_1_entry": sc.get("step_1_entry") or "",
            "step_2_exploit": sc.get("step_2_exploit") or "",
            "step_3_impact": sc.get("step_3_impact") or "",
            "direct_fix": first_mit.get("title") or "",
        }

    if llm_client is None or llm_client.provider in ("none", "off", "disabled", ""):
        return fallback, "déterministe"

    payload_lines = [
        f"Architecture décrite : {user_text.strip()[:550]}",
        "Scénarios de risque issus du graphe officiel à reformuler en français clair et concret :",
    ]
    for sc in scenarios[:5]:
        codes = ", ".join((sc.get("framework_codes") or [])[:3])
        mits = " ; ".join(m.get("title", "")[:75] for m in (sc.get("direct_mitigations") or [])[:2])
        payload_lines.append(
            f"- {sc['id']} | Titre: {sc['title']} | Codes: {codes} | "
            f"Entrée: {sc.get('step_1_entry', '')[:110]} | Impact: {sc.get('step_3_impact', '')[:110]} | "
            f"Barrières: {mits}"
        )

    system_prompt = (
        "Tu es un expert en analyse de risque IA × Cyber (EBIOS RM / MITRE ATLAS) qui explique des chemins d'attaque "
        "à un RSSI, un DSI ou un ingénieur qui n'a pas le temps de lire de longs textes.\n"
        "Réponds UNIQUEMENT en JSON : un objet où chaque clé est un identifiant de scénario (ex: \"SC-01\", \"SC-02\") "
        "et chaque valeur est un objet JSON avec ces 5 clés exactement :\n"
        "- \"plain_title\" : titre concret et percutant adapté à l'architecture décrite (8 à 14 mots)\n"
        "- \"step_1_entry\" : comment l'attaquant entre concrètement (12 à 22 mots)\n"
        "- \"step_2_exploit\" : comment il exploite la faille étape par étape en français clair, sans jargon anglais brut (12 à 24 mots)\n"
        "- \"step_3_impact\" : conséquence métier concrète si rien n'est fait (10 à 20 mots)\n"
        "- \"direct_fix\" : l'action de sécurisation directe la plus efficace à poser immédiatement (10 à 20 mots)\n"
        "Règles strictes : adapte le vocabulaire aux vrais composants décrits par l'utilisateur, n'invente aucun code ou composant absent, "
        "n'emploie jamais les mots « 100 % », « certifié », « vérifié » ou « industriel »."
    )
    out = await llm_client.generate_json(
        system_prompt=system_prompt,
        user_data="\n".join(payload_lines),
        max_tokens=820,
        use_strict_schema=False,
    )
    if not isinstance(out, dict):
        return fallback, "déterministe"
    if isinstance(out.get("scenarios"), dict):
        out = out["scenarios"]

    merged: dict[str, dict[str, str]] = {}
    for sid, fb in fallback.items():
        val = out.get(sid)
        if not isinstance(val, dict):
            merged[sid] = fb
            continue
        item: dict[str, str] = {}
        for k in ("plain_title", "step_1_entry", "step_2_exploit", "step_3_impact", "direct_fix"):
            raw_v = str(val.get(k) or "").strip()
            clean_v = _truncate_words(raw_v, 220)
            item[k] = clean_v if len(clean_v) >= 14 else fb[k]
        merged[sid] = item

    return merged, llm_client.resolved_model_name


_QUESTION_ONLY_RE = re.compile(
    r"^\s*(?:explique|résume|resume|synthétise|synthetise|pourquoi|comment\s+(?:mettre|implémenter|configurer|détecter|corriger|répondre)|quelles?\s+(?:règles?|preuves?|clauses?|mesures?|étapes?)|détaille|detaille|donne-?moi|peux-?tu|que\s+signifie|c['’]est\s+quoi)\b",
    re.I,
)
_ARCH_MOD_RE = re.compile(
    r"\b(en\s+fait|finalement|désormais|plutôt|plutot|et\s+si|passe\w*\s+en|passons\s+en|ajoute\w*|ajoutons|retire\w*|supprime\w*|remplace\w*|change\w*|on\s+est|nous\s+sommes|on\s+a\s+déjà|nous\s+avons\s+déjà|sans\s+(?:écriture|ecriture|mcp|rag|validation|cloisonnement|acl|outil)|en\s+lecture\s+seule|read-?only|marque\s+blanche|auto-?hébergé|open-?weights|fine-?tun\w*|fournisseur|déployeur|importateur|distributeur|sso|waf|dlp|siem|edr|mcp|rag|multi-?agent|edge\s*ai|mlops)\b",
    re.I,
)


def is_refinement_architecture_update(refinement: str, force: bool = False) -> bool:
    """Détermine si un message de suivi modifie l'architecture/le contexte (recalcul live)
    ou pose simplement une question d'explication."""
    if force:
        return True
    txt = (refinement or "").strip()
    if not txt:
        return False
    has_mod = bool(_ARCH_MOD_RE.search(txt))
    is_pure_q = bool(_QUESTION_ONLY_RE.search(txt))
    if has_mod and not is_pure_q:
        return True
    # Même avec une forme interrogative ("Et si on passe en lecture seule ?"), déclencher le recalcul
    if re.search(r"\b(et\s+si|what\s+if|si\s+on\s+(?:passe|ajoute|retire|supprime|remplace|utilise|déploie|fine-?tune))\b", txt, re.I):
        return True
    return False


def _deterministic_merge_refinement(base_text: str, refinement: str) -> str:
    """Fusion déterministe rapide (< 1 ms) et fiable des modifications d'architecture,
    neutralisant explicitement toutes les anciennes clauses contredites."""
    updated = base_text.strip()
    low_ref = refinement.lower()

    # 1. Passage en lecture seule / suppression MCP / suppression écritures financières
    if re.search(r"\b(lecture\s+seule|read-?only|sans\s+(?:écriture|ecriture|serveur\s+mcp|mcp|erp|remboursement|virement|agent))\b", low_ref):
        # Retirer toute phrase/proposition portant l'agent autonome, MCP ou l'écriture ERP/CRM
        sentences = re.split(r"(?<=[.!?])\s+", updated)
        kept_sents = []
        for s in sentences:
            if re.search(r"\b(serveur\s+mcp|via\s+mcp|en\s+écritur\w*|en\s+ecritur\w*|remboursements?|virements?|paiements?|met\w*\s+à\s+jour\s+le\s+crm|agent\s+autonome)\b", s, re.I):
                # Ne supprimer que si la phrase concerne l'agent/MCP (garder la phrase RAG/assistant si distincte)
                if not re.search(r"\b(rag|pgvector|base\s+vectorielle|assistant\s+interne)\b", s, re.I):
                    continue
                s = re.sub(r"[^.,;]*\b(serveur\s+mcp|via\s+mcp|en\s+écritur\w*|remboursements?|virements?|paiements?|met\w*\s+à\s+jour\s+le\s+crm|agent\s+autonome)\b[^.,;]*", "", s, flags=re.I)
            kept_sents.append(s)
        updated = " ".join(kept_sents)
        updated = re.sub(r"[^.,;]*\b(?:validation\s+humaine\s+)?uniquement\s+au-?delà\s+de[^.,;]*", "", updated, flags=re.I)

    # 2. Ajout d'un cloisonnement ACL dans le RAG -> retirer les anciennes négations "pas de cloisonnement"
    if re.search(r"\b(cloisonnement\s+(?:acl|rbac|strict|par\s+utilisateur|par\s+habilitation)|acl\s+strict)\b", low_ref):
        updated = re.sub(r",?\s*(?:mais\s+)?(?:pas\s+de|sans|aucun\w*)\s+cloisonnement[^.,;]*", "", updated, flags=re.I)
        updated = re.sub(r",?\s*(?:mais\s+)?(?:pas\s+d['’]|sans)\s*acl[^.,;]*", "", updated, flags=re.I)

    # 3. Ajout d'une validation humaine systématique -> retirer le seuil partiel ou l'absence de contrôle humain
    if re.search(r"\b(validation\s+humaine\s+systématique|humain\s+valide\s+(?:chaque|systématiquement)|human\s+approv\w*\s+(?:every|all))\b", low_ref):
        updated = re.sub(r"[^.,;]*\b(?:double\s+)?validation\s+humaine\s+uniquement\s+au-?delà[^.,;]*", "", updated, flags=re.I)
        updated = re.sub(r"\b(sans\s+(?:validation|contrôle|controle|supervision)\s+humain\w*|without\s+human\s+approval)\b", "", updated, flags=re.I)

    # 4. Changement de rôle acteur ou d'hébergement modèle
    if re.search(r"\b(fournisseur|éditeur|provider)\b", low_ref) and re.search(r"\b(pas\s+déployeur|en\s+fait|finalement|nous\s+sommes)\b", low_ref):
        updated = re.sub(r"\b(déployeur|deployeur|déployons|déploie)\b", "", updated, flags=re.I)
    if re.search(r"\b(déployeur|deployeur)\b", low_ref) and re.search(r"\b(pas\s+fournisseur|en\s+fait|finalement|nous\s+sommes)\b", low_ref):
        updated = re.sub(r"\b(fournisseur|développons|éditeur)\b", "", updated, flags=re.I)
    if re.search(r"\b(open-?weights|auto-?hébergé|on-?premise|llama|qwen|mistral)\b", low_ref):
        updated = re.sub(r"\b(gpt-?4\w*|openai|azure\s+openai|api\s+llm|chatgpt)\b", "", updated, flags=re.I)

    updated = re.sub(r"\s{2,}", " ", updated).strip(" ,;.")
    if len(updated) < 12:
        # Ne jamais effacer totalement le contexte d'origine si la phrase unique mêlait RAG/LLM et MCP
        fallback_base = re.sub(
            r"\b(?:et\s+un\s+agent\s+(?:autonome\s+)?(?:relié\s+)?(?:via\s+)?(?:serveur\s+)?mcp[^.,;]*|qui\s+effectue\s+des\s+remboursements?[^.,;]*)\b",
            "",
            base_text.strip(),
            flags=re.I,
        )
        updated = re.sub(r"\s{2,}", " ", fallback_base).strip(" ,;.")
    return (f"{updated}. {refinement.strip()}" if updated else refinement.strip())[:7900]


async def merge_architecture_refinement(
    base_text: str,
    refinement: str,
    llm_client: LLMClient | None = None,
) -> str:
    """Fusionne instantanément (< 1 ms) et de façon fiable la modification d'architecture."""
    return _deterministic_merge_refinement(base_text, refinement)


async def refine_analysis_live(
    base_text: str,
    refinement: str,
    options,
    repo: GraphRepo,
    llm_client: LLMClient | None = None,
    force_recalculate: bool = False,
    current_fact_sheet: dict | None = None,
) -> dict:
    """Recalcule en direct (< 150 ms) l'analyse complète et le delta Avant/Après par mutation structurée
    de `SystemFactSheet` lorsque le message de suivi modifie l'architecture ou les hypothèses."""
    if not is_refinement_architecture_update(refinement, force=force_recalculate):
        return {"is_architecture_update": False, "updated_text": base_text, "delta_headline": "", "changes": {}, "analysis": None}

    fast_opts = options.model_copy(update={"include_brief": False})
    if current_fact_sheet:
        try:
            base_facts = SystemFactSheet.model_validate(current_fact_sheet)
        except Exception:
            base_facts = extract_fact_sheet(base_text)
    else:
        base_facts = extract_fact_sheet(base_text)

    patched_facts = patch_fact_sheet(base_facts, refinement)
    before_resp = await analyze_text(
        AnalyzeRequest(text=base_text, options=fast_opts),
        repo,
        llm_client=None,
        precomputed_facts=base_facts,
    )
    updated_text = await merge_architecture_refinement(base_text, refinement, llm_client=None)
    after_resp = await analyze_text(
        AnalyzeRequest(text=updated_text, options=fast_opts),
        repo,
        llm_client=None,
        precomputed_facts=patched_facts,
    )

    sc_b = {s["title"] for s in (before_resp.risk_scenarios or [])}
    sc_a = {s["title"] for s in (after_resp.risk_scenarios or [])}
    added_sc = sorted(sc_a - sc_b)
    removed_sc = sorted(sc_b - sc_a)

    rr_b = before_resp.reasoning_report or {}
    rr_a = after_resp.reasoning_report or {}
    rules_b = {r["article_ref"] for r in (rr_b.get("applicable_rules") or [])}
    rules_a = {r["article_ref"] for r in (rr_a.get("applicable_rules") or [])}
    added_rules = sorted(rules_a - rules_b)
    removed_rules = sorted(rules_b - rules_a)

    bs_b = set(rr_b.get("blind_spots") or [])
    bs_a = set(rr_a.get("blind_spots") or [])
    removed_bs = sorted(bs_b - bs_a)
    added_bs = sorted(bs_a - bs_b)

    p0_b = sum(1 for a in (rr_b.get("recommended_actions") or []) if a.get("priority") == "P0")
    p0_a = sum(1 for a in (rr_a.get("recommended_actions") or []) if a.get("priority") == "P0")
    role_b = (before_resp.executive_summary or {}).get("role")
    role_a = (after_resp.executive_summary or {}).get("role")

    bits: list[str] = []
    if len(after_resp.risk_scenarios) != len(before_resp.risk_scenarios):
        diff_sc = len(after_resp.risk_scenarios) - len(before_resp.risk_scenarios)
        bits.append(f"{'+' if diff_sc > 0 else ''}{diff_sc} scénario(s)")
    if p0_a != p0_b:
        diff_p0 = p0_a - p0_b
        bits.append(f"{'+' if diff_p0 > 0 else ''}{diff_p0} priorité(s) P0")
    if removed_bs:
        bits.append(f"-{len(removed_bs)} angle(s) mort(s) levé(s)")
    if added_bs:
        bits.append(f"+{len(added_bs)} angle(s) mort(s)")
    if added_rules or removed_rules:
        bits.append(f"+{len(added_rules)} / -{len(removed_rules)} obligation(s) AI Act")
    if role_a != role_b:
        bits.append(f"rôle : {role_b} → {role_a}")

    headline = (
        "Cartographie et analyse mises à jour : " + " · ".join(bits) + "."
        if bits
        else "Cartographie et analyse recalculées avec votre précision."
    )
    return {
        "is_architecture_update": True,
        "updated_text": updated_text,
        "delta_headline": headline,
        "changes": {
            "added_scenarios": added_sc[:4],
            "removed_scenarios": (removed_sc + [f"Angle mort levé : {b[:75]}…" for b in removed_bs])[:5],
            "added_rules": added_rules[:6],
            "removed_rules": removed_rules[:6],
            "blind_spots_removed": len(removed_bs),
            "p0_before": p0_b,
            "p0_after": p0_a,
            "role_before": role_b,
            "role_after": role_a,
        },
        "analysis": after_resp,
    }


async def simulate_fact_sheet_overrides(
    base_text: str,
    current_fact_sheet: dict,
    overrides: dict,
    options,
    repo: GraphRepo,
) -> dict:
    """Simulation What-if 100 % déterministe (< 100 ms) à partir de bascules structurées sur SystemFactSheet."""
    fast_opts = options.model_copy(update={"include_brief": False})
    try:
        base_facts = SystemFactSheet.model_validate(current_fact_sheet)
    except Exception:
        base_facts = extract_fact_sheet(base_text)

    patched = base_facts.model_copy(deep=True)
    comps = list(patched.components)
    actions = list(patched.action_capabilities)
    existing = list(patched.existing_controls)
    missing = list(patched.missing_controls)

    def _toggle_list(lst: list[str], item: str, on: bool) -> list[str]:
        if on and item not in lst:
            lst.append(item)
        elif not on and item in lst:
            lst = [x for x in lst if x != item]
        return lst

    if "actor_role" in overrides and overrides["actor_role"] in ("deployer", "provider"):
        patched.actor_role = overrides["actor_role"]
    if "model_origin" in overrides and overrides["model_origin"] in (
        "third_party_api", "open_weights_self_hosted", "fine_tuned", "trained_from_scratch", "unknown"
    ):
        patched.model_origin = overrides["model_origin"]
    if "public_facing" in overrides and overrides["public_facing"] in ("internal_only", "customer_facing", "public_publication"):
        patched.public_facing = overrides["public_facing"]

    if "rag" in overrides:
        comps = _toggle_list(comps, "rag_vector_db", bool(overrides["rag"]))
    if "agent_mcp" in overrides:
        on = bool(overrides["agent_mcp"])
        comps = _toggle_list(comps, "agent_autonomous", on)
        comps = _toggle_list(comps, "mcp_server", on)
        if not on:
            actions = [a for a in actions if a not in ("write_erp_api", "financial_transactions", "code_execution")]
    if "edge_iot" in overrides:
        comps = _toggle_list(comps, "edge_iot_sensors", bool(overrides["edge_iot"]))
    if "read_only" in overrides:
        ro = bool(overrides["read_only"])
        existing = _toggle_list(existing, "read_only_access", ro)
        if ro:
            actions = [a for a in actions if a not in ("write_erp_api", "financial_transactions", "code_execution")]
            actions = _toggle_list(actions, "read_only", True)
            patched.negations = _toggle_list(list(patched.negations), "no_write_actions", True)
        else:
            actions = _toggle_list(actions, "read_only", False)
            actions = _toggle_list(actions, "write_erp_api", True)
            patched.negations = _toggle_list(list(patched.negations), "no_write_actions", False)
    if "acl_rag" in overrides:
        on = bool(overrides["acl_rag"])
        existing = _toggle_list(existing, "rag_acl", on)
        missing = _toggle_list(missing, "no_rag_acl", not on)
    if "human_oversight" in overrides:
        on = bool(overrides["human_oversight"])
        patched.human_oversight = "full_before_action" if on else "none"
        existing = _toggle_list(existing, "human_validation_full", on)
        if on:
            existing = _toggle_list(existing, "human_validation_threshold", False)

    patched.components = comps
    patched.action_capabilities = actions
    patched.existing_controls = existing
    patched.missing_controls = missing

    before_resp = await analyze_text(
        AnalyzeRequest(text=base_text, options=fast_opts),
        repo,
        llm_client=None,
        precomputed_facts=base_facts,
    )
    after_resp = await analyze_text(
        AnalyzeRequest(text=base_text, options=fast_opts),
        repo,
        llm_client=None,
        precomputed_facts=patched,
    )

    sc_b = {s["title"] for s in (before_resp.risk_scenarios or [])}
    sc_a = {s["title"] for s in (after_resp.risk_scenarios or [])}
    added_sc = sorted(sc_a - sc_b)
    removed_sc = sorted(sc_b - sc_a)

    rr_b = before_resp.reasoning_report or {}
    rr_a = after_resp.reasoning_report or {}
    rules_b = {r["article_ref"] for r in (rr_b.get("applicable_rules") or [])}
    rules_a = {r["article_ref"] for r in (rr_a.get("applicable_rules") or [])}
    added_rules = sorted(rules_a - rules_b)
    removed_rules = sorted(rules_b - rules_a)

    bs_b = set(rr_b.get("blind_spots") or [])
    bs_a = set(rr_a.get("blind_spots") or [])
    removed_bs = sorted(bs_b - bs_a)
    added_bs = sorted(bs_a - bs_b)

    p0_b = sum(1 for a in (rr_b.get("recommended_actions") or []) if a.get("priority") == "P0")
    p0_a = sum(1 for a in (rr_a.get("recommended_actions") or []) if a.get("priority") == "P0")
    role_b = (before_resp.executive_summary or {}).get("role")
    role_a = (after_resp.executive_summary or {}).get("role")

    bits: list[str] = []
    if len(after_resp.risk_scenarios) != len(before_resp.risk_scenarios):
        diff_sc = len(after_resp.risk_scenarios) - len(before_resp.risk_scenarios)
        bits.append(f"{'+' if diff_sc > 0 else ''}{diff_sc} scénario(s)")
    if p0_a != p0_b:
        diff_p0 = p0_a - p0_b
        bits.append(f"{'+' if diff_p0 > 0 else ''}{diff_p0} priorité(s) P0")
    if removed_bs:
        bits.append(f"-{len(removed_bs)} angle(s) mort(s) levé(s)")
    if added_bs:
        bits.append(f"+{len(added_bs)} angle(s) mort(s)")
    if added_rules or removed_rules:
        diff_r = len(rules_a) - len(rules_b)
        bits.append(f"{'+' if diff_r > 0 else ''}{diff_r} obligation(s) AI Act")
    if role_a != role_b:
        bits.append(f"rôle : {role_b} → {role_a}")

    has_changes = bool(bits or added_sc or removed_sc or added_rules or removed_rules)
    headline = (
        " · ".join(bits)
        if bits
        else ("Simulation appliquée : ajustement interne des scénarios." if has_changes else "Aucun impact sur les risques ou obligations détectés.")
    )
    return {
        "has_changes": has_changes,
        "delta_headline": headline,
        "changes": {
            "added_scenarios": added_sc[:4],
            "removed_scenarios": removed_sc[:4],
            "added_rules": added_rules[:6],
            "removed_rules": removed_rules[:6],
            "blind_spots_removed": len(removed_bs),
        },
        "analysis": after_resp,
    }
