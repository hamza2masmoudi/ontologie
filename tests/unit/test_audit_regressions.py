"""tests/unit/test_audit_regressions.py — Tests de régression des 7 couches de l'audit pré-démo."""

from __future__ import annotations

import base64
import zlib
import urllib.parse

import pytest

from cartographe.nlu.doc_extract import extract_document_from_base64
from cartographe.reasoning.engine import run_reasoning_engine
from cartographe.reasoning.facts import extract_fact_sheet
from cartographe.retrieve.fr_labels import format_display_title
from cartographe.retrieve.pipeline import _R6_R7_FORBIDDEN_RE, verify_prose_grounding


def test_mitre_atlas_mitigation_translations_exact():
    assert "télémétrie" in format_display_title("AI Telemetry Logging", "mitre-atlas", "AML.M0024")[0].lower()
    assert "veille" in format_display_title("AI Threat Intelligence Program", "mitre-atlas", "AML.M0042")[0].lower()
    assert "alignement" in format_display_title("Generative AI Model Alignment", "mitre-atlas", "AML.M0022")[0].lower()
    assert "inventaire" in format_display_title("AI Bill of Materials", "mitre-atlas", "AML.M0023")[0].lower()


def test_missing_control_negation_preserves_components():
    f = extract_fact_sheet(
        "Nous déployons un assistant RAG sur pgvector sans contrôle d'accès sur le RAG et aucun humain ne valide les virements."
    )
    assert "rag_vector_db" in f.components
    assert "financial_transactions" in f.action_capabilities


def test_false_positives_import_distrib_biometrics_medical():
    f = extract_fact_sheet(
        "Nous déployons un outil interne pour importer des PDF, calculer notre empreinte carbone, et faire du distributed training."
    )
    assert f.actor_role != "importer"
    assert f.actor_role != "distributor"
    assert "biometrics" not in f.components

    f_med = extract_fact_sheet("Assistant LLM de synthèse de comptes-rendus cliniques internes pour un cabinet médical.")
    assert f_med.annex_iii_domain != "essential_services"


def test_ai_act_art26_11_private_deployer_and_art50_4_deepfake():
    res_hr = run_reasoning_engine("Nous sommes une PME privée et nous déployons un outil IA de tri de CV pour le recrutement.")
    refs = {r.article_ref for r in res_hr.applicable_rules}
    assert "Art. 26(11)" in refs
    assert "Art. 26(8)" not in refs
    assert "Art. 26(8)" in res_hr.excluded_article_refs
    assert "Art. 26(11)" not in res_hr.excluded_article_refs

    res_df = run_reasoning_engine("Nous générons des vidéos deepfake synthétiques pour nos campagnes clients.")
    df_rules = [r for r in res_df.applicable_rules if r.article_num == 50]
    assert any("50(4)" in r.title_fr for r in df_rules)
    assert not any("50(5)" in r.title_fr for r in df_rules)


def test_ai_act_art27_fria_critical_infra_exempt_and_credit_included():
    res_ci = run_reasoning_engine("Nous sommes une autorité publique déployant une IA sur un réseau électrique (infrastructure critique).")
    assert all(r.article_num != 27 for r in res_ci.applicable_rules)

    res_cr = run_reasoning_engine("Nous sommes une fintech privée déployant un modèle de scoring de crédit pour nos clients.")
    assert any(r.article_num == 27 for r in res_cr.applicable_rules)


def test_r6_forbidden_regex_and_grounding_verifier():
    assert _R6_R7_FORBIDDEN_RE.search("Conforme à 100 % au règlement.")
    assert _R6_R7_FORBIDDEN_RE.search("Système 100% sécurisé.")
    assert _R6_R7_FORBIDDEN_RE.search("Solution certifiée et industrielle.")

    facts = {
        "demande_utilisateur": "Est-ce que Art. 99 s'applique ?",
        "articles_volontairement_ecartes": ["Art. 27 écarté"],
        "obligations_applicables_prouvees": ["Art. 4 — Maîtrise de l'IA"],
    }
    prose = "Selon Art. 99 vous risquez 35 M€. L'Art. 4 impose la maîtrise de l'IA. L'Art. 27 est aussi obligatoire."
    cleaned = verify_prose_grounding(prose, facts)
    assert "Art. 4" in cleaned
    assert "Art. 99" not in cleaned
    assert "Art. 27" not in cleaned


def test_drawio_compressed_diagram_extraction():
    inner_xml = '<mxGraphModel><root><mxCell id="2" value="Serveur MCP ERP"/><mxCell id="3" value="Base RAG pgvector"/></root></mxGraphModel>'
    encoded = urllib.parse.quote(inner_xml, safe="")
    comp = zlib.compressobj(level=9, wbits=-15)
    deflated = comp.compress(encoded.encode("utf-8")) + comp.flush()
    b64_diag = base64.b64encode(deflated).decode("ascii")
    outer = f'<mxfile><diagram name="Arch">{b64_diag}</diagram></mxfile>'.encode("utf-8")
    doc = extract_document_from_base64("arch.drawio", base64.b64encode(outer).decode("ascii"))
    assert "Serveur MCP ERP" in doc.extracted_text
    assert "Base RAG pgvector" in doc.extracted_text


def test_summarize_node_endpoint_uses_canonical_node_text():
    from fastapi.testclient import TestClient
    from cartographe.api.main import app

    with TestClient(app) as client:
        # Récupérer un vrai node_id présent dans le graphe pour exercer la branche node is not None
        a_resp = client.post(
            "/v1/analyze",
            json={
                "text": "Nous déployons un assistant RAG avec un serveur MCP connecté à notre ERP.",
                "options": {"include_brief": False},
            },
        )
        assert a_resp.status_code == 200
        first_id = None
        for pr in a_resp.json().get("par_referentiel", []):
            for bucket in ("risques_techniques_attaque", "mesures", "obligations_exigences"):
                items = pr.get(bucket) or []
                if items:
                    first_id = items[0]["id"]
                    break
            if first_id:
                break
        assert first_id is not None

        r = client.post(
            "/v1/summarize-node",
            json={
                "node_id": first_id,
                "title": "Override attempt",
                "referentiel": "fake",
                "source_ref": "FAKE",
                "excerpt": "",
            },
        )
        assert r.status_code == 200
        data = r.json()
        assert data.get("summary")


def test_concepts_have_typed_family_attributes_and_subclass_edges():
    from cartographe.ingest.loader import load_concept_nodes_and_edges
    from ontology.validate import validate_concepts

    vres = validate_concepts()
    assert vres.ok, f"validate_concepts errors: {vres.errors}"

    nodes, edges = load_concept_nodes_and_edges()
    by_id = {n.id: n for n in nodes}

    # Acteur
    assert by_id["concept:Acteur:Fournisseur"].liability_scope == "conception_mise_sur_marche_conformite_ce"
    assert "Art. 16" in by_id["concept:Acteur:Fournisseur"].key_articles
    assert by_id["concept:Acteur:IdentiteNonHumaine"].entity_type == "non_human_identity"

    # Element
    assert by_id["concept:Element:Norm"].granularity == "enonce_deontique"
    assert by_id["concept:Element:AmendingAct"].provenance.valid_from == "2026-07-27"

    # SystemeIA
    assert by_id["concept:SystemeIA:Agent"].planning_capability is True
    assert by_id["concept:SystemeIA:Agent"].tool_use is True
    assert by_id["concept:SystemeIA:Component:ServeurMCP"].role_in_lifecycle == "serveur_mcp"
    assert by_id["concept:SystemeIA:RiskClass:HautRisque"].defeasible is True

    # VoletAttaque
    assert by_id["concept:VoletAttaque:ProhibitedUse:ScoringSocial"].mitigable is False
    assert by_id["concept:VoletAttaque:Technique:PromptInjection"].severity == "critique"

    # VoletDefense
    assert by_id["concept:VoletDefense:ControlImplementation:LeastPrivilege"].impl_type == "technique"
    assert by_id["concept:VoletDefense:ControlImplementation:HumanOversight"].impl_type == "organisationnelle"
    assert by_id["concept:VoletDefense:EvidenceType:LogAudit"].evidence_format == "log"

    # Pilotage
    assert by_id["concept:Pilotage:Sanction:Art99_4_PractiquesInterdites"].max_amount_eur == 35000000
    assert by_id["concept:Pilotage:Sanction:Art99_4_PractiquesInterdites"].max_turnover_percent == 7.0
    assert by_id["concept:Pilotage:Milestone:Omnibus_HautRisqueAnnexeIII"].milestone_date == "2027-12-02"
    assert by_id["concept:Pilotage:Milestone:Omnibus_HautRisqueAnnexeIII"].regulation == "Omnibus"
    assert by_id["concept:Pilotage:Exception:Art6_3_ExceptionHautRisque"].exception_defeasible is True

    # Chaque concept porte au moins un attribut métier propre à sa famille
    for n in nodes:
        attrs = n.family_attributes()
        assert attrs, f"Concept sans attributs métier: {n.id}"

    # Nouvelles arêtes SUBCLASS_OF générées depuis parent:
    assert len(edges) >= 80
