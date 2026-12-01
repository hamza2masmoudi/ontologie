"""tests/unit/test_reasoning_precision.py — Suite de précision métier sur 5 scénarios IA × Cyber réels.

Vérifie qu'aucun faux positif grossier ne réapparaît (ex: Art. 50(5) deepfake sur des emails,
Art. 26(11) autorité publique sur une banque privée, collaborative model development sur un déployeur)
et que les combinaisons critiques (trifecta agentique, angle mort > 10k€, Art. 27 FRIA banque+crédit,
Art. 5 pratique interdite, D3FEND/NIST 800-53 SOC) sont exactement prouvées.
"""

from __future__ import annotations

import asyncio

import pytest

from cartographe.ingest.loader import load_into_repo
from cartographe.models import AnalyzeOptions, AnalyzeRequest
from cartographe.repo.memory_repo import MemoryRepo
from cartographe.retrieve.pipeline import analyze_text


@pytest.fixture(scope="module")
def loaded_repo():
    async def _init():
        repo = MemoryRepo()
        await repo.connect()
        await load_into_repo(repo, validate=False)
        return repo
    return asyncio.run(_init())


async def _run(repo: MemoryRepo, text: str):
    return await analyze_text(
        AnalyzeRequest(text=text, options=AnalyzeOptions(depth=2, include_unreviewed=True, include_brief=False)),
        repo,
        llm_client=None,
    )


def _all_source_refs(resp, source_id: str | None = None) -> list[str]:
    out: list[str] = []
    buckets = (
        "obligations_exigences", "recommandations_methodes", "risques_techniques_attaque",
        "vulnerabilites", "dommages", "objectifs_controle", "mesures", "sanctions_echeances",
    )
    for pr in resp.par_referentiel:
        if source_id and pr.referentiel != source_id:
            continue
        for bn in buckets:
            for it in getattr(pr, bn, []):
                out.append(it.source_ref or "")
    return out


def _all_titles_lower(resp) -> str:
    buckets = (
        "obligations_exigences", "recommandations_methodes", "risques_techniques_attaque",
        "vulnerabilites", "dommages", "objectifs_controle", "mesures", "sanctions_echeances",
    )
    return " ".join(
        it.title.lower()
        for pr in resp.par_referentiel
        for bn in buckets
        for it in getattr(pr, bn, [])
    )


@pytest.mark.asyncio
async def test_scenario_1_bank_mcp_agent_zero_false_positives(loaded_repo):
    txt = (
        "Nous sommes une banque française (déployeur). Un agent IA lit les emails entrants, "
        "interroge notre base vectorielle de contrats et appelle notre API ERP en écriture via un serveur MCP. "
        "Un humain valide uniquement les paiements > 10k€. Quels sont nos risques et obligations ?"
    )
    resp = await _run(loaded_repo, txt)
    rr = resp.reasoning_report
    fs = rr["fact_sheet"]

    assert fs["actor_role"] == "deployer"
    assert fs["org_type"] == "bank_insurance"
    assert fs["human_oversight"] == "threshold_partial"
    assert fs["generates_synthetic_media"] is False

    # Aucun faux positif deepfake / presse / autorité publique / training model
    ai_act_refs = _all_source_refs(resp, "ai-act")
    assert not any(r.startswith("Art. 50(5)") for r in ai_act_refs), f"Art. 50(5) deepfake leaked: {ai_act_refs}"
    assert not any(r.startswith("Art. 50(6)") for r in ai_act_refs), f"Art. 50(6) presse leaked: {ai_act_refs}"
    assert not any(r.startswith("Art. 26(11)") for r in ai_act_refs), f"Art. 26(11) autorité publique leaked: {ai_act_refs}"
    assert "collaborative model development" not in _all_titles_lower(resp)

    # Preuves attendues : Art. 4, Trifecta T-01, Angle mort seuil > 10k€, actions A/B/C en français
    rule_refs = {r["article_ref"] for r in rr["applicable_rules"]}
    assert "Art. 4" in rule_refs
    threat_ids = {t["threat_id"] for t in rr["proven_threats"]}
    assert {"T-01", "T-02", "T-03"}.issubset(threat_ids)
    assert len(rr["blind_spots"]) >= 1
    assert "seuil" in rr["blind_spots"][0].lower() or "10k" in rr["blind_spots"][0].lower()
    assert len(rr["recommended_actions"]) >= 4


@pytest.mark.asyncio
async def test_scenario_2_hr_cv_provider_high_risk(loaded_repo):
    txt = (
        "Nous développons en tant que fournisseur un système IA de pré-sélection et scoring de CV "
        "pour les équipes RH en Europe. Quelles obligations AI Act, clauses ISO 42001 et risques s'appliquent ?"
    )
    resp = await _run(loaded_repo, txt)
    rr = resp.reasoning_report

    assert rr["qualification_code"] == "high_risk_annex_iii"
    assert rr["fact_sheet"]["actor_role"] == "provider"
    assert rr["fact_sheet"]["annex_iii_domain"] == "employment_hr"

    rule_refs = {r["article_ref"] for r in rr["applicable_rules"]}
    assert {"Art. 9", "Art. 10", "Art. 13", "Art. 14", "Art. 15", "Art. 16"}.issubset(rule_refs)
    assert "Art. 26" not in rule_refs
    assert any(t["threat_id"] == "T-04" for t in rr["proven_threats"])
    assert not any(t["threat_id"] == "T-01" for t in rr["proven_threats"])  # Pas d'agent MCP ici


@pytest.mark.asyncio
async def test_scenario_3_bank_credit_scoring_deployer_triggers_fria_art27(loaded_repo):
    txt = (
        "Nous sommes une banque française (déployeur). Nous déployons un outil de scoring de crédit "
        "pour évaluer la solvabilité de nos clients en Europe."
    )
    resp = await _run(loaded_repo, txt)
    rr = resp.reasoning_report

    assert rr["qualification_code"] == "high_risk_annex_iii"
    assert rr["fact_sheet"]["actor_role"] == "deployer"
    assert rr["fact_sheet"]["org_type"] == "bank_insurance"
    assert rr["fact_sheet"]["annex_iii_domain"] == "credit_scoring"

    rule_refs = {r["article_ref"] for r in rr["applicable_rules"]}
    assert "Art. 26" in rule_refs
    assert "Art. 27" in rule_refs  # FRIA obligatoire banque + scoring crédit !
    assert "Art. 16" not in rule_refs  # Pas fournisseur !
    ai_act_refs = _all_source_refs(resp, "ai-act")
    assert not any(r.startswith("Art. 26(11)") for r in ai_act_refs)


@pytest.mark.asyncio
async def test_scenario_4_soc_siem_edr_d3fend_nist(loaded_repo):
    txt = (
        "Notre SOC déploie un assistant LLM connecté au SIEM pour trier les alertes, "
        "enrichir avec de la CTI et proposer des playbooks de confinement EDR. "
        "Quelles mesures D3FEND et NIST 800-53 mettre en place ?"
    )
    resp = await _run(loaded_repo, txt)
    rr = resp.reasoning_report

    assert any(t["threat_id"] == "T-05" for t in rr["proven_threats"])
    refs_present = {p.referentiel for p in resp.par_referentiel}
    assert "mitre-d3fend" in refs_present
    assert "nist-800-53-r5" in refs_present
    ai_act_refs = _all_source_refs(resp, "ai-act")
    assert not any(r.startswith("Art. 50(5)") for r in ai_act_refs)
    assert not any(r.startswith("Art. 26(11)") for r in ai_act_refs)


@pytest.mark.asyncio
async def test_scenario_5_prohibited_emotion_recognition_workplace(loaded_repo):
    txt = (
        "Nous souhaitons déployer une IA de reconnaissance des émotions au travail "
        "pour analyser les visages de nos employés en open space en France."
    )
    resp = await _run(loaded_repo, txt)
    rr = resp.reasoning_report

    assert rr["qualification_code"] == "prohibited"
    assert any(r["article_ref"] == "Art. 5" and r["severity"] == "alerte_critique" for r in rr["applicable_rules"])
    assert rr["recommended_actions"][0]["priority"] == "P0"
    assert "Art. 5" in rr["recommended_actions"][0]["sources_cited"][0]
