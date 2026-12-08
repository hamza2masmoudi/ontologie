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


def test_graph_driven_reasoning_dynamic_milestones_and_sanctions():
    """Chantier 1 : engine.py doit lire jalons, sanctions, exception Art. 6(3) et profils acteurs depuis le graphe."""
    from copy import deepcopy
    from cartographe.reasoning.engine import run_reasoning_engine
    from cartographe.reasoning.graph_knowledge import get_graph_knowledge

    base_kb = get_graph_knowledge(None)
    assert base_kb.milestones["annex_iii"]["date"] == "2027-12-02"
    assert base_kb.sanctions["prohibited"]["max_amount_eur"] == 35_000_000

    # Mutation du graphe en mémoire : engine.py doit refléter les nouvelles valeurs sans modification du code
    custom_kb = deepcopy(base_kb)
    custom_kb.milestones["annex_iii"]["date"] = "2028-06-30"
    custom_kb.sanctions["prohibited"]["max_amount_eur"] = 42_000_000

    hr_res = run_reasoning_engine(
        "Nous déployons un outil IA interne de tri de CV et scoring de candidats pour notre service RH.",
        graph_kb=custom_kb,
    )
    hr_rules = [r for r in hr_res.applicable_rules if r.article_num in (6, 26)]
    assert hr_rules, "Règles Haut Risque Annexe III (Art. 6 / Art. 26) attendues"
    assert any("30 juin 2028" in (r.effective_date or "") for r in hr_rules)
    assert hr_res.role_profile is not None
    assert hr_res.role_profile.get("key_articles")

    prohib_res = run_reasoning_engine(
        "Système de notation sociale citoyenne attribuant un score de comportement en espace public.",
        graph_kb=custom_kb,
    )
    art5_rules = [r for r in prohib_res.applicable_rules if r.rule_id == "R-AI-01"]
    assert art5_rules, "Règle R-AI-01 (Art. 5) attendue"
    assert "42 M€" in art5_rules[0].gap_note
    assert "non atténuable" in art5_rules[0].gap_note.lower()


def test_graph_driven_reasoning_with_full_repo_edges():
    """Chantier 1 : la traversée MemoryRepo enrichit graph_driven_evidence avec sensibilité + arêtes TARGETS/MITIGATES."""
    import asyncio
    from cartographe.ingest.loader import load_into_repo
    from cartographe.reasoning.engine import run_reasoning_engine
    from cartographe.repo import MemoryRepo

    repo = MemoryRepo()
    asyncio.run(load_into_repo(repo, validate=False))

    res = run_reasoning_engine(
        "Nous concevons un agent IA autonome avec RAG pgvector et serveur MCP connecté à notre ERP interne.",
        repo=repo,
    )
    assert res.graph_driven_evidence, "graph_driven_evidence doit être renseigné depuis le graphe"
    by_comp = {ev["component"]: ev for ev in res.graph_driven_evidence}
    assert any(
        ev["targets_count"] > 0 or ev["mitigates_count"] > 0
        for ev in by_comp.values()
    ), f"Arêtes TARGETS/MITIGATES attendues dans graph_driven_evidence : {by_comp}"
    assert any(ev.get("sensitivity_level") for ev in by_comp.values())
    assert res.role_profile is not None


def test_vlm_diagram_extraction_and_ocr_fallback(monkeypatch):
    """Chantier 2 : fusion VLM + OCR en RAM, nettoyage <think>, redimensionnement et bascule OCR seul."""
    import base64
    import io
    from PIL import Image
    from cartographe.models import DocExtractResponse, HealthResponse
    from cartographe.nlu import doc_extract
    from cartographe.nlu.vision_vlm import _clean_vlm_output, _prepare_pil_image_ram

    # 1. Nettoyage balises <think> et blocs markdown
    cleaned = _clean_vlm_output("<think>raisonnement interne</think>\n```text\n- Flux : Email -> Agent LLM (lecture)\n```")
    assert cleaned == "- Flux : Email -> Agent LLM (lecture)"

    # 2. Redimensionnement RAM-only ≤ 1024px
    big = Image.new("RGB", (2400, 1200), (255, 255, 255))
    buf_big = io.BytesIO()
    big.save(buf_big, format="PNG")
    resized = _prepare_pil_image_ram(buf_big.getvalue())
    assert max(resized.size) <= 1024
    assert resized.size == (1024, 512)

    # 3. Fusion VLM + OCR sur image PNG en base64
    small = Image.new("RGB", (320, 180), (255, 255, 255))
    buf_small = io.BytesIO()
    small.save(buf_small, format="PNG")
    b64_png = base64.b64encode(buf_small.getvalue()).decode("ascii")

    monkeypatch.setattr(doc_extract, "_ocr_image_bytes", lambda _raw: "Email Client | Agent LLM | Serveur MCP ERP")
    monkeypatch.setattr(
        doc_extract,
        "analyze_diagram_image_bytes",
        lambda _raw, ocr_hint="": "- Composants IA & SI : Agent LLM, Serveur MCP ERP\n- Flux orientés : Email Client -> Agent LLM (lecture) -> Serveur MCP ERP (écriture)",
    )
    doc = doc_extract.extract_document_from_base64("archi.png", b64_png)
    assert doc.used_vlm is True
    assert "VLM" in doc.kind
    assert "[Analyse visuelle VLM — composants & flux]" in doc.extracted_text
    assert "Serveur MCP ERP (écriture)" in doc.extracted_text
    assert "[Texte OCR]" in doc.extracted_text

    # 4. Bascule gracieuse OCR seul si VLM indisponible / retourne ""
    monkeypatch.setattr(doc_extract, "analyze_diagram_image_bytes", lambda _raw, ocr_hint="": "")
    doc_fallback = doc_extract.extract_document_from_base64("archi.png", b64_png)
    assert doc_fallback.used_vlm is False
    assert doc_fallback.kind == "Image OCR (.png)"
    assert "Serveur MCP ERP" in doc_fallback.extracted_text

    # 5. Contrats Pydantic exposés par l'API
    h = HealthResponse(
        status="ok",
        neo4j_connected=False,
        ollama_available=False,
        embeddings_available=False,
        mlx_available=True,
        ocr_available=True,
        vlm_available=True,
    )
    assert h.vlm_available is True
    d = DocExtractResponse(
        filename="archi.png",
        kind="Image VLM + OCR (.png)",
        pages_or_slides=1,
        extracted_text="ok",
        used_vlm=True,
    )
    assert d.used_vlm is True


def test_v3_unified_endpoints_ontology_analyze_and_refine():
    """V3 unifiée : /v1/ontology-graph, /v1/analyze-v3 (graphe 6 familles + trace 5 colonnes) et /v1/refine-v3."""
    from fastapi.testclient import TestClient
    from cartographe.api.main import app

    with TestClient(app) as client:
        # 1. Vue Ontologie complète (123 concepts typés)
        ro = client.get("/v1/ontology-graph")
        assert ro.status_code == 200
        onto = ro.json()
        assert set(onto["families"].keys()) == {"socle", "evenement", "mesure", "acteur", "actif", "pilotage"}
        assert len(onto["nodes"]) >= 120
        assert len(onto["edges"]) >= 80
        assert any(n["props"] for n in onto["nodes"])

        # 2. Analyse V3 (Chat + Artefact graphe + Traitement 5 colonnes)
        prompt = (
            "Nous sommes une banque française (déployeur). Nous déployons un assistant IA interne "
            "avec RAG pgvector sans ACL et un agent autonome relié via serveur MCP en écriture à notre ERP."
        )
        ra = client.post(
            "/v1/analyze-v3",
            json={"text": prompt, "options": {"include_brief": False}, "used_vlm": True, "attached_filename": "archi.png"},
        )
        assert ra.status_code == 200, ra.text
        payload = ra.json()
        assert "analysis" in payload and "v3" in payload
        v3 = payload["v3"]
        assert len(v3["graph"]["nodes"]) >= 5
        assert len(v3["graph"]["edges"]) >= 3
        assert len(v3["traitement"]["columns"]) == 5
        assert len(v3["traitement"]["links"]) >= 5
        assert v3["traitement"]["stats"]["vlm"] is True

        # 3. Simulation What-If V3 en direct
        rr = client.post(
            "/v1/refine-v3",
            json={
                "base_text": prompt,
                "refinement": "Et si on passe en lecture seule sans serveur MCP et avec cloisonnement ACL dans le RAG ?",
                "current_fact_sheet": payload["analysis"]["reasoning_report"]["fact_sheet"],
                "options": {"include_brief": False},
            },
        )
        assert rr.status_code == 200, rr.text
        ref = rr.json()
        assert ref["is_architecture_update"] is True
        assert ref["v3"] is not None
        assert len(ref["v3"]["traitement"]["columns"]) == 5

        # 4. Page racine / sert bien l'UI V3 (zéro CDN externe)
        home = client.get("/")
        assert home.status_code == 200
        assert "Cartographe v3" in home.text
        assert "cdnjs.cloudflare.com" not in home.text
        assert "fonts.googleapis.com" not in home.text
