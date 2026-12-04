"""src/cartographe/reasoning/engine.py — Couches 2 & 3 : Moteur d'Applicabilité, Analyse d'Écarts & Risques.

Évalue les règles logiques explicites sur la SystemFactSheet (Couche 1 universelle) :
1. Arbre réglementaire AI Act complet : chaîne de valeur (Fournisseur, Déployeur, Importateur Art. 23,
   Distributeur Art. 24, Mandataire Art. 22, requalification Art. 25 marque blanche / fine-tuning),
   Art. 26(7) CSE en RH, Art. 26(11) autorité publique, Art. 27 FRIA, échéances 2025–2027 et livrables DPO.
2. Analyse d'écarts (Gap) et angles morts sur les contrôles déjà en place (SSO sans ACL RAG,
   validation sur seuil contournable par fractionnement, WAF face à l'injection sémantique).
3. Menaces combinatoires contextualisées (MLOps, API d'inférence, Edge/IoT, multi-agents, SOC/SIEM,
   RAG, agents/MCP, Shadow AI, attaques externes) — complétées en Couche 3 par la découverte
   directe dans le graphe officiel (4 802 nœuds / 5 225 arêtes MITIGATES).
4. Notices transparentes R9 (ISO payantes) et frontières réglementaires hors base (RGPD, DORA, NIS2).
"""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from cartographe.models import NodeBase
from cartographe.reasoning.facts import SystemFactSheet, extract_fact_sheet
from cartographe.reasoning.graph_knowledge import (
    GraphKnowledge,
    get_graph_knowledge,
)


class ApplicableRule(BaseModel):
    rule_id: str
    article_ref: str
    article_num: int
    title_fr: str
    severity: Literal["alerte_critique", "applicable", "conditionnel"] = "applicable"
    condition_matched: str
    compliance_status: Literal["non_couvert", "partiel", "a_verifier"] = "a_verifier"
    gap_note: str
    effective_date: str | None = None
    deliverable_fr: str | None = None
    node_id: str | None = None
    source_url: str | None = None


class ProvenThreat(BaseModel):
    threat_id: str
    title_fr: str
    surface: str
    severity: Literal["critique", "elevee", "moyenne"] = "elevee"
    trigger_logic: str
    entry_point_fr: str | None = None
    impact_fr: str | None = None
    blind_spot_note: str | None = None
    framework_codes: list[str] = Field(default_factory=list)
    node_ids: list[str] = Field(default_factory=list)


class RecommendedAction(BaseModel):
    code: str  # "A", "B", "C", "D", "E", "F"
    title_fr: str
    rationale_fr: str
    priority: Literal["P0", "P1", "P2"]
    owner: str
    scope: Literal["interne", "fournisseur_contrat", "gouvernance"] = "interne"
    status: Literal["non_couvert", "partiel"] = "non_couvert"
    sources_cited: list[str] = Field(default_factory=list)
    linked_threat_ids: list[str] = Field(default_factory=list)
    node_id: str | None = None
    referentiel: str | None = None
    source_ref: str | None = None


class ReasoningResult(BaseModel):
    fact_sheet: SystemFactSheet
    display_mode: Literal["risk_direct", "compliance_audit"] = "risk_direct"
    qualification_code: str
    qualification_label: str
    compliance_posture: str
    applicable_rules: list[ApplicableRule] = Field(default_factory=list)
    excluded_reasons: list[str] = Field(default_factory=list)
    excluded_article_nums: set[int] = Field(default_factory=set)
    excluded_article_refs: set[str] = Field(default_factory=set)
    exclude_model_training_measures: bool = False
    proven_threats: list[ProvenThreat] = Field(default_factory=list)
    blind_spots: list[str] = Field(default_factory=list)
    recommended_actions: list[RecommendedAction] = Field(default_factory=list)
    target_queries: list[str] = Field(default_factory=list)
    r9_notices: list[str] = Field(default_factory=list)
    scope_notices: list[str] = Field(default_factory=list)
    focused_referentiels: set[str] = Field(default_factory=set)
    graph_driven_evidence: list[dict[str, Any]] = Field(default_factory=list)
    role_profile: dict[str, Any] = Field(default_factory=dict)


def _evaluate_ai_act(
    f: SystemFactSheet,
    kb: GraphKnowledge | None = None,
) -> tuple[str, str, str, list[ApplicableRule], list[str], set[int], set[str]]:
    """Arbre de décision conditionnel AI Act complet piloté par les attributs du graphe
    (jalons Pilotage:Milestone, sanctions Pilotage:Sanction, exceptions Pilotage:Exception, rôles Acteur)."""
    kb = kb or get_graph_knowledge()
    dt_prohibited = kb.format_milestone_badge("prohibited", prefix="En vigueur") or "En vigueur · 2 fév. 2025"
    dt_gpai = kb.format_milestone_badge("gpai", prefix="En vigueur") or "En vigueur · 2 août 2025"
    dt_transparency = kb.format_milestone_badge("transparency", prefix="Échéance") or "Échéance · 2 août 2026"
    dt_omnibus_ncii = kb.format_milestone_badge("omnibus_ncii", prefix="Échéance") or "Échéance · 2 déc. 2026 (Omnibus 2026/1744)"
    dt_annex_iii = kb.format_milestone_badge("annex_iii", prefix="Échéance") or "Échéance · 2 déc. 2027 (report Omnibus 2026/1744)"
    dt_annex_i = kb.format_milestone_badge("annex_i", prefix="Échéance") or "Échéance · 2 août 2028 (report Omnibus 2026/1744)"
    sanctions_summary = kb.format_sanctions_summary()
    exc63_cond = (kb.exceptions.get("art6_3") or {}).get("condition") or "Tâche préparatoire étroite hors profilage"

    rules: list[ApplicableRule] = []
    excluded_reasons: list[str] = []
    excluded_nums: set[int] = set()
    excluded_refs: set[str] = set()

    # Cas 1 : Question réglementaire pure (amendes / sanctions / calendrier AI Act)
    if f.query_intent == "regulatory_lookup":
        excluded_nums.update(range(1, 99))
        excluded_nums.add(100)
        excluded_nums.update(range(102, 113))
        excluded_reasons.append(
            "Obligations techniques par système (Art. 4–55) écartées : votre question porte directement sur les sanctions et échéances de l'AI Act."
        )
        rules.extend([
            ApplicableRule(
                rule_id="R-AI-99",
                article_ref="Art. 99(3)",
                article_num=99,
                title_fr=f"Art. 99 — Plafonds d'amendes administratives ({sanctions_summary})",
                severity="alerte_critique",
                condition_matched="Consultation des sanctions pécuniaires AI Act (paliers lus depuis Pilotage:Sanction)",
                compliance_status="a_verifier",
                effective_date=kb.format_milestone_badge("gpai", prefix="Applicable") or "Applicable · 2 août 2025",
                deliverable_fr="Cartographie d'exposition aux plafonds Art. 99",
                gap_note=f"Paliers Art. 99 ({sanctions_summary}) : non-respect Art. 5 (plafond maximal) ; obligations haut risque / transparence ; informations inexactes.",
            ),
            ApplicableRule(
                rule_id="R-AI-101",
                article_ref="Art. 101(1)",
                article_num=101,
                title_fr="Art. 101 — Amendes applicables aux fournisseurs de modèles GPAI (jusqu'à 15 M€ / 3 %)",
                severity="applicable",
                condition_matched="Régime de sanctions propre aux modèles d'IA à usage général",
                compliance_status="a_verifier",
                effective_date="Applicable · 2 août 2026 (amendes GPAI)",
                deliverable_fr="Suivi conformité fournisseurs GPAI",
                gap_note="La Commission européenne peut infliger aux fournisseurs de modèles GPAI des amendes allant jusqu'à 3 % du CA mondial annuel ou 15 M€.",
            ),
            ApplicableRule(
                rule_id="R-AI-113",
                article_ref="Art. 113(3)",
                article_num=113,
                title_fr="Art. 113 — Calendrier d'entrée en application (AI Act 2024/1689 + Omnibus 2026/1744)",
                severity="applicable",
                condition_matched="Échéances légales d'application du règlement (UE) 2024/1689 modifié par Omnibus (UE) 2026/1744",
                compliance_status="a_verifier",
                effective_date="Jalons 2025 · 2026 · 2027 · 2028",
                deliverable_fr="Feuille de route de mise en conformité datée (incluant reports Omnibus)",
                gap_note="2 fév. 2025 : Art. 4 et Art. 5 · 2 août 2025 : GPAI (Art. 53–55) · 2 août 2026 : Art. 50 transparence · 2 déc. 2026 : nouvelles interdictions Art. 5(1)(ba)/(bb) (Omnibus) · 2 déc. 2027 : haut risque Annexe III (report Omnibus) · 2 août 2028 : haut risque Annexe I (report Omnibus).",
            ),
        ])
        return (
            "regulatory_lookup",
            "Repères réglementaires AI Act — Sanctions (Art. 99/101) & calendrier (Art. 113)",
            "Synthèse des plafonds de sanctions et des jalons d'entrée en application du règlement (UE) 2024/1689 (aide à l'analyse, pas un avis juridique).",
            rules,
            excluded_reasons,
            excluded_nums,
            excluded_refs,
        )

    # Cas 2 : Défense contre une attaque externe assistée par IA (phishing LLM, deepfake vocal)
    if f.query_intent == "defend_against_ai_attack":
        excluded_nums.update(range(1, 114))
        excluded_reasons.append(
            "Obligations AI Act (Art. 4–55) écartées : votre organisation subit une menace externe assistée par IA (phishing / deepfake) et ne déploie pas un système d'IA réglementé dans ce scénario."
        )
        return (
            "external_threat",
            "Défense contre des attaques externes assistées par IA (hors obligations déployeur AI Act)",
            "Enjeu opérationnel et défensif : priorité aux procédures anti-fraude hors-bande, au filtrage de messagerie et à la sensibilisation contre l'ingénierie sociale assistée par IA.",
            rules,
            excluded_reasons,
            excluded_nums,
            excluded_refs,
        )

    # Articles institutionnels / organismes notifiés toujours exclus
    excluded_nums.update(range(1, 4))
    excluded_nums.update(range(28, 50))
    excluded_nums.update(range(56, 72))
    excluded_nums.update(range(74, 113))
    # Préserver les articles clés pertinents pour haut risque / évaluation / explication / legacy
    if f.annex_iii_domain != "none" or f.annex_i_product_safety:
        excluded_nums.difference_update({43, 47, 48, 49, 86, 111})

    # Chaîne de valeur Art. 22–25 : n'exclure que les rôles absents
    has_art25 = bool(f.art25_requalification_cues)
    has_non_eu = "non_eu_vendor" in f.secondary_signals
    if not (f.actor_role == "importer" or (has_non_eu and f.annex_iii_domain != "none")):
        excluded_nums.add(22)
    if f.actor_role != "importer":
        excluded_nums.add(23)
    if f.actor_role != "distributor":
        excluded_nums.add(24)
    if not has_art25:
        excluded_nums.add(25)

    # Exclusions conditionnelles exactes sur Art. 50 (1–4) & Art. 26(8) & GPAI
    if not f.generates_synthetic_media:
        excluded_refs.add("Art. 50(2)")
        excluded_reasons.append("Art. 50(2) écarté : aucune génération de contenus audio, image ou vidéo synthétiques détectée.")
    if (
        f.prohibited_cues != "emotion_workplace"
        and "emotion_recognition_non_workplace" not in f.secondary_signals
        and "biometrics" not in f.components
    ):
        excluded_refs.add("Art. 50(3)")
        excluded_reasons.append("Art. 50(3) écarté : aucun système de reconnaissance des émotions ou de catégorisation biométrique.")
    if not f.generates_synthetic_media and f.public_facing != "public_publication":
        excluded_refs.add("Art. 50(4)")
        excluded_reasons.append("Art. 50(4) écarté : aucun deepfake ni texte synthétique destiné à une publication d'intérêt public.")
    if f.org_type != "public_authority":
        excluded_refs.add("Art. 26(8)")
        excluded_reasons.append("Art. 26(8) écarté : l'enregistrement déployeur dans la base UE (Art. 49(3)) ne vise que les autorités publiques.")
    is_gpai_provider = f.actor_role == "provider" and f.model_origin == "trained_from_scratch" and "llm" in f.components
    if not is_gpai_provider:
        excluded_nums.update((53, 54, 55))
        excluded_reasons.append("Art. 53–55 (GPAI) écartés : vous n'entraînez pas un modèle d'IA à usage général mis sur le marché.")

    # Cas 3 : Gouvernance Shadow AI pure
    if f.query_intent == "shadow_ai_governance":
        excluded_nums.update(range(8, 28))
        excluded_reasons.append("Art. 8–27 (Haut risque Annexe III) écartés : il s'agit d'un enjeu de gouvernance Shadow AI et de fuite de données.")
        rules.append(ApplicableRule(
            rule_id="R-AI-02",
            article_ref="Art. 4",
            article_num=4,
            title_fr="Art. 4 — Maîtrise de l'IA (formation et encadrement des usages collaborateurs)",
            severity="applicable",
            condition_matched="Usage effectif d'outils IA par les collaborateurs",
            compliance_status="non_couvert",
            effective_date=dt_prohibited,
            deliverable_fr="Charte d'usage IA signée + attestation de sensibilisation",
            gap_note="Encadrer l'usage par une charte claire, former les collaborateurs aux données interdites sur les LLM publics et déployer une alternative interne maîtrisée.",
        ))
        return (
            "shadow_ai",
            "Gouvernance Shadow AI — Fuite de données & maîtrise IA (Art. 4)",
            "Exposition immédiate à la fuite de contrats, code source et données personnelles vers des services IA tiers : priorité au DLP/proxy, à l'alternative interne et à la sensibilisation Art. 4.",
            rules,
            excluded_reasons,
            excluded_nums,
            excluded_refs,
        )

    # Cas 4 : Construction, importation ou déploiement d'un système IA
    # 1. Alerte critique Art. 5 (incluant Omnibus 2026/1744 Art. 5(1)(ba)/(bb))
    if f.prohibited_cues != "none":
        is_ncii = f.prohibited_cues == "ncii_csam"
        rules.append(ApplicableRule(
            rule_id="R-AI-01",
            article_ref="Art. 5(1)(ba)/(bb)" if is_ncii else "Art. 5",
            article_num=5,
            title_fr=(
                "Art. 5(1)(ba)/(bb) — Interdiction des contenus intimes non consentis / CSAM (Omnibus 2026/1744)"
                if is_ncii
                else "Art. 5 — Pratiques d'IA interdites"
            ),
            severity="alerte_critique",
            condition_matched=f"Indice détecté : {f.prohibited_cues}",
            compliance_status="non_couvert",
            effective_date=dt_omnibus_ncii if is_ncii else dt_prohibited,
            deliverable_fr="Note de qualification juridique bloquante (Go / No-Go)",
            gap_note=f"Pratique potentiellement non atténuable techniquement (mitigable=false) : revue juridique bloquante indispensable avant toute poursuite du projet (plafond Art. 99(3) : {sanctions_summary.split(' · ')[0]}).",
        ))

    if "child_vulnerability_art5_1_b" in f.secondary_signals:
        rules.append(ApplicableRule(
            rule_id="R-AI-05-1B",
            article_ref="Art. 5(1)(b)",
            article_num=5,
            title_fr="Art. 5(1)(b) — Vigilance exploitation de la vulnérabilité liée à l'âge (enfants / jouets)",
            severity="alerte_critique",
            condition_matched="Système d'IA interagissant avec des enfants / intégré dans un jouet",
            compliance_status="a_verifier",
            effective_date=dt_prohibited,
            deliverable_fr="Revue juridique & garde-fous anti-manipulation pour mineurs (Art. 5(1)(b))",
            gap_note="Vérifier que le dialogue vocal n'exploite jamais la vulnérabilité liée à l'âge d'un enfant pour influencer dangereusement son comportement (pratique interdite Art. 5(1)(b)).",
        ))

    # 2. Art. 4 (Maîtrise de l'IA)
    if f.actor_role in ("provider", "deployer", "unknown"):
        rules.append(ApplicableRule(
            rule_id="R-AI-02",
            article_ref="Art. 4",
            article_num=4,
            title_fr="Art. 4 — Maîtrise de l'IA (formation des équipes)",
            severity="applicable",
            condition_matched=f"Rôle = {f.actor_role} (obligation générale transversale)",
            compliance_status="non_couvert",
            effective_date=dt_prohibited,
            deliverable_fr="Plan de formation IA + preuves de sensibilisation",
            gap_note="Former les équipes utilisatrices et techniques aux limites, risques d'injection et usages autorisés du système.",
        ))

    # 3. Annexe III — Systèmes potentiellement à haut risque + Chaîne de valeur Art. 22–27
    if f.annex_iii_domain != "none":
        domain_labels = {
            "employment_hr": "Emploi et gestion RH (Annexe III, point 4)",
            "credit_scoring": "Évaluation de solvabilité / crédit (Annexe III, point 5b)",
            "biometrics": "Biométrie (Annexe III, point 1)",
            "critical_infra": "Infrastructure critique (Annexe III, point 2)",
            "education": "Éducation et formation (Annexe III, point 3)",
            "law_enforcement": "Application de la loi / justice (Annexe III, points 6–8)",
            "essential_services": "Services essentiels / santé (Annexe III, point 5)",
        }
        dom_txt = domain_labels.get(f.annex_iii_domain, f.annex_iii_domain)

        # Alerte requalification Art. 25 (marque blanche ou modification substantielle par fine-tuning)
        if has_art25:
            motif_25 = (
                "revente sous votre marque blanche (Art. 25(1)(a))"
                if "white_label_rebrand" in f.art25_requalification_cues
                else "modification substantielle par fine-tuning d'un outil tiers (Art. 25(1)(b))"
            )
            rules.append(ApplicableRule(
                rule_id="R-AI-25",
                article_ref="Art. 25",
                article_num=25,
                title_fr="Art. 25 — Requalification en Fournisseur (marque blanche / modification substantielle)",
                severity="alerte_critique",
                condition_matched=f"Risque de requalification détecté : {motif_25}",
                compliance_status="non_couvert",
                effective_date=dt_annex_iii,
                deliverable_fr="Analyse juridique de chaîne de valeur + répartition contractuelle Art. 25",
                gap_note="Apposer sa marque ou modifier substantiellement un système à haut risque transfère l'ensemble des obligations Fournisseur (Art. 9–17) sur votre organisation.",
            ))

        # Importateur (Art. 23) + Mandataire hors UE (Art. 22)
        if f.actor_role == "importer":
            rules.append(ApplicableRule(
                rule_id="R-AI-23",
                article_ref="Art. 23",
                article_num=23,
                title_fr="Art. 23 — Obligations de l'importateur d'un système haut risque hors UE",
                severity="applicable",
                condition_matched=f"Importation dans l'UE sur domaine {dom_txt}",
                compliance_status="non_couvert",
                effective_date=dt_annex_iii,
                deliverable_fr="Check-list importateur (marquage CE, déclaration UE, mandataire Art. 22, doc technique)",
                gap_note="Avant mise sur le marché UE, s'assurer que le fournisseur hors UE a réalisé l'évaluation de conformité, établi la documentation technique (Annexe IV) et désigné un mandataire dans l'UE (Art. 22).",
            ))
            if not has_art25:
                excluded_nums.update(range(8, 22))
                excluded_nums.update((26, 27))
                excluded_reasons.append("Art. 8–21 (Fournisseur) et Art. 26–27 (Déployeur) écartés au profit de l'Art. 23 (Importateur), sous réserve de non-requalification Art. 25.")

        elif f.actor_role == "distributor" and not has_art25:
            rules.append(ApplicableRule(
                rule_id="R-AI-24",
                article_ref="Art. 24",
                article_num=24,
                title_fr="Art. 24 — Obligations du distributeur d'un système haut risque",
                severity="applicable",
                condition_matched=f"Distribution sur domaine {dom_txt}",
                compliance_status="non_couvert",
                effective_date=dt_annex_iii,
                deliverable_fr="Contrôle de conformité formelle (marquage CE, notice Art. 13)",
                gap_note="S'assurer de la présence du marquage CE, de la notice d'utilisation et de l'absence d'altération des conditions de stockage/transport.",
            ))
            excluded_nums.update(range(8, 22))
            excluded_nums.update((26, 27))

        # Déployeur (même en cas de cumul avec Art. 25 fine-tuning interne !)
        if f.actor_role == "deployer":
            if not has_art25:
                excluded_nums.update(range(8, 22))
                excluded_reasons.append("Art. 8–21 (obligations Fournisseur) écartés au profit de l'Art. 26 (Déployeur haut risque).")
            has_partial = f.human_oversight == "threshold_partial"
            has_full = f.human_oversight == "full_before_action"
            rules.append(ApplicableRule(
                rule_id="R-AI-04A",
                article_ref="Art. 26",
                article_num=26,
                title_fr="Art. 26 — Obligations du déployeur d'un système à haut risque",
                severity="applicable",
                condition_matched=f"Déployeur sur domaine {dom_txt}",
                compliance_status="partiel" if (has_partial or has_full) else "non_couvert",
                effective_date=dt_annex_iii,
                deliverable_fr="Notice fournisseur archivée + désignation supervision humaine + rétention logs ≥ 6 mois",
                gap_note="Appliquer la notice fournisseur, désigner une supervision humaine compétente, surveiller les entrées et conserver les journaux 6 mois minimum.",
            ))
            if f.annex_iii_domain == "employment_hr":
                rules.append(ApplicableRule(
                    rule_id="R-AI-26-7",
                    article_ref="Art. 26(7)",
                    article_num=26,
                    title_fr="Art. 26(7) — Information préalable des travailleurs et représentants (CSE)",
                    severity="applicable",
                    condition_matched="Déploiement d'un système IA à haut risque sur le lieu de travail / RH",
                    compliance_status="non_couvert",
                    effective_date=dt_annex_iii,
                    deliverable_fr="Note & PV d'information du CSE / représentants des travailleurs",
                    gap_note="Informer formellement les représentants des travailleurs (CSE) et les salariés concernés avant la mise en service du système RH.",
                ))
            rules.append(ApplicableRule(
                rule_id="R-AI-26-11",
                article_ref="Art. 26(11)",
                article_num=26,
                title_fr="Art. 26(11) — Information des personnes physiques concernées par une décision haut risque",
                severity="applicable",
                condition_matched=f"Déployeur d'un système Annexe III prenant ou assistant des décisions sur des personnes ({dom_txt})",
                compliance_status="non_couvert",
                effective_date=dt_annex_iii,
                deliverable_fr="Notice d'information aux personnes physiques soumises au système IA",
                gap_note="Informer les personnes physiques qu'elles font l'objet de l'utilisation d'un système d'IA à haut risque (applicable à tous les déployeurs Annexe III).",
            ))
            if f.org_type == "public_authority":
                rules.append(ApplicableRule(
                    rule_id="R-AI-04B",
                    article_ref="Art. 26(8)",
                    article_num=26,
                    title_fr="Art. 26(8) & Art. 49(3) — Enregistrement dans la base UE (autorité publique)",
                    severity="applicable",
                    condition_matched=f"Autorité publique déployant un système à haut risque ({dom_txt})",
                    compliance_status="non_couvert",
                    effective_date=dt_annex_iii,
                    deliverable_fr="Fiche d'enregistrement dans la base de données de l'UE",
                    gap_note="Enregistrer le déploiement dans la base de données de l'UE (Art. 49(3)) avant mise en service.",
                ))
            if (f.org_type == "public_authority" and f.annex_iii_domain != "critical_infra") or f.annex_iii_domain == "credit_scoring":
                rules.append(ApplicableRule(
                    rule_id="R-AI-05",
                    article_ref="Art. 27",
                    article_num=27,
                    title_fr="Art. 27 — Analyse d'impact sur les droits fondamentaux (FRIA)",
                    severity="applicable",
                    condition_matched=f"Déployeur ({f.org_type}) sur système à haut risque ({dom_txt})",
                    compliance_status="non_couvert",
                    effective_date=dt_annex_iii,
                    deliverable_fr="Dossier FRIA (Art. 27) articulé avec l'AIPD RGPD (Art. 35)",
                    gap_note="Réaliser et documenter une FRIA avant la première mise en service (obligatoire pour organismes publics hors infra critique et pour tout déployeur en scoring crédit / assurance vie-santé).",
                ))

        # Fournisseur OU requalification Art. 25 (marque blanche / modification substantielle)
        if f.actor_role in ("provider", "unknown") or has_art25:
            if f.actor_role != "deployer":
                excluded_nums.update((26, 27))
                excluded_reasons.append("Art. 26–27 (Déployeur) écartés car les obligations relèvent du rôle Fournisseur.")
            rules.extend([
                ApplicableRule(
                    rule_id="R-AI-03A",
                    article_ref="Art. 9",
                    article_num=9,
                    title_fr="Art. 9 — Système continu de gestion des risques",
                    severity="applicable",
                    condition_matched=f"Fournisseur / Art. 25 sur domaine {dom_txt}",
                    compliance_status="non_couvert",
                    effective_date=dt_annex_iii,
                    deliverable_fr="Registre continu des risques IA & tests d'atténuation",
                    gap_note="Formaliser l'analyse des risques connus et prévisibles (biais, erreurs, cybersécurité) sur tout le cycle de vie.",
                ),
                ApplicableRule(
                    rule_id="R-AI-03B",
                    article_ref="Art. 10",
                    article_num=10,
                    title_fr="Art. 10 — Gouvernance et qualité des données",
                    severity="applicable",
                    condition_matched=f"Fournisseur / Art. 25 sur domaine {dom_txt}",
                    compliance_status="non_couvert",
                    effective_date=dt_annex_iii,
                    deliverable_fr="Rapport d'audit des jeux de données & mesure de biais",
                    gap_note="Vérifier la représentativité, l'absence de biais préjudiciables (notamment historiques) et la conformité RGPD des jeux d'entraînement/validation.",
                ),
                ApplicableRule(
                    rule_id="R-AI-03C",
                    article_ref="Art. 13",
                    article_num=13,
                    title_fr="Art. 13 — Transparence et notice d'utilisation",
                    severity="applicable",
                    condition_matched=f"Fournisseur / Art. 25 sur domaine {dom_txt}",
                    compliance_status="non_couvert",
                    effective_date=dt_annex_iii,
                    deliverable_fr="Notice d'utilisation déployeur (performances, limites, interprétation)",
                    gap_note="Fournir une notice claire aux déployeurs détaillant les performances, limites connues et modalités d'interprétation des scores.",
                ),
                ApplicableRule(
                    rule_id="R-AI-03D",
                    article_ref="Art. 14",
                    article_num=14,
                    title_fr="Art. 14 — Conception du contrôle humain",
                    severity="applicable",
                    condition_matched=f"Fournisseur / Art. 25 sur domaine {dom_txt}",
                    compliance_status="partiel" if f.human_oversight in ("full_before_action", "threshold_partial") else "non_couvert",
                    effective_date=dt_annex_iii,
                    deliverable_fr="Spécifications d'interface de supervision humaine & arrêt d'urgence",
                    gap_note="Intégrer des mécanismes permettant à l'opérateur humain de comprendre, contester ou interrompre une décision (anti-biais d'automatisation).",
                ),
                ApplicableRule(
                    rule_id="R-AI-03E",
                    article_ref="Art. 15",
                    article_num=15,
                    title_fr="Art. 15 — Exactitude, robustesse et cybersécurité",
                    severity="applicable",
                    condition_matched=f"Fournisseur / Art. 25 sur domaine {dom_txt}",
                    compliance_status="non_couvert",
                    effective_date=dt_annex_iii,
                    deliverable_fr="Rapports de tests adversariaux, robustesse et résilience cyber",
                    gap_note="Garantir la résilience contre les erreurs, manipulations adversariales et empoisonnements de données/modèles.",
                ),
                ApplicableRule(
                    rule_id="R-AI-03F",
                    article_ref="Art. 16",
                    article_num=16,
                    title_fr="Art. 16 & 17 — Obligations fournisseur, documentation Annexe IV & SMQ",
                    severity="applicable",
                    condition_matched=f"Fournisseur / Art. 25 sur domaine {dom_txt}",
                    compliance_status="non_couvert",
                    effective_date=dt_annex_iii,
                    deliverable_fr="Dossier technique Annexe IV + Déclaration UE de conformité + SMQ Art. 17",
                    gap_note="Tenir la documentation technique (Art. 11), la journalisation (Art. 12), l'évaluation de conformité et le système de gestion de la qualité (Art. 17).",
                ),
            ])
    elif f.annex_i_product_safety:
        # Annexe I — Composant de sécurité d'un produit réglementé (Machines, dispositifs médicaux, véhicules…)
        rules.append(ApplicableRule(
            rule_id="R-AI-06-1",
            article_ref="Art. 6(1)",
            article_num=6,
            title_fr="Art. 6(1) & Annexe I — Composant de sécurité d'un produit réglementé (haut risque)",
            severity="alerte_critique",
            condition_matched="Système embarqué assurant une fonction de sécurité physique / produit (machines, chariots/véhicules autonomes, médical)",
            compliance_status="non_couvert",
            effective_date=dt_annex_i,
            deliverable_fr="Évaluation de conformité sectorielle (Machines / MDR) intégrant les exigences AI Act",
            gap_note="Un système d'IA agissant comme composant de sécurité d'un produit soumis à marquage CE (Annexe I) relève en principe du régime haut risque (échéance 2 août 2028, report Omnibus 2026/1744).",
        ))
        if f.actor_role == "deployer":
            excluded_nums.update(range(8, 22))
            rules.append(ApplicableRule(
                rule_id="R-AI-26-A1",
                article_ref="Art. 26",
                article_num=26,
                title_fr="Art. 26 — Obligations du déployeur (système de sécurité produit Annexe I)",
                severity="applicable",
                condition_matched="Déployeur d'un système embarqué à fonction de sécurité (Annexe I)",
                compliance_status="non_couvert",
                effective_date=dt_annex_i,
                deliverable_fr="Notice fabricant appliquée + supervision humaine + journalisation ≥ 6 mois",
                gap_note="Respecter la notice d'utilisation du fabricant, assurer la surveillance opérationnelle et signaler tout dysfonctionnement de sûreté.",
            ))
        else:
            excluded_nums.update((26, 27))
            rules.extend([
                ApplicableRule(
                    rule_id="R-AI-09-A1",
                    article_ref="Art. 9",
                    article_num=9,
                    title_fr="Art. 9 — Gestion des risques sûreté & cybersécurité (Annexe I)",
                    severity="applicable",
                    condition_matched="Composant de sécurité produit (Annexe I)",
                    compliance_status="non_couvert",
                    effective_date=dt_annex_i,
                    deliverable_fr="Analyse de risques sûreté (safety) & cybersécurité intégrée au dossier CE",
                    gap_note="Couvrir à la fois les défaillances de sûreté physique (faux négatifs sur présence humaine) et la résistance aux attaques adversariales.",
                ),
                ApplicableRule(
                    rule_id="R-AI-15-A1",
                    article_ref="Art. 15",
                    article_num=15,
                    title_fr="Art. 15 — Exactitude, robustesse et cybersécurité embarquée",
                    severity="applicable",
                    condition_matched="Composant de sécurité produit (Annexe I)",
                    compliance_status="non_couvert",
                    effective_date=dt_annex_i,
                    deliverable_fr="Rapports de tests de robustesse capteurs & sécurité des poids embarqués",
                    gap_note="Garantir la résilience face aux perturbations physiques/optiques (évasion) et l'intégrité du modèle embarqué.",
                ),
            ])
    else:
        excluded_nums.update(range(8, 28))
        excluded_reasons.append("Art. 8–27 (Haut risque Annexe III) écartés : aucun cas d'usage de l'Annexe III (RH, crédit, biométrie, santé, infra critique) n'est présent.")

    # Dérogation conditionnelle Art. 6(3) si tâche préparatoire détectée dans un domaine Annexe III (exclue si profilage)
    if (
        f.annex_iii_domain != "none"
        and f.art6_3_preparatory_cue
        and "predictive_scoring" not in f.components
        and f.annex_iii_domain != "credit_scoring"
    ):
        rules.append(ApplicableRule(
            rule_id="R-AI-06-3",
            article_ref="Art. 6(3)",
            article_num=6,
            title_fr="Art. 6(3) & 6(4) — Dérogation potentielle au haut risque (tâche préparatoire)",
            severity="conditionnel",
            condition_matched=f"Dérogation défaisable (Pilotage:Exception) : {exc63_cond}",
            compliance_status="a_verifier",
            effective_date=dt_annex_iii,
            deliverable_fr="Auto-évaluation écrite Art. 6(4) + enregistrement base UE Art. 49(2)",
            gap_note="Si le système n'effectue qu'une tâche préparatoire sans profilage, documenter formellement la dérogation avant mise en service et l'enregistrer dans la base UE.",
        ))

    # 3b. Modèle GPAI entraîné from scratch (Art. 53 & Art. 55)
    if is_gpai_provider:
        rules.extend([
            ApplicableRule(
                rule_id="R-AI-53",
                article_ref="Art. 53",
                article_num=53,
                title_fr="Art. 53 — Obligations des fournisseurs de modèles GPAI",
                severity="applicable",
                condition_matched="Fournisseur entraînant un modèle d'IA à usage général mis sur le marché UE",
                compliance_status="non_couvert",
                effective_date=dt_gpai,
                deliverable_fr="Documentation Annexe XI + politique droit d'auteur + résumé d'entraînement",
                gap_note="Tenir la documentation technique (Annexe XI), fournir les infos aux intégrateurs aval, respecter la directive droit d'auteur et publier un résumé détaillé des données d'entraînement.",
            ),
            ApplicableRule(
                rule_id="R-AI-55",
                article_ref="Art. 55",
                article_num=55,
                title_fr="Art. 55 — Modèles GPAI à risque systémique (si seuil > 10²⁵ FLOPs)",
                severity="conditionnel",
                condition_matched="À vérifier selon la puissance de calcul d'entraînement ou désignation par la Commission",
                compliance_status="a_verifier",
                effective_date=dt_gpai,
                deliverable_fr="Rapport d'évaluation adversariale (red teaming) & notification incidents graves",
                gap_note="Si le modèle atteint le seuil de risque systémique : conduire des évaluations adversariales, atténuer les risques systémiques, notifier les incidents graves et renforcer la cybersécurité.",
            ),
        ])

    # 4. Art. 50(1) — Transparence interaction directe (uniquement si chatbot / échange direct)
    if "chatbot" in f.components or "external_emails" in f.untrusted_inputs or (
        f.public_facing == "customer_facing" and any(c in f.components for c in ("llm", "agent_autonomous", "media_generation"))
    ):
        rules.append(ApplicableRule(
            rule_id="R-AI-06",
            article_ref="Art. 50(1)",
            article_num=50,
            title_fr="Art. 50(1) — Transparence sur l'interaction avec une IA",
            severity="conditionnel",
            condition_matched="Interaction directe avec des personnes physiques",
            compliance_status="a_verifier",
            effective_date=dt_transparency,
            deliverable_fr="Mention claire d'interaction IA dans l'interface utilisateur",
            gap_note="Informer clairement les personnes physiques qu'elles interagissent avec un système d'IA, sauf si cela est évident au vu du contexte.",
        ))

    if "emotion_recognition_non_workplace" in f.secondary_signals:
        rules.append(ApplicableRule(
            rule_id="R-AI-50-3",
            article_ref="Art. 50(3)",
            article_num=50,
            title_fr="Art. 50(3) — Information des personnes (reconnaissance des émotions hors travail/éducation)",
            severity="applicable",
            condition_matched="Système de reconnaissance des émotions hors lieu de travail/éducation (non interdit par Art. 5(1)(f), mais soumis à transparence)",
            compliance_status="non_couvert",
            effective_date=dt_transparency,
            deliverable_fr="Affichage et notice d'information claire des personnes exposées + base légale RGPD",
            gap_note="Informer clairement les personnes physiques qu'elles sont exposées à un système de reconnaissance des émotions et traiter les données conformément au RGPD.",
        ))

    if f.generates_synthetic_media:
        rules.append(ApplicableRule(
            rule_id="R-AI-07",
            article_ref="Art. 50(2)",
            article_num=50,
            title_fr="Art. 50(2) & 50(4) — Marquage des contenus synthétiques et deepfakes",
            severity="applicable",
            condition_matched="Génération de contenus audio, image, vidéo synthétique ou deepfake détectée",
            compliance_status="non_couvert",
            effective_date=dt_transparency,
            deliverable_fr="Filigrane lisible par machine (C2PA / watermark) + mention deepfake",
            gap_note="Intégrer un marquage lisible par machine sur les sorties synthétiques (Art. 50(2)) et signaler explicitement les contenus manipulés / deepfakes (Art. 50(4)).",
        ))

    # 5. Synthèse de qualification indicative (R7 : jamais de verdict juridique définitif)
    if f.prohibited_cues != "none":
        q_code = "prohibited"
        q_label = "Alerte pratique potentiellement interdite (Art. 5 — revue juridique bloquante)"
        posture = "Blocage réglementaire potentiel : vérifiez l'applicabilité de l'Art. 5 avec votre direction juridique avant tout déploiement."
    elif f.annex_iii_domain != "none":
        q_code = "high_risk_annex_iii"
        if has_art25:
            q_label = "Haut risque Annexe III + Alerte requalification Fournisseur (Art. 25 — à qualifier)"
            posture = (
                "Exposition réglementaire majeure : l'usage relève de l'Annexe III ET un indice de requalification Art. 25 "
                "(marque blanche ou modification substantielle) peut vous soumettre aux obligations Fournisseur (Art. 9–17). "
                "Vérifier aussi si une dérogation Art. 6(3) (tâche préparatoire hors profilage) est documentable."
            )
        elif f.actor_role == "importer":
            q_label = "Importateur de système potentiellement à haut risque (Annexe III — Art. 23)"
            posture = "Obligations spécifiques Importateur (Art. 23) et vérification du mandataire UE (Art. 22) avant mise sur le marché."
        else:
            q_label = "Système potentiellement à haut risque (Annexe III — à qualifier juridiquement)"
            posture = (
                "Exposition réglementaire élevée (Annexe III, échéance 2 déc. 2027 — report Omnibus 2026/1744) : des obligations structurantes "
                f"({'Art. 26–27 Déployeur' if f.actor_role == 'deployer' else 'Art. 9–17 Fournisseur'}) sont à anticiper. "
                "Vérifier avec votre DPO si la dérogation Art. 6(3) s'applique (tâche étroite, hors profilage)."
            )
    elif f.annex_i_product_safety:
        q_code = "high_risk_annex_i"
        q_label = "Composant de sécurité produit potentiellement à haut risque (Annexe I — échéance 2 août 2028)"
        posture = (
            "L'IA assure une fonction de sécurité physique sur un équipement/produit réglementé (Annexe I : machines, chariots/véhicules autonomes, médical) : "
            "articuler les exigences AI Act (Art. 6(1), Art. 9, Art. 15 / Art. 26) avec le marquage CE sectoriel."
        )
    elif is_gpai_provider:
        q_code = "gpai"
        q_label = "Modèle d'IA à usage général (GPAI — Art. 53 & Art. 55)"
        posture = "Obligations spécifiques aux fournisseurs de modèles GPAI en vigueur depuis août 2025 (documentation Annexe XI, droit d'auteur, red teaming si risque systémique)."
    elif any(r.article_num == 50 for r in rules):
        q_code = "limited_transparency"
        q_label = "Hors haut risque a priori — obligations générales & transparence (Art. 4 & Art. 50)"
        posture = "Pas de critère Annexe III détecté : l'enjeu prioritaire est la sécurisation cyber de votre architecture, complétée par la maîtrise IA (Art. 4) et la transparence (Art. 50)."
    else:
        q_code = "minimal"
        q_label = "Risque réglementaire limité a priori (hors Annexe III — Art. 4 applicable)"
        posture = "Cadre réglementaire AI Act léger (Art. 4 maîtrise IA) : concentrez l'effort sur la sécurisation cyber opérationnelle."

    return q_code, q_label, posture, rules, excluded_reasons, excluded_nums, excluded_refs


def _evaluate_threats(f: SystemFactSheet) -> tuple[list[ProvenThreat], list[str], bool]:
    """Moteur de menaces combinatoires contextualisées + détection d'angles morts sur les contrôles existants."""
    threats: list[ProvenThreat] = []
    blind_spots: list[str] = []

    if f.query_intent == "regulatory_lookup":
        return threats, blind_spots, False

    if f.query_intent == "defend_against_ai_attack":
        threats.append(ProvenThreat(
            threat_id="T-08",
            title_fr="Attaques externes assistées par IA : spearphishing LLM et usurpation vocale / deepfake",
            surface="Identités, Messagerie & Ingénierie sociale",
            severity="critique",
            entry_point_fr="Email ciblé généré par LLM ou appel téléphonique / visio à voix clonée imitant un dirigeant",
            impact_fr="Virement frauduleux (fraude au président), vol d'identifiants ou compromission d'un compte privilégié",
            trigger_logic="Menace adversariale externe ciblant les collaborateurs ou la direction financière par ingénierie sociale générative.",
            framework_codes=["AML.T0052", "AML.T0052.000", "AML.CS0034"],
        ))
        return threats, blind_spots, True

    if f.query_intent == "shadow_ai_governance":
        threats.append(ProvenThreat(
            threat_id="T-09",
            title_fr="Shadow AI : fuite de contrats, code source et PII vers des services IA publics",
            surface="Postes de travail, Proxy & Données sensibles",
            severity="critique",
            entry_point_fr="Copier-coller de documents internes ou de code par un collaborateur dans un LLM grand public",
            impact_fr="Exposition irréversible de secrets d'affaires, propriété intellectuelle ou données clients hors périmètre contractuel",
            trigger_logic="Saisie non encadrée de données internes sensibles dans des services IA publics sans gouvernance ni DLP.",
            framework_codes=["LLM02", "AML.T0057", "ID.AM-08"],
        ))
        return threats, blind_spots, True

    has_write = any(c in f.action_capabilities for c in ("write_erp_api", "financial_transactions", "code_execution", "edr_containment"))
    is_read_only = "read_only" in f.action_capabilities and not has_write
    has_mcp_or_agent = any(c in f.components for c in ("agent_autonomous", "mcp_tools", "multi_agent"))
    has_agent_tools = has_mcp_or_agent or has_write
    has_untrusted = bool(f.untrusted_inputs) or "chatbot" in f.components
    exclude_training = f.actor_role == "deployer" and f.model_origin in ("third_party_api", "unknown")

    # Angles morts sur les contrôles existants (Gap awareness)
    if (
        "sso_auth" in f.existing_controls
        and "rag_vector_db" in f.components
        and "rag_acl" not in f.existing_controls
        and ("no_rag_acl" in f.missing_controls or bool(f.sensitive_data))
    ):
        blind_spots.append(
            "Angle mort détecté sur votre contrôle existant (SSO) : le SSO authentifie qui accède à l'application, "
            "mais ne filtre pas les documents récupérés dans l'index vectoriel (RAG) — un utilisateur peu habilité peut exfiltrer des contrats ou données confidentielles."
        )
    if "waf_gateway" in f.existing_controls and any(c in f.components for c in ("llm", "chatbot", "agent_autonomous", "rag_vector_db")):
        blind_spots.append(
            "Angle mort détecté sur votre contrôle existant (WAF / API Gateway) : un WAF classique filtre les signatures HTTP/SQL/XSS "
            "mais laisse passer les injections de prompt en langage naturel."
        )

    # T-01 : Trifecta Agentique (libellé adapté au vrai contexte : MCP/API vs EDR/SOC)
    if has_agent_tools and (has_untrusted or has_write) and not ("siem_soc" in f.components and not has_mcp_or_agent):
        ent_lbl = "emails clients entrants" if "external_emails" in f.untrusted_inputs else "entrées utilisateur ou documents externes"
        tool_lbl = "serveur MCP / API ERP" if ("mcp_tools" in f.components or "write_erp_api" in f.action_capabilities or "financial_transactions" in f.action_capabilities) else "outils et APIs connectés"
        threats.append(ProvenThreat(
            threat_id="T-01",
            title_fr=f"Injection indirecte & détournement d'actions ({tool_lbl})",
            surface=f"Agents & {tool_lbl}",
            severity="critique",
            entry_point_fr=f"Instructions malveillantes dissimulées dans les {ent_lbl}",
            impact_fr=f"Détournement de l'objectif de l'agent conduisant à des appels non autorisés sur le {tool_lbl}",
            trigger_logic=f"Combinaison détectée : entrées non fiables ({', '.join(f.untrusted_inputs) or 'prompts'}) + capacité d'action ({', '.join(f.action_capabilities) or 'agent/outils'}).",
            framework_codes=["ASI01", "ASI02", "LLM01", "AML.T0051.001"],
        ))

    # T-02 : Abus de privilèges & Angle mort du contrôle humain partiel
    if has_write and f.human_oversight != "full_before_action":
        bs_note = None
        if f.human_oversight == "threshold_partial":
            detail = f.oversight_detail or "validation sur seuil"
            bs_note = (
                f"Angle mort détecté sur votre contrôle existant (« {detail} ») : "
                "il protège les opérations au-dessus du seuil, mais ne bloque ni les opérations fractionnées sous le seuil (smurfing), "
                "ni les modifications non financières (ex. changement de RIB, droits), ni l'exfiltration de données."
            )
            blind_spots.append(bs_note)
        elif f.human_oversight in ("none", "unknown", "monitoring_only"):
            bs_note = "Aucune validation humaine bloquante n'est précisée avant l'exécution d'actions en écriture ou de confinement."
            blind_spots.append(bs_note)

        is_soc_edr = "edr_containment" in f.action_capabilities and not ("financial_transactions" in f.action_capabilities or "write_erp_api" in f.action_capabilities)
        threats.append(ProvenThreat(
            threat_id="T-02",
            title_fr=(
                "Confinement EDR abusif / déni de service par privilèges excessifs"
                if is_soc_edr
                else "Abus d'identité, privilèges excessifs et contournement du seuil humain"
            ),
            surface="Détection SOC & Confinement EDR" if is_soc_edr else "Agents, Identités & APIs",
            severity="critique",
            entry_point_fr="Déclenchement d'une action privilégiée avec un compte de service trop large ou sous le seuil de contrôle",
            impact_fr=(
                "Isolation intempestive de serveurs critiques (contrôleur de domaine, production) provoquant un arrêt de service"
                if is_soc_edr
                else "Exécution d'actions critiques sans blocage (virements fractionnés, modification de bénéficiaire ou de droits)"
            ),
            trigger_logic=f"Actions en écriture ({', '.join(f.action_capabilities)}) avec supervision humaine = {f.human_oversight}.",
            blind_spot_note=bs_note,
            framework_codes=["ASI03", "LLM06"],
        ))

    # T-03 : Fuite / Exfiltration de données sensibles (libellé adapté : RAG vs LLM sans RAG)
    has_internal_sensitive = any(d in f.sensitive_data for d in ("internal_contracts", "hr_data", "financial_data"))
    has_pii_data = "personal_data_pii" in f.sensitive_data
    has_rag = "rag_vector_db" in f.components
    has_text_gen = any(c in f.components for c in ("rag_vector_db", "llm", "chatbot", "agent_autonomous", "multi_agent"))
    trigger_data_leak = (
        (has_rag and (has_internal_sensitive or has_pii_data or "no_rag_acl" in f.missing_controls))
        or (has_text_gen and has_internal_sensitive)
        or (has_text_gen and has_pii_data and not f.generates_synthetic_media and "siem_soc" not in f.components)
    )
    if trigger_data_leak and not ("rag_acl" in f.existing_controls and is_read_only):
        sev_t3: Literal["critique", "elevee", "moyenne"] = (
            "moyenne" if "rag_acl" in f.existing_controls
            else ("elevee" if is_read_only else "critique")
        )
        threats.append(ProvenThreat(
            threat_id="T-03",
            title_fr=(
                "Exfiltration de données sensibles & cloisonnement RAG insuffisant"
                if (has_rag and "rag_acl" not in f.existing_controls)
                else "Fuite de données sensibles via les prompts ou sorties du modèle"
            ),
            surface="Données, RAG & Confidentialité" if has_rag else "Données & Confidentialité",
            severity=sev_t3,
            entry_point_fr=(
                "Requête utilisateur ou prompt injecté interrogeant l'index vectoriel sans filtrage par habilitation"
                if (has_rag and "rag_acl" not in f.existing_controls)
                else "Extraction par prompt malveillant ou exposition accidentelle de données sensibles en contexte"
            ),
            impact_fr="Divulgation de contrats confidentiels, données personnelles (PII) ou informations financières hors périmètre autorisé",
            trigger_logic=f"Accès à des données sensibles ({', '.join(f.sensitive_data) or 'base documentaire'}) via un composant génératif.",
            blind_spot_note=blind_spots[0] if ("sso_auth" in f.existing_controls and has_rag and "rag_acl" not in f.existing_controls and blind_spots) else None,
            framework_codes=["LLM02", "LLM08", "AML.T0057"] if has_rag else ["LLM02", "AML.T0057"],
        ))

    # T-05 : Empoisonnement de logs SIEM, évasion & DoS triage SOC
    if "siem_soc" in f.components or "siem_alerts" in f.untrusted_inputs or "edr_containment" in f.action_capabilities:
        threats.append(ProvenThreat(
            threat_id="T-05",
            title_fr="Empoisonnement d'alertes SIEM (injection via logs), faux négatifs et saturation du triage IA",
            surface="Détection SOC, SIEM & EDR",
            severity="critique",
            entry_point_fr="Champ de log contrôlé par l'attaquant (User-Agent, nom d'hôte, DNS) ou rafale massive d'alertes leurres",
            impact_fr="Masquage d'une intrusion réelle (faux négatif), saturation GPU du LLM de triage (LLM10) ou faux playbook EDR",
            trigger_logic="Un attaquant peut injecter des instructions dans les logs collectés par le SIEM ou noyer le LLM local sous un volume d'alertes.",
            framework_codes=["LLM01", "AML.T0043", "AML.T0018", "LLM10"],
        ))

    # T-12 : Pipeline MLOps / Registre de modèles / Artefacts (Pickle, HuggingFace, CI/CD)
    if "mlops_pipeline" in f.components or (f.model_origin == "open_weights_self_hosted" and not has_mcp_or_agent):
        threats.append(ProvenThreat(
            threat_id="T-12",
            title_fr="Compromission de la chaîne d'approvisionnement ML : poids piégés, empoisonnement & pipeline CI/CD",
            surface="Pipeline MLOps, Poids & Infrastructure",
            severity="critique" if "mlops_pipeline" in f.components else "elevee",
            entry_point_fr="Téléchargement d'un modèle open-weights altéré (format pickle/backdoor) ou injection dans le dataset / registre MLOps",
            impact_fr="Exécution de code arbitraire au chargement du modèle ou porte dérobée (backdoor) silencieuse en production",
            trigger_logic="Exposition du pipeline d'entraînement, du registre de modèles ou des artefacts open-weights auto-hébergés.",
            framework_codes=["AML.T0010", "AML.T0020", "LLM03", "LLM04"],
        ))

    # T-13 : API d'inférence publique / Extraction de modèle / Inférence d'appartenance / DoS
    if "inference_api" in f.components:
        threats.append(ProvenThreat(
            threat_id="T-13",
            title_fr="Vol de modèle (extraction), inférence d'appartenance (PII) et saturation de l'API d'inférence",
            surface="API d'Inférence & Exposition externe",
            severity="critique",
            entry_point_fr="Requêtes API répétées et ciblées exploitant les scores de confiance ou l'absence de quotas",
            impact_fr="Reconstruction clandestine du modèle propriétaire, fuite de présence d'individus dans les données d'entraînement ou coût/DoS GPU",
            trigger_logic="Exposition d'un endpoint d'inférence / scoring sans limitation fine ni masquage des probabilités.",
            framework_codes=["AML.T0024.000", "AML.T0024.002", "LLM10"],
        ))

    # T-14 : Edge AI / IA embarquée / Capteurs & IoT
    if "edge_iot" in f.components:
        threats.append(ProvenThreat(
            threat_id="T-14",
            title_fr="Attaque d'évasion sur capteurs et extraction locale des poids embarqués (Edge / IoT)",
            surface="Équipements Edge, Capteurs & Modèle embarqué",
            severity="critique",
            entry_point_fr="Manipulation physique/optique du capteur (patch adversarial) ou accès physique à l'appareil embarqué",
            impact_fr="Erreur de détection/décision en temps réel (sûreté physique) ou copie complète du modèle embarqué",
            trigger_logic="Déploiement de modèle sur terminal Edge / capteur exposé physiquement ou à un environnement non contrôlé.",
            framework_codes=["AML.T0015", "AML.T0044", "AML.T0035"],
        ))

    # T-15 : Multi-agents & Mémoire persistante
    if "multi_agent" in f.components:
        threats.append(ProvenThreat(
            threat_id="T-15",
            title_fr="Empoisonnement de la mémoire persistante et propagation malveillante inter-agents",
            surface="Orchestration Multi-Agents & Mémoire",
            severity="critique",
            entry_point_fr="Instruction malveillante enregistrée dans la mémoire partagée ou relayée d'un agent faiblement privilégié vers un agent critique",
            impact_fr="Persistance de l'attaque sur les sessions futures et escalade de privilèges en cascade entre agents",
            trigger_logic="Architecture multi-agents ou mémoire persistante sans cloisonnement ni vérification mutuelle.",
            framework_codes=["ASI06", "ASI07", "AML.T0080"],
        ))

    # T-04 : Biais préjudiciables, discrimination & confabulation (Annexe III : RH, crédit, santé)
    if f.annex_iii_domain != "none" or "automated_decision" in f.action_capabilities or "predictive_scoring" in f.components:
        threats.append(ProvenThreat(
            threat_id="T-04",
            title_fr="Biais discriminatoires, erreurs de scoring et atteinte à la vie privée",
            surface="Modèle, Décision & Supervision humaine",
            severity="critique",
            entry_point_fr="Données historiques biaisées ou sur-confiance humaine dans un score automatisé",
            impact_fr="Décision injustifiée ou discriminatoire (refus de crédit, tri CV, erreur médicale) exposant à des sanctions légales",
            trigger_logic=f"Usage décisionnel sensible détecté (domaine = {f.annex_iii_domain}).",
            framework_codes=["Harmful Bias", "Data Privacy", "Confabulation"],
        ))

    # T-09b : Cas hybride (défense contre attaque IA externe + déploiement d'un outil interne)
    if "external_ai_attack_defense" in f.secondary_signals:
        threats.append(ProvenThreat(
            threat_id="T-09B",
            title_fr="Attaques externes assistées par IA (phishing LLM / usurpation) combinées à l'exposition du chatbot interne",
            surface="Messagerie, Identités & Ingénierie sociale IA",
            severity="critique",
            entry_point_fr="Campagne de spearphishing ou deepfake visant les collaborateurs, puis transfert d'emails piégés dans le chatbot interne",
            impact_fr="Compromission de comptes, fraude financière ou injection indirecte dans le chatbot de signalement",
            trigger_logic="Double exposition : attaques IA externes en cours et déploiement d'un chatbot interne traitant des messages suspects.",
            framework_codes=["AML.T0052", "AML.T0051.001", "LLM01"],
        ))

    # T-10 : Contenus synthétiques / deepfakes non marqués
    if f.generates_synthetic_media:
        threats.append(ProvenThreat(
            threat_id="T-10",
            title_fr="Contenus synthétiques / deepfakes non marqués : usurpation et tromperie",
            surface="Génération média & Transparence",
            severity="elevee",
            entry_point_fr="Diffusion de médias audio/vidéo synthétiques sans filigrane ni mention explicite",
            impact_fr="Atteinte à la réputation, détournement frauduleux et non-conformité Art. 50(2)/50(4)",
            trigger_logic="Production de vidéos, voix ou médias synthétiques exposés à des clients ou au public.",
            framework_codes=["AML.CS0034", "LLM09"],
        ))

    # T-11 : Risques d'entraînement GPAI
    if f.actor_role == "provider" and f.model_origin == "trained_from_scratch" and "llm" in f.components:
        threats.append(ProvenThreat(
            threat_id="T-11",
            title_fr="Empoisonnement du corpus d'entraînement, extraction de modèle et contournement d'alignement",
            surface="Entraînement & Sécurité modèle GPAI",
            severity="critique",
            entry_point_fr="Sources web contaminées lors du pré-entraînement ou requêtes adversariales post-déploiement",
            impact_fr="Comportements dangereux, vulnérabilités systémiques et non-conformité Art. 53/55",
            trigger_logic="Entraînement d'un modèle de fondation / GPAI mis sur le marché.",
            framework_codes=["AML.T0020", "LLM04", "LLM01"],
        ))

    # T-09 secondaire : Shadow AI détecté en parallèle d'un projet IA (multi-sujets !)
    if "shadow_ai" in f.secondary_signals:
        threats.append(ProvenThreat(
            threat_id="T-09",
            title_fr="Shadow AI en parallèle : fuite de code et données vers des outils IA publics non encadrés",
            surface="Postes de travail & Usages tiers",
            severity="elevee",
            entry_point_fr="Collaborateurs utilisant des outils IA grand public (Copilot/ChatGPT) hors cadre contractuel",
            impact_fr="Fuite continue de code source, prompts métier ou contrats en parallèle du projet officiel",
            trigger_logic="Usage non encadré d'outils IA tiers détecté simultanément au projet décrit.",
            framework_codes=["LLM02", "AML.T0057", "ID.AM-08"],
        ))

    # T-06 : Chaîne d'approvisionnement MCP / API tiers (uniquement si pertinent et non déjà couvert par T-12)
    if ("mcp_tools" in f.components or "third_party_saas" in f.components or f.model_origin == "third_party_api") and not f.generates_synthetic_media:
        sup_lbl = "serveur MCP et dépendances outils" if "mcp_tools" in f.components else "fournisseur IA / SaaS tiers"
        threats.append(ProvenThreat(
            threat_id="T-06",
            title_fr=f"Dépendance et compromission de la chaîne d'approvisionnement ({sup_lbl})",
            surface="Accès, Identités & Supply Chain",
            severity="moyenne" if is_read_only else "elevee",
            entry_point_fr=f"Mise à jour non contrôlée, fuite côté {sup_lbl} ou détournement d'un connecteur tiers",
            impact_fr="Réutilisation non autorisée de vos données, rupture de service ou compromission indirecte",
            trigger_logic=f"Dépendance opérationnelle détectée vis-à-vis d'un {sup_lbl}.",
            framework_codes=["ASI04", "LLM03"] if "mcp_tools" in f.components else ["LLM03"],
        ))

    # T-07 : Cas général LLM/Chatbot uniquement si aucune menace plus spécifique
    if not threats and any(c in f.components for c in ("llm", "chatbot")):
        threats.append(ProvenThreat(
            threat_id="T-07",
            title_fr="Injection de prompt, contournement des consignes et hallucinations en sortie",
            surface="Entrées utilisateur & Prompts",
            severity="elevee",
            entry_point_fr="Saisie utilisateur contenant des consignes contradictoires visant à contourner le prompt système",
            impact_fr="Réponses non fiables, divulgation du prompt système ou exécution d'instructions non prévues",
            trigger_logic="Usage conversationnel d'un LLM exposé aux entrées utilisateur.",
            framework_codes=["LLM01", "LLM05", "LLM09"],
        ))

    return threats, blind_spots, exclude_training


def _derive_actions(f: SystemFactSheet, rules: list[ApplicableRule], threats: list[ProvenThreat]) -> list[RecommendedAction]:
    """Construit les actions prioritaires contextualisées (séparant interne, contrat fournisseur et gouvernance)."""
    actions: list[RecommendedAction] = []
    threat_ids = {t.threat_id for t in threats}

    def _add(
        title: str,
        rationale: str,
        prio: Literal["P0", "P1", "P2"],
        owner: str,
        sources: list[str],
        t_ids: list[str],
        status: Literal["non_couvert", "partiel"] = "non_couvert",
        scope: Literal["interne", "fournisseur_contrat", "gouvernance"] = "interne",
    ) -> None:
        code = chr(ord("A") + len(actions))
        actions.append(RecommendedAction(
            code=code,
            title_fr=title,
            rationale_fr=rationale,
            priority=prio,
            owner=owner,
            scope=scope,
            status=status,
            sources_cited=sources,
            linked_threat_ids=t_ids,
        ))

    # Branche 1 : Question réglementaire pure
    if f.query_intent == "regulatory_lookup":
        _add(
            "Cartographier vos systèmes IA selon les échéances 2025–2028 (Art. 113 + Omnibus 2026/1744)",
            "Recenser les cas d'usage soumis dès fév. 2025 (Art. 4 & 5), août 2025 (GPAI), août 2026 (Art. 50), déc. 2027 (Annexe III) et août 2028 (Annexe I).",
            "P0", "DPO / Gouvernance IA", ["AI Act Art. 113(3)", "AI Act Art. 4"], [], scope="gouvernance",
        )
        _add(
            "Écarter toute pratique Art. 5 exposée au plafond maximal de sanction (35 M€ / 7 %)",
            "Sécuriser en priorité les cas d'usage exposés à l'Art. 99(3) et documenter la qualification juridique des systèmes critiques.",
            "P0", "DPO / Juridique", ["AI Act Art. 99(3)", "AI Act Art. 101(1)"], [], scope="gouvernance",
        )
        return actions

    # Branche 2 : Défense contre attaques externes assistées par IA
    if f.query_intent == "defend_against_ai_attack":
        _add(
            "Imposer une double validation hors-bande pour tout virement, changement de RIB ou ordre urgent",
            "Contre-rappel obligatoire sur numéro enregistré ou workflow ERP signé : neutralise les deepfakes vocaux et la fraude au président.",
            "P0", "RSSI / Direction Financière", ["MITRE ATLAS AML.CS0034", "MITRE ATLAS AML.T0052"], ["T-08"],
        )
        _add(
            "Durcir le filtrage anti-phishing entrant, DMARC/DKIM strict et la détection d'anomalies messagerie",
            "Réduire l'exposition aux campagnes de spearphishing générées par LLM et alerter rapidement le SOC.",
            "P0", "RSSI / SecOps", ["MITRE D3FEND D3-ITF", "MITRE D3FEND D3-NTA", "NIST 800-53 SI-4"], ["T-08"],
        )
        _add(
            "Sensibiliser la direction financière et les équipes aux scénarios de deepfake vocal et phishing IA",
            "Organiser des exercices réalistes sur l'usurpation de voix/vidéo et définir un canal de vérification d'urgence.",
            "P1", "RSSI / RH", ["MITRE ATLAS AML.T0052.000", "NIST CSF 2.0 PR.AT"], ["T-08"], scope="gouvernance",
        )
        return actions

    # Branche 3 : Gouvernance Shadow AI pure
    if f.query_intent == "shadow_ai_governance":
        _add(
            "Filtrer les flux vers les LLM publics (proxy / CASB / DLP) pour bloquer contrats, code source et PII",
            "Empêcher techniquement l'envoi de secrets d'affaires et de données clients vers des comptes IA grand public.",
            "P0", "RSSI / Infra", ["OWASP LLM02", "MITRE D3FEND D3-NTA", "NIST 800-53 SC-7"], ["T-09"],
        )
        _add(
            "Offrir une alternative IA d'entreprise cloisonnée et tenir un registre des services IA autorisés",
            "Répondre au besoin métier avec un tenant entreprise sans ré-entraînement sur vos données pour résorber le Shadow AI.",
            "P0", "DSI / Dev IA", ["NIST CSF 2.0 ID.AM-08", "MITRE ATLAS AML.M0021", "ISO/IEC 42001"], ["T-09"],
        )
        _add(
            "Diffuser une charte d'usage IA et former les collaborateurs aux données interdites (Art. 4)",
            "Clarifier immédiatement ce qui peut ou non être saisi dans un outil génératif et tracer la sensibilisation.",
            "P1", "DPO / Gouvernance IA", ["AI Act Art. 4", "OWASP LLM02"], ["T-09"], scope="gouvernance",
        )
        return actions

    # Branche 4 : Système IA (contextualisé aux vrais composants détectés)
    if f.prohibited_cues != "none":
        _add(
            "Suspendre la mise en production et statuer juridiquement sur l'interdiction Art. 5",
            "Des indices de pratique potentiellement interdite par l'AI Act sont présents ; un arbitrage juridique formel est préalable.",
            "P0", "DPO / Juridique", ["AI Act Art. 5"], [], scope="gouvernance",
        )

    if f.art25_requalification_cues and (f.annex_iii_domain != "none" or f.annex_i_product_safety):
        _add(
            "Arbitrer la requalification Fournisseur (Art. 25) et sécuriser la répartition contractuelle avec l'éditeur",
            "Clarifier si la marque blanche ou le fine-tuning vous transfère les obligations Art. 9–17 et exiger la documentation technique de l'éditeur d'origine.",
            "P0", "DPO / Juridique & Achats", ["AI Act Art. 25", "AI Act Art. 13"], ["T-04", "T-06"], scope="fournisseur_contrat",
        )

    # Agents / MCP / Écriture (uniquement quand MCP/agent/API hors SOC pur)
    if "T-01" in threat_ids or ("T-02" in threat_ids and "T-05" not in threat_ids):
        status_mcp: Literal["non_couvert", "partiel"] = "partiel" if f.human_oversight == "threshold_partial" else "non_couvert"
        target_lbl = "le serveur MCP et les APIs ERP" if ("mcp_tools" in f.components or "write_erp_api" in f.action_capabilities or "financial_transactions" in f.action_capabilities) else "les outils et APIs connectés"
        input_lbl = "emails clients entrants" if "external_emails" in f.untrusted_inputs else "entrées externes non fiables"
        _add(
            f"Appliquer le moindre privilège strict et une liste blanche d'actions sur {target_lbl}",
            "Séparer les comptes lecture/écriture, bloquer toute opération sensible non autorisée (changement de RIB, droits, opérations fractionnées sous seuil) et verrouiller les schémas d'appels.",
            "P0", "Dev IA / Architecte", ["OWASP ASI02", "OWASP ASI03", "MITRE ATLAS AML.M0028"], ["T-01", "T-02"], status_mcp,
        )
        _add(
            f"Isoler les {input_lbl} des instructions système et filtrer entrées/sorties",
            "Empêcher qu'un contenu externe piégé ne détourne l'agent ; exécuter des tests d'injection indirecte avant chaque mise en production.",
            "P0", "Dev IA / Architecte", ["OWASP LLM01", "OWASP ASI01", "MITRE ATLAS AML.M0033"], ["T-01"],
        )

    # SOC / SIEM / EDR
    if "T-05" in threat_ids:
        _add(
            "Maintenir une validation humaine avant confinement EDR, liste d'exclusion d'actifs critiques et télémétrie hors LLM",
            "Exclure contrôleurs de domaine/hyperviseurs de tout confinement auto, doubler par des détections déterministes D3FEND / NIST 800-53 et plafonner le débit GPU (anti-DoS LLM10).",
            "P0", "RSSI / SecOps", ["MITRE D3FEND D3-NTA", "MITRE D3FEND D3-OSM", "NIST 800-53 SI-4", "OWASP LLM10:2026"], ["T-05", "T-02"],
        )

    # Multi-agents & mémoire
    if "T-15" in threat_ids:
        _add(
            "Cloisonner la mémoire persistante par session/utilisateur et authentifier les échanges inter-agents",
            "Appliquer une durée d'expiration, une validation de schéma entre agents et un principe de moindre privilège par agent spécialisé.",
            "P0", "Dev IA / Architecte", ["OWASP ASI06", "OWASP ASI07", "MITRE ATLAS AML.M0031"], ["T-15"],
        )

    # MLOps / Modèles open-weights
    if "T-12" in threat_ids:
        _add(
            "Exiger des poids signés (safetensors, zéro pickle) et durcir le pipeline MLOps / registre de modèles",
            "Vérifier l'empreinte cryptographique des modèles open-weights, scanner les artefacts en CI/CD et cloisonner l'accès aux jeux d'entraînement.",
            "P0", "MLOps / Dev IA & SecOps", ["MITRE ATLAS AML.T0010", "OWASP LLM03:2026", "OWASP LLM04:2026", "NIST 800-53 SI-7"], ["T-12"],
        )

    # API d'inférence publique
    if "T-13" in threat_ids:
        _add(
            "Protéger l'API d'inférence : rate-limiting, masquage des probabilités/logits et détection d'extraction",
            "Limiter les requêtes par clé/client, arrondir ou masquer les scores bruts et alerter sur les rafales systématiques d'extraction de modèle.",
            "P0", "Dev IA / Infra", ["MITRE ATLAS AML.T0024.000", "OWASP LLM10:2026", "NIST 800-53 SC-7"], ["T-13"],
        )

    # Edge / IoT
    if "T-14" in threat_ids:
        _add(
            "Chiffrer/signer les poids embarqués et ajouter une détection d'anomalies sur les entrées capteurs",
            "Empêcher l'extraction physique du modèle sur l'équipement Edge et durcir la résilience contre les perturbations adversariales.",
            "P0", "Architecte Embarqué / SecOps", ["MITRE ATLAS AML.T0015", "MITRE ATLAS AML.T0044", "NIST 800-53 SI-7"], ["T-14"],
        )

    # Données sensibles / RAG (contextualisé : RAG vs sans RAG, et tient compte d'un ACL déjà en place)
    if "T-03" in threat_ids:
        has_rag = "rag_vector_db" in f.components
        acl_done = "rag_acl" in f.existing_controls
        _add(
            (
                "Cloisonner les droits d'accès (ACL) par utilisateur dans l'index vectoriel RAG et filtrer les sorties sensibles"
                if (has_rag and not acl_done)
                else "Filtrer les données sensibles (PII / secrets) en entrée et sortie du modèle (DLP / masquage)"
            ),
            (
                "Propager les habilitations métier jusqu'aux chunks vectoriels (le SSO seul ne suffit pas) et bloquer l'exfiltration de contrats ou PII."
                if (has_rag and not acl_done)
                else "Empêcher la fuite de données confidentielles via les prompts ou les réponses générées."
            ),
            "P1" if acl_done else ("P0" if ("T-01" in threat_ids or "no_rag_acl" in f.missing_controls) else "P1"),
            "Data / Dev IA",
            ["OWASP LLM02", "OWASP LLM08", "MITRE ATLAS AML.M0022"] if has_rag else ["OWASP LLM02", "MITRE ATLAS AML.M0022"],
            ["T-03"],
            status="partiel" if acl_done else "non_couvert",
        )

    # Shadow AI en parallèle d'un projet
    if "T-09" in threat_ids:
        _add(
            "Encadrer en parallèle le Shadow AI (filtrage proxy/DLP + alternative entreprise autorisée)",
            "Bloquer le copier-coller de code et contrats vers les LLM grand public tout en proposant un environnement IA interne maîtrisé.",
            "P0", "RSSI / DSI", ["OWASP LLM02", "NIST CSF 2.0 ID.AM-08", "AI Act Art. 4"], ["T-09"],
        )

    # Exigences contractuelles fournisseur tiers (séparation explicite DSI / Achats)
    if "third_party_saas" in f.components or "non_eu_vendor" in f.secondary_signals:
        _add(
            "Exiger contractuellement du fournisseur IA : non-réentraînement, localisation UE, AI-BOM et notice Art. 13",
            "Sécuriser la chaîne de responsabilité tiers (SLA incident, journalisation exportable, réversibilité et encadrement des transferts hors UE).",
            "P1", "DSI / Achats & DPO", ["OWASP LLM03:2026", "AI Act Art. 13", "ISO/IEC 42001"], ["T-06"], scope="fournisseur_contrat",
        )

    # Annexe III (RH / Crédit / Haut risque)
    if f.annex_iii_domain != "none":
        if f.actor_role == "importer" and not f.art25_requalification_cues:
            _add(
                "Vérifier le dossier de conformité importateur (Art. 23) et le mandataire UE (Art. 22)",
                "Contrôler marquage CE, déclaration UE, documentation technique Annexe IV et notice Art. 13 avant toute mise sur le marché.",
                "P0", "DPO / Juridique", ["AI Act Art. 23", "AI Act Art. 22"], ["T-04"], scope="gouvernance",
            )
        elif f.actor_role == "distributor" and not f.art25_requalification_cues:
            _add(
                "Vérifier la conformité formelle distributeur (marquage CE, notice Art. 13, Art. 24)",
                "Contrôler la présence du marquage CE, de la notice d'utilisation et l'intégrité des conditions de distribution avant mise à disposition.",
                "P0", "DPO / Juridique & Achats", ["AI Act Art. 24", "AI Act Art. 13"], ["T-04"], scope="gouvernance",
            )
        elif f.actor_role == "deployer":
            cites = ["AI Act Art. 26", "AI Act Art. 26(11)"]
            if any(r.article_ref == "Art. 26(7)" for r in rules):
                cites.append("AI Act Art. 26(7)")
            if any(r.article_ref == "Art. 26(8)" for r in rules):
                cites.append("AI Act Art. 26(8)")
            if any(r.article_num == 27 for r in rules):
                cites.append("AI Act Art. 27")
            extras = ["info personnes Art. 26(11)"]
            if any(r.article_ref == "Art. 26(7)" for r in rules):
                extras.append("info CSE Art. 26(7)")
            if any(r.article_ref == "Art. 26(8)" for r in rules):
                extras.append("enregistrement UE Art. 26(8)")
            if any(r.article_num == 27 for r in rules):
                extras.append("FRIA Art. 27")
            suffix = (", " + ", ".join(extras)) if extras else ""
            _add(
                f"Encadrer le déploiement haut risque (notice fournisseur, supervision humaine, logs 6 mois{suffix})",
                "Désigner des opérateurs formés, contrôler la pertinence des données d'entrée et documenter les livrables DPO avant mise en service.",
                "P0", "DPO / Gouvernance IA", cites, ["T-04"], scope="gouvernance",
            )
        else:
            _add(
                "Constituer le dossier fournisseur haut risque : audits de biais, documentation Annexe IV et SMQ",
                "Documenter gestion des risques (Art. 9), qualité des données (Art. 10), notice (Art. 13), contrôle humain (Art. 14) et robustesse (Art. 15).",
                "P0", "DPO / Gouvernance IA", ["AI Act Art. 9", "AI Act Art. 10", "AI Act Art. 13", "AI Act Art. 14", "AI Act Art. 15"], ["T-04"], scope="gouvernance",
            )
            _add(
                "Auditer les biais discriminatoires, la confidentialité PII et la fiabilité des scores",
                "Mesurer les écarts sur groupes protégés (en particulier sur données historiques) et limiter l'exposition des données personnelles.",
                "P0", "Data / Dev IA", ["NIST AI 600-1", "ISO/IEC 42001"], ["T-04"],
            )
    elif f.annex_i_product_safety:
        _add(
            "Intégrer les exigences AI Act (Art. 6(1), Art. 9, Art. 15) dans le dossier de marquage CE produit (Annexe I)",
            "Articuler l'analyse de sûreté physique (safety) et de cybersécurité embarquée avec la directive sectorielle applicable (Machines / MDR).",
            "P0", "Ingénierie Sûreté / Qualité & DPO", ["AI Act Art. 6(1)", "AI Act Art. 9", "AI Act Art. 15"], ["T-14"] if "T-14" in threat_ids else [], scope="gouvernance",
        )

    # Modèle GPAI
    if "T-11" in threat_ids:
        _add(
            "Constituer le dossier fournisseur GPAI (documentation Annexe XI, droit d'auteur, résumé d'entraînement)",
            "Répondre aux obligations Art. 53 et évaluer le régime risque systémique Art. 55 (red teaming adversarial).",
            "P0", "DPO / Juridique & Data", ["AI Act Art. 53", "AI Act Art. 55", "NIST AI 600-1"], ["T-11"], scope="gouvernance",
        )
        _add(
            "Sécuriser le pipeline d'entraînement (intégrité corpus, anti-empoisonnement) et conduire un red teaming",
            "Contrôler la provenance des corpus, protéger les poids et tester la résistance aux jailbreaks avant publication.",
            "P0", "Data / Dev IA", ["MITRE ATLAS AML.T0020", "OWASP LLM04:2026", "MITRE ATLAS AML.M0020"], ["T-11"],
        )

    # Médias synthétiques / Deepfakes
    if "T-10" in threat_ids:
        _add(
            "Intégrer un tatouage numérique lisible par machine (watermark / C2PA) et mentionner le contenu synthétique",
            "Assurer la traçabilité technique des médias générés (Art. 50(2)) et prévenir toute tromperie (Art. 50(4)).",
            "P0", "Dev IA / Marketing & DPO", ["AI Act Art. 50(2)", "AI Act Art. 50(4)", "MITRE ATLAS AML.CS0034"], ["T-10"],
        )

    # Chatbot / LLM général
    if "T-07" in threat_ids:
        _add(
            "Mettre en place des garde-fous d'entrée/sortie contre l'injection de prompt et les hallucinations",
            "Séparer strictement prompt système et saisie utilisateur, valider/encoder les sorties et exécuter des tests de jailbreak.",
            "P1", "Dev IA / Architecte", ["OWASP LLM01", "OWASP LLM05:2026", "MITRE ATLAS AML.M0020"], ["T-07"],
        )

    # Journalisation & Monitoring SIEM
    if ("T-01" in threat_ids or "T-02" in threat_ids or "T-13" in threat_ids) and "T-05" not in threat_ids:
        _add(
            "Journaliser chaque appel d'outil, prompt masqué, identité et latence dans le SIEM avec alertes d'anomalie",
            "Détecter rapidement un détournement d'agent, un fractionnement sous seuil, une extraction de modèle ou une exfiltration.",
            "P1", "RSSI / SecOps", ["MITRE ATLAS AML.M0024", "OWASP LLM06", "NIST 800-53 AU-6"], [t for t in ("T-01", "T-02", "T-13") if t in threat_ids],
        )

    # Gouvernance Art. 4 / 50
    if f.annex_iii_domain == "none" and "T-11" not in threat_ids and "T-09" not in threat_ids:
        cites = ["AI Act Art. 4"]
        if any(r.article_ref == "Art. 50(1)" for r in rules):
            cites.append("AI Act Art. 50(1)")
        _add(
            "Formaliser la formation des équipes (maîtrise IA) et l'information des utilisateurs",
            "Sensibiliser aux risques de fuite et d'injection (Art. 4) et signaler clairement toute interaction directe avec une IA (Art. 50(1) si applicable).",
            "P2", "DPO / Gouvernance IA", cites, [], scope="gouvernance",
        )

    _prio_rank = {"P0": 0, "P1": 1, "P2": 2}
    actions.sort(key=lambda a: _prio_rank.get(a.priority, 9))
    top_actions = actions[:6]
    for idx, act in enumerate(top_actions):
        act.code = chr(ord("A") + idx)
    return top_actions


def run_reasoning_engine(
    text: str,
    facts: SystemFactSheet | None = None,
    repo: Any | None = None,
    graph_kb: GraphKnowledge | None = None,
) -> ReasoningResult:
    """Point d'entrée complet des Couches 1 & 2, enrichi par GraphKnowledge (Graph-Driven Reasoning)."""
    facts = facts if facts is not None else extract_fact_sheet(text)
    kb = graph_kb or get_graph_knowledge(repo)
    q_code, q_label, posture, rules, excluded_reasons, excluded_nums, excluded_refs = _evaluate_ai_act(facts, kb=kb)
    threats, blind_spots, exclude_training = _evaluate_threats(facts)
    actions = _derive_actions(facts, rules, threats)
    graph_evidence, graph_queries = kb.collect_component_evidence(facts.components)
    role_profile = kb.role_profiles.get(facts.actor_role, {})

    # Notices de transparence R9 (normes ISO payantes) + frontières réglementaires hors base
    r9_notices: list[str] = []
    for norm in facts.unloaded_paid_norms:
        r9_notices.append(
            f"Transparence sources (R9) : la norme payante {norm} n'est pas chargée dans la base locale "
            "(aucun texte sous licence commerciale n'est reproduit) ; les mesures s'appuient sur les référentiels publics ouverts."
        )
    if "iso-42001" in facts.requested_frameworks:
        r9_notices.append(
            "Transparence sources (R9) : ISO/IEC 42001 est référencée uniquement par ses identifiants publics issus du crosswalk officiel NIST "
            "(aucun texte normatif payant ISO n'est reproduit)."
        )

    scope_notices: list[str] = []
    if facts.out_of_base_regulations:
        regs_str = ", ".join(facts.out_of_base_regulations)
        hints = []
        if "RGPD" in facts.out_of_base_regulations:
            hints.append("RGPD (Art. 22 décision automatisée, AIPD Art. 35, transferts hors UE)")
        if "DORA" in facts.out_of_base_regulations:
            hints.append("DORA (résilience opérationnelle & prestataires TIC critiques)")
        if "NIS2" in facts.out_of_base_regulations:
            hints.append("NIS2 (gestion des risques et notification d'incidents)")
        scope_notices.append(
            f"Frontière de périmètre ({regs_str}) : ces textes ne sont pas ingérés dans la base actuelle (AI Act + 12 référentiels cyber) ; "
            f"articuler cette analyse avec : {' · '.join(hints)}."
        )

    # Construire les requêtes ciblées pour la traversée du graphe (Couche 3)
    queries: list[str] = list(facts.search_keywords_en)
    focused_refs: set[str] = set()

    if facts.query_intent == "regulatory_lookup":
        queries.extend([
            "Sanction Art. 99", "Sanction Art. 101", "Art. 99(3)", "Art. 99(4)", "Art. 101(1)",
            "Échéance 2 February 2025", "Échéance 2 August 2025", "Échéance 2 August 2026", "Échéance 2 December 2027", "Échéance 2 August 2028",
            "Art. 113",
        ])
        focused_refs.add("ai-act")
        for fw in facts.requested_frameworks:
            focused_refs.add(fw)
            if fw == "iso-42001":
                queries.append("ISO/IEC 42001")
    elif facts.query_intent == "defend_against_ai_attack":
        queries.extend(["AML.T0052", "AML.T0052.000", "AML.CS0034", "D3-ITF", "D3-NTA", "SI-4", "phishing", "deepfake"])
    elif facts.query_intent == "shadow_ai_governance":
        queries.extend(["LLM02", "AML.T0057", "AML.M0021", "SC-7", "D3-NTA", "ID.AM-08", "Art. 4", "ISO/IEC 42001"])
    else:
        for r in rules:
            queries.append(r.article_ref)
            queries.append(f"Art. {r.article_num}")
        for t in threats:
            queries.extend(t.framework_codes)
        if "siem_soc" in facts.components or "mitre-d3fend" in facts.requested_frameworks:
            queries.extend(["D3-NTA", "D3-OSM", "SI-4", "AU-6", "AC-6", "IR-4", "LLM10"])
        if "mlops_pipeline" in facts.components:
            queries.extend(["AML.T0010", "AML.T0020", "LLM03", "LLM04", "SI-7", "Supply Chain"])
        if "inference_api" in facts.components:
            queries.extend(["AML.T0024", "Model Extraction", "Membership Inference", "LLM10", "SC-7"])
        if "edge_iot" in facts.components:
            queries.extend(["AML.T0015", "AML.T0044", "Evasion", "Edge", "SI-7"])
        if "multi_agent" in facts.components:
            queries.extend(["ASI06", "ASI07", "AML.T0080", "Memory"])
        if "iso-42001" in facts.requested_frameworks or facts.annex_iii_domain != "none":
            queries.append("ISO/IEC 42001")
        if "T-07" in {t.threat_id for t in threats}:
            queries.extend(["AML.M0020", "LLM01", "LLM05", "LLM09"])
        # Enrichissement Graph-Driven : codes TARGETS / MITIGATES découverts directement sur les concepts composants
        if graph_queries:
            queries.extend(graph_queries)

    return ReasoningResult(
        fact_sheet=facts,
        display_mode=facts.display_mode,
        qualification_code=q_code,
        qualification_label=q_label,
        compliance_posture=posture,
        applicable_rules=rules,
        excluded_reasons=excluded_reasons,
        excluded_article_nums=excluded_nums,
        excluded_article_refs=excluded_refs,
        exclude_model_training_measures=exclude_training,
        proven_threats=threats,
        blind_spots=blind_spots,
        recommended_actions=actions,
        target_queries=list(dict.fromkeys(queries)),
        r9_notices=r9_notices,
        scope_notices=scope_notices,
        focused_referentiels=focused_refs,
        graph_driven_evidence=graph_evidence,
        role_profile=role_profile,
    )


_TRAINING_DEV_MEASURE_RE = re.compile(
    r"\b(collaborative\s+model\s+development|training\s+data\s+sanit|model\s+training|pre-?training|fine-?tuning\s+pipeline)\b",
    re.I,
)
_DNS_PLUMBING_RE = re.compile(r"^(?:SC-20|SC-21|SC-22)\b", re.I)
_LLM_ONLY_RE = re.compile(
    r"\b(prompt\s+injection|jailbreak|llm\s+meta\s+prompt|system\s+prompt\s+leak|hidden\s+context\s+exposure|confabulation|hallucinat\w*|AML\.T0051|AML\.T0054|AML\.T0056|AML\.T0057|LLM01|LLM07|LLM08:2026)\b",
    re.I,
)
_RAG_ONLY_RE = re.compile(
    r"\b(rag|rag-indexed|rag\s+database|vector\s+and\s+embedding|embedding\s+weakness|retrieval\s+augmented|AML\.T0064|AML\.T0070|AML\.T0071|AML\.T0082|LLM08:2025|LLM09:2026)\b",
    re.I,
)
_AGENT_ONLY_RE = re.compile(
    r"\b(ai\s+agent|agentic|agent\s+tool|agent\s+context|agent\s+configuration|agent\s+learning|agent\s+memory|rogue\s+agent|excessive\s+agency|ASI\d{2}|AML\.T0080|AML\.T0034\.002|LLM03:2026|LLM06:2025)\b",
    re.I,
)
_EXT_DEF_NOISE_RE = re.compile(
    r"\b(prompt\s+injection|jailbreak|rag|vector|embedding|ai\s+agent|agentic|model\s+extraction|training\s+data|poison\w*|confabulation|cbrn|environmental|obscene|harmful\s+bias|discover\s+ai|obtain\s+capabilities|indicator\s+removal|active\s+scanning|acquire\s+public|membership\s+inference|evade\s+ai|backdoor|AML\.T0016|AML\.T0138|AML\.T0006|AML\.T0002)\b",
    re.I,
)
_EXTREME_POLICY_HARM_RE = re.compile(
    r"\b(cbrn|environmental\s+impacts?|obscene,\s*degrading|dangerous,\s*violent,\s*or\s*hateful)\b",
    re.I,
)


def is_node_excluded_by_reasoning(node: NodeBase, reasoning: ReasoningResult | None) -> bool:
    """Filtre dur anti-pollution (Couche 3) : garantit zéro contamination croisée entre modalités
    (Vision/Edge vs LLM vs RAG vs Agents vs Défense externe vs Question réglementaire pure)."""
    if reasoning is None:
        return False
    src = node.provenance.source_id
    sref = (node.provenance.source_ref or "").strip()
    f = reasoning.fact_sheet
    blob = f"{sref} {node.label_fr} {node.label_en or ''} {(node.definition or '')[:140]}"

    # 0. Question réglementaire pure : écarter tout référentiel non demandé
    if reasoning.focused_referentiels and not node.id.startswith("concept:") and src not in reasoning.focused_referentiels:
        return True

    # 0b. Écarter les contrôles DNSSEC (SC-20/21/22) hors sujet IA
    if src == "nist-800-53-r5" and _DNS_PLUMBING_RE.match(sref):
        return True

    # 1. Articles AI Act exclus par l'arbre conditionnel
    if src == "ai-act":
        for ex_ref in reasoning.excluded_article_refs:
            if sref.startswith(ex_ref):
                return True
        m = re.search(r"Art\.\s*(\d+)", sref)
        if m and int(m.group(1)) in reasoning.excluded_article_nums:
            return True

    # 2. Filtres anti-pollution par modalité / architecture (uniquement sur nœuds de référentiels)
    if not node.id.startswith("concept:"):
        has_llm = any(c in f.components for c in ("llm", "chatbot", "rag_vector_db", "agent_autonomous", "multi_agent", "mcp_tools", "media_generation", "third_party_saas"))
        has_rag = "rag_vector_db" in f.components
        has_agent = any(c in f.components for c in ("agent_autonomous", "multi_agent", "mcp_tools")) or any(
            a in f.action_capabilities for a in ("write_erp_api", "financial_transactions", "code_execution", "edr_containment")
        )
        is_non_llm_arch = bool(f.components) and not has_llm
        is_ext_def = f.query_intent == "defend_against_ai_attack"
        is_gpai = reasoning.qualification_code == "gpai"

        # 2a. Défense contre attaque externe (phishing/deepfake) : zéro OWASP LLM/Agentic, zéro Jailbreak/RAG/Model Extraction
        if is_ext_def:
            if src in ("owasp-llm-2025", "owasp-llm-2026", "owasp-agentic-2026", "nist-ai-100-2", "iso-42001"):
                return True
            if node.family.value == "VoletAttaque" and _EXT_DEF_NOISE_RE.search(blob):
                return True

        # 2b. Architecture non-LLM (ex. Edge AI vision, scoring tabulaire, biométrie, MLOps/API sans LLM) :
        # couper OWASP LLM & Agentic et toutes les techniques purement LLM (Jailbreak, Prompt Injection, RAG)
        if is_non_llm_arch:
            if src in ("owasp-llm-2025", "owasp-llm-2026", "owasp-agentic-2026"):
                return True
            if _LLM_ONLY_RE.search(blob) or _RAG_ONLY_RE.search(blob) or _AGENT_ONLY_RE.search(blob):
                return True

        # 2c. Absence de RAG : couper les techniques/failles spécifiques RAG/Vector DB
        if not has_rag and _RAG_ONLY_RE.search(blob):
            return True

        # 2d. Absence d'agent / outils / actions d'écriture : couper OWASP Agentic & techniques Agent
        if not has_agent and not is_ext_def:
            if src == "owasp-agentic-2026":
                return True
            if node.family.value == "VoletAttaque" and _AGENT_ONLY_RE.search(blob):
                return True

        # 2e. Couper les dommages extrêmes hors sujet (CBRN, environnement, contenu obscène) hors GPAI
        if not is_gpai and node.family.value == "VoletAttaque" and _EXTREME_POLICY_HARM_RE.search(blob):
            return True

    # 3. Exclure les mesures d'entraînement pour un déployeur d'API
    if reasoning.exclude_model_training_measures and node.family.value == "VoletDefense":
        if _TRAINING_DEV_MEASURE_RE.search(blob):
            return True

    return False
