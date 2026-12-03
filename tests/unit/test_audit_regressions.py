"""Tests de non-régression issus de l'audit complet (P0/P1/P2) :
- Alignement AI Act + Omnibus (UE) 2026/1744 (dates, NCII/CSAM Art. 5(1)(ba)/(bb))
- Nuances juridiques (Art. 5(1)(f) médical/retail, biométrie 1:1, Annexe I MDR, Art. 27 banque hors crédit)
- Négations, corrections, périmètre out_of_scope, franglais, GPAI, cas hybrides
- Suivi conversationnel /v1/refine sur 5 étapes contradictoires
- Garde-fous anti-hallucination R1/R4/R6/R7 hors parenthèses
"""

from __future__ import annotations

import pytest

from cartographe.ingest.loader import load_into_repo
from cartographe.models import AnalyzeOptions, AnalyzeRequest
from cartographe.nlu.situation import is_in_domain_scope
from cartographe.reasoning.engine import run_reasoning_engine
from cartographe.reasoning.facts import extract_fact_sheet, patch_fact_sheet
from cartographe.repo.memory_repo import MemoryRepo
from cartographe.retrieve.pipeline import (
    _verify_brief_grounding,
    analyze_text,
    refine_analysis_live,
    verify_prose_grounding,
)


def test_out_of_scope_noise_and_implicit_in_scope():
    assert is_in_domain_scope("Mon chat s'appelle IA, est-ce risqué de le laisser sortir la nuit ?") is False
    assert is_in_domain_scope("Quelle est la meilleure assurance auto pour un jeune conducteur côté sécurité ?") is False
    assert is_in_domain_scope("Notre outil rédige automatiquement les réponses aux réclamations clients.") is True
    assert is_in_domain_scope("Dans nos magasins, des caméras détectent les émotions des clients.") is True
    assert is_in_domain_scope("Notre application mobile permet de générer des images dénudées réalistes à partir de photos.") is True


def test_ai_act_legal_nuances_and_omnibus_dates():
    # 1. Art. 5(1)(f) : médical exclu d'Art. 5
    r_med = run_reasoning_engine("Application médicale de détection d'émotions pour accompagner des patients autistes, prescrite par un médecin.")
    assert r_med.qualification_code != "prohibited"

    # 2. Art. 5(1)(f) vs Art. 50(3) : retail non interdit, soumis à transparence Art. 50(3)
    r_ret = run_reasoning_engine("Dans nos magasins, des caméras détectent les émotions des clients pour adapter la musique d'ambiance.")
    assert r_ret.qualification_code != "prohibited"
    assert any(r.article_ref == "Art. 50(3)" for r in r_ret.applicable_rules)

    # 3. Omnibus 2026/1744 : Art. 5(1)(ba)/(bb) NCII/CSAM
    r_ncii = run_reasoning_engine("Notre application mobile permet de générer des images dénudées réalistes à partir de photos de personnes réelles.")
    assert r_ncii.qualification_code == "prohibited"
    assert any("2 déc. 2026" in (r.effective_date or "") for r in r_ncii.applicable_rules)

    # 4. Vérification biométrique 1:1 exclue d'Annexe III
    r_bio = run_reasoning_engine("Reconnaissance faciale 1:1 pour déverrouiller l'accès des salariés au bâtiment, à la place du badge.")
    assert r_bio.qualification_code != "high_risk_annex_iii"

    # 5. Dispositif médical marqué CE -> Annexe I (2 août 2028 Omnibus), pas Annexe III
    r_mdr = run_reasoning_engine("Nous développons un logiciel d'IA d'aide au diagnostic médical sur imagerie, marqué CE comme dispositif médical.")
    assert r_mdr.qualification_code == "high_risk_annex_i"
    assert any("2 août 2028" in (r.effective_date or "") for r in r_mdr.applicable_rules)

    # 6. Faux positifs Annexe I (machine virtuelle, robot aspirateur)
    r_fp1 = run_reasoning_engine("Nous avons une caméra dans la salle de réunion, un robot aspirateur et un chatbot pour réserver les salles.")
    r_fp2 = run_reasoning_engine("Notre LLM tourne sur des machines virtuelles et reçoit des données de capteurs de température.")
    assert r_fp1.qualification_code != "high_risk_annex_i"
    assert r_fp2.qualification_code != "high_risk_annex_i"

    # 7. Banque sur outil RH -> pas de FRIA Art. 27 (réservée crédit / assurance vie-santé pour banques)
    r_bhr = run_reasoning_engine("Notre banque déploie un outil IA de tri de CV pour ses recrutements.")
    assert r_bhr.qualification_code == "high_risk_annex_iii"
    assert not any(r.article_ref == "Art. 27" for r in r_bhr.applicable_rules)
    assert any("2 déc. 2027" in (r.effective_date or "") for r in r_bhr.applicable_rules)

    # 8. GPAI 70B from scratch ("modèle de langage")
    r_gpai = run_reasoning_engine("Nous entraînons from scratch un modèle de langage de 70 milliards de paramètres que nous publions en open source.")
    assert r_gpai.qualification_code == "gpai"
    assert any(r.article_ref == "Art. 53" for r in r_gpai.applicable_rules)

    # 9. EN resume screening -> Annexe III RH
    r_en = run_reasoning_engine("We are a US company deploying a resume screening AI for our EU subsidiaries, with no human review.")
    assert r_en.qualification_code == "high_risk_annex_iii"

    # 10. "Je crée un agent qui génère des images : quelles règles de transparence..." -> Fournisseur + Art. 50(2), jamais regulatory_lookup
    r_img = run_reasoning_engine("Je crée un agent qui génère des images : quelles règles de transparence faut-il respecter en terme de conformite?")
    assert r_img.fact_sheet.query_intent == "build_or_deploy_ai"
    assert r_img.fact_sheet.actor_role == "provider"
    assert r_img.fact_sheet.generates_synthetic_media is True
    assert any(r.article_ref == "Art. 50(2)" for r in r_img.applicable_rules)
    assert not any(r.article_ref == "Art. 99(3)" for r in r_img.applicable_rules)


def test_negations_corrections_and_hybrid_cases():
    r_neg = run_reasoning_engine("Ce n'est pas un outil de recrutement : l'IA sert uniquement à planifier les congés des salariés.")
    assert r_neg.fact_sheet.annex_iii_domain == "none"

    f_corr = extract_fact_sheet("Nous avons un agent autonome. Correction : il n'y a finalement aucun agent, juste un formulaire web avec un LLM qui résume.")
    assert "agent_autonomous" not in f_corr.components
    assert "llm" in f_corr.components

    f_soc = extract_fact_sheet("Notre SOC utilise un LLM local pour trier les alertes SIEM et peut isoler automatiquement des postes via l'EDR.")
    assert "edr_containment" in f_soc.action_capabilities

    f_fr = extract_fact_sheet("On build un copilot interne sur Azure OpenAI with RAG on Confluence, no ACL, et l'agent peut push des tickets dans Jira.")
    assert "agent_autonomous" in f_fr.components
    assert "write_erp_api" in f_fr.action_capabilities

    r_hyb = run_reasoning_engine("On subit des attaques de phishing générées par IA, comment nous défendre ? On veut aussi déployer un chatbot interne LLM pour aider les employés à signaler les mails suspects.")
    assert r_hyb.fact_sheet.query_intent == "build_or_deploy_ai"
    assert "external_ai_attack_defense" in r_hyb.fact_sheet.secondary_signals
    assert any(t.threat_id == "T-09B" for t in r_hyb.proven_threats)


def test_grounding_guardrails_block_ungrounded_free_prose_and_r6_r7():
    facts = {"obligations": ["Art. 4 — Maîtrise de l'IA"], "risques": ["LLM01 — Injection de prompt"]}
    prose = (
        "Votre système est officiellement conforme et exempt de tout risque juridique. "
        "L'article 99 impose une amende de 500 millions d'euros dès janvier 2024. "
        "Selon la norme ISO 42001 clause 8.4, vous devez chiffrer. "
        "L'Art. 4 impose de former vos équipes."
    )
    cleaned = verify_prose_grounding(prose, facts)
    assert "officiellement conforme" not in cleaned
    assert "article 99" not in cleaned.lower()
    assert "500 millions" not in cleaned
    assert "clause 8.4" not in cleaned
    assert "Art. 4" in cleaned

    brief = _verify_brief_grounding(
        {
            "en_bref": "Votre outil est 100 % conforme et certifié AI Act.",
            "gouvernance": "L'article 27 impose une amende de 50 M€.",
            "risques": "Injection de prompt sur les entrées utilisateur.",
            "mesures": "Mettre en place des garde-fous et une certification ISO 27001 obligatoire.",
        },
        {"top_risks": [{"title": "LLM01"}]},
        facts,
    )
    assert brief is not None
    assert "100 %" not in brief["en_bref"]
    assert "article 27" not in brief["gouvernance"].lower()
    assert "ISO 27001 obligatoire" not in brief["mesures"]
    assert "Injection de prompt" in brief["risques"]


@pytest.mark.asyncio
async def test_refine_contradictory_sequence_no_state_drift():
    repo = MemoryRepo()
    await load_into_repo(repo, validate=False)
    opts = AnalyzeOptions(depth=2, include_unreviewed=True, include_brief=False, language="fr")

    base = "Nous sommes déployeur d'un assistant interne LLM avec RAG sur SharePoint sans cloisonnement ACL et un agent MCP qui effectue des remboursements ERP."
    r0 = await analyze_text(AnalyzeRequest(text=base, options=opts), repo, llm_client=None)
    fs = r0.reasoning_report["fact_sheet"]
    txt = base

    # 1. Lecture seule sans MCP -> conserve le contexte SharePoint/LLM dans updated_text
    res1 = await refine_analysis_live(txt, "Finalement on passe en lecture seule sans serveur MCP ni remboursement.", opts, repo, current_fact_sheet=fs)
    fs1 = res1["analysis"].reasoning_report["fact_sheet"]
    assert "mcp_tools" not in fs1["components"]
    assert "SharePoint" in res1["updated_text"] or "RAG" in res1["updated_text"]

    # 2. Réactivation MCP -> purge no_mcp_tools et no_write_actions
    res2 = await refine_analysis_live(res1["updated_text"], "En fait non, on remet l'agent autonome et le serveur MCP en écriture sur l'ERP !", opts, repo, current_fact_sheet=fs1)
    fs2 = res2["analysis"].reasoning_report["fact_sheet"]
    assert "mcp_tools" in fs2["components"]
    assert "no_mcp_tools" not in fs2["negations"]
    assert "no_write_actions" not in fs2["negations"]

    # 3. Bascule complète vers défense externe phishing
    res3 = await refine_analysis_live(res2["updated_text"], "Finalement ce n'est plus du tout un projet interne, on subit du phishing IA externe.", opts, repo, current_fact_sheet=fs2)
    fs3 = res3["analysis"].reasoning_report["fact_sheet"]
    assert fs3["query_intent"] == "defend_against_ai_attack"
    assert fs3["components"] == []

    # 4. Remise à zéro sur un simple chatbot FAQ
    fs4 = patch_fact_sheet(extract_fact_sheet("Fournisseur en marque blanche sur du scoring de crédit avec MCP."), "Pas de scoring de crédit ni de marque blanche, juste un chatbot FAQ public.")
    assert fs4.components == ["chatbot"]
    assert fs4.art25_requalification_cues == []
    assert fs4.annex_iii_domain == "none"
