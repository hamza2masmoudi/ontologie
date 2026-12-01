"""src/cartographe/reasoning/engine.py — Couches 2 & 3 : Moteur d'Applicabilité & Menaces Combinatoires.

Évalue des règles logiques explicites (SI conditions vraies sur la SystemFactSheet ALORS…) :
1. Routage par intention réelle (système IA, question réglementaire amendes/dates, défense contre
   une attaque externe assistée par IA, gouvernance Shadow AI) — zéro scénario codé en dur.
2. Arbre de décision AI Act conditionnel : active UNIQUEMENT les articles/alinéas applicables
   au (rôle × type d'organisation × domaine Annexe III × modalités) et produit la liste
   d'exclusions explicites (ex: Art. 50(5) deepfake, Art. 50(6) presse, Art. 26(11) autorité publique).
3. Moteur de menaces combinatoires (Threat Modeling sur les flux) : détecte les combinaisons
   à risque et filtre les mesures hors périmètre (ex: entraînement modèle pour un déployeur d'API).
4. Plan d'action concret A, B, C, D en français impératif, relié aux nœuds officiels du graphe,
   plus transparence R9 pour les normes ISO payantes non chargées.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field

from cartographe.models import NodeBase
from cartographe.reasoning.facts import SystemFactSheet, extract_fact_sheet


class ApplicableRule(BaseModel):
    rule_id: str
    article_ref: str
    article_num: int
    title_fr: str
    severity: Literal["alerte_critique", "applicable", "conditionnel"] = "applicable"
    condition_matched: str
    compliance_status: Literal["non_couvert", "partiel", "a_verifier"] = "a_verifier"
    gap_note: str
    node_id: str | None = None
    source_url: str | None = None


class ProvenThreat(BaseModel):
    threat_id: str
    title_fr: str
    surface: str
    severity: Literal["critique", "elevee", "moyenne"] = "elevee"
    trigger_logic: str
    blind_spot_note: str | None = None
    framework_codes: list[str] = Field(default_factory=list)
    node_ids: list[str] = Field(default_factory=list)


class RecommendedAction(BaseModel):
    code: str  # "A", "B", "C", "D", "E"
    title_fr: str
    rationale_fr: str
    priority: Literal["P0", "P1", "P2"]
    owner: str
    status: Literal["non_couvert", "partiel"] = "non_couvert"
    sources_cited: list[str] = Field(default_factory=list)
    linked_threat_ids: list[str] = Field(default_factory=list)
    node_id: str | None = None
    referentiel: str | None = None
    source_ref: str | None = None


class ReasoningResult(BaseModel):
    fact_sheet: SystemFactSheet
    qualification_code: str  # prohibited | high_risk_annex_iii | gpai | limited_transparency | minimal | regulatory_lookup | external_threat | shadow_ai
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
    focused_referentiels: set[str] = Field(default_factory=set)


def _evaluate_ai_act(f: SystemFactSheet) -> tuple[str, str, str, list[ApplicableRule], list[str], set[int], set[str]]:
    """Arbre de décision conditionnel AI Act : zéro article hors sujet."""
    rules: list[ApplicableRule] = []
    excluded_reasons: list[str] = []
    excluded_nums: set[int] = set()
    excluded_refs: set[str] = set()

    # Cas 1 : Question réglementaire pure (ex. amendes / sanctions / calendrier d'application AI Act)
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
                title_fr="Art. 99 — Plafonds d'amendes administratives (35 M€ / 7 % · 15 M€ / 3 % · 7,5 M€ / 1 %)",
                severity="alerte_critique",
                condition_matched="Consultation des sanctions pécuniaires AI Act",
                compliance_status="a_verifier",
                gap_note="Jusqu'à 35 M€ ou 7 % du CA mondial pour non-respect de l'Art. 5 ; 15 M€ ou 3 % pour obligations haut risque / transparence ; 7,5 M€ ou 1 % pour informations inexactes.",
            ),
            ApplicableRule(
                rule_id="R-AI-101",
                article_ref="Art. 101(2)",
                article_num=101,
                title_fr="Art. 101 — Amendes applicables aux fournisseurs de modèles GPAI (jusqu'à 15 M€ / 3 %)",
                severity="applicable",
                condition_matched="Régime de sanctions propre aux modèles d'IA à usage général",
                compliance_status="a_verifier",
                gap_note="La Commission européenne peut infliger aux fournisseurs de modèles GPAI des amendes allant jusqu'à 3 % du CA mondial annuel ou 15 M€.",
            ),
            ApplicableRule(
                rule_id="R-AI-113",
                article_ref="Art. 113(3)",
                article_num=113,
                title_fr="Art. 113 — Calendrier d'entrée en application (2025 → 2027)",
                severity="applicable",
                condition_matched="Échéances légales d'application du règlement (UE) 2024/1689",
                compliance_status="a_verifier",
                gap_note="2 fév. 2025 : Art. 4 (maîtrise IA) et Art. 5 (interdictions) · 2 août 2025 : GPAI (Art. 53–55) et sanctions · 2 août 2026 : application générale dont Annexe III · 2 août 2027 : systèmes embarqués Annexe I.",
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

    # Toujours exclure les articles institutionnels / organismes notifiés / procédures administratives
    excluded_nums.update(range(1, 4))
    excluded_nums.update((22, 23, 24, 25))
    excluded_nums.update(range(28, 50))
    excluded_nums.update(range(56, 72))
    excluded_nums.update(range(74, 113))

    # Exclusions conditionnelles explicites sur Art. 50, Art. 26(11) & Art. 53–55
    if not f.generates_synthetic_media:
        excluded_refs.update({"Art. 50(2)", "Art. 50(5)"})
        excluded_reasons.append("Art. 50(2) et 50(5) écartés : aucune génération d'images, d'audio, de vidéo ou de deepfake détectée.")
    if f.prohibited_cues != "emotion_workplace" and "biometrics" not in f.components:
        excluded_refs.add("Art. 50(4)")
        excluded_reasons.append("Art. 50(4) écarté : aucun système de reconnaissance des émotions ou de catégorisation biométrique.")
    if f.public_facing != "public_publication":
        excluded_refs.add("Art. 50(6)")
        excluded_reasons.append("Art. 50(6) écarté : aucun texte généré pour publication d'intérêt public.")
    if f.org_type != "public_authority":
        excluded_refs.add("Art. 26(11)")
        excluded_reasons.append("Art. 26(11) écarté : votre organisation n'est pas une autorité publique.")
    is_gpai_provider = f.actor_role == "provider" and f.model_origin == "trained_from_scratch" and "llm" in f.components
    if not is_gpai_provider:
        excluded_nums.update((53, 54, 55))
        excluded_reasons.append("Art. 53–55 (GPAI) écartés : vous n'entraînez pas un modèle d'IA à usage général mis sur le marché.")

    # Cas 3 : Gouvernance Shadow AI (usage non encadré d'outils IA publics par les collaborateurs)
    if f.query_intent == "shadow_ai_governance":
        excluded_nums.update(range(8, 28))
        excluded_reasons.append("Art. 8–27 (Haut risque Annexe III) écartés : il s'agit d'un enjeu de gouvernance Shadow AI et de fuite de données.")
        rules.append(ApplicableRule(
            rule_id="R-AI-02",
            article_ref="Art. 4",
            article_num=4,
            title_fr="Art. 4 — Maîtrise de l'IA (formation et encadrement des usages collaborateurs)",
            severity="applicable",
            condition_matched="Usage effectif d'outils IA par les collaborateurs (en vigueur depuis février 2025)",
            compliance_status="non_couvert",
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

    # Cas 4 : Construction ou déploiement d'un système IA
    # 1. Alerte critique Art. 5 (Pratiques potentiellement interdites)
    if f.prohibited_cues != "none":
        rules.append(ApplicableRule(
            rule_id="R-AI-01",
            article_ref="Art. 5",
            article_num=5,
            title_fr="Art. 5 — Pratiques d'IA interdites",
            severity="alerte_critique",
            condition_matched=f"Indice détecté : {f.prohibited_cues}",
            compliance_status="non_couvert",
            gap_note="Revue juridique bloquante indispensable avant toute poursuite du projet (en vigueur depuis février 2025).",
        ))

    # 2. Art. 4 (Maîtrise de l'IA) — applicable à tout fournisseur ou déployeur en UE
    if f.actor_role in ("provider", "deployer", "unknown"):
        rules.append(ApplicableRule(
            rule_id="R-AI-02",
            article_ref="Art. 4",
            article_num=4,
            title_fr="Art. 4 — Maîtrise de l'IA (formation des équipes)",
            severity="applicable",
            condition_matched=f"Rôle = {f.actor_role} (obligation générale en vigueur depuis février 2025)",
            compliance_status="non_couvert",
            gap_note="Former les équipes utilisatrices et techniques aux limites, risques d'injection et usages autorisés du système.",
        ))

    # 3. Annexe III — Systèmes potentiellement à haut risque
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

        if f.actor_role == "deployer":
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
                gap_note="Appliquer la notice fournisseur, désigner une supervision humaine compétente, surveiller les entrées et conserver les journaux 6 mois minimum.",
            ))
            if f.org_type == "public_authority":
                rules.append(ApplicableRule(
                    rule_id="R-AI-04B",
                    article_ref="Art. 26(11)",
                    article_num=26,
                    title_fr="Art. 26(11) & Art. 49 — Enregistrement UE et information des personnes (autorité publique)",
                    severity="applicable",
                    condition_matched=f"Autorité publique déployant un système à haut risque ({dom_txt})",
                    compliance_status="non_couvert",
                    gap_note="Enregistrer le déploiement dans la base de données de l'UE (Art. 49(3)) et informer les personnes physiques concernées par la décision.",
                ))
            if f.org_type in ("public_authority", "bank_insurance") or f.annex_iii_domain == "credit_scoring":
                rules.append(ApplicableRule(
                    rule_id="R-AI-05",
                    article_ref="Art. 27",
                    article_num=27,
                    title_fr="Art. 27 — Analyse d'impact sur les droits fondamentaux (FRIA)",
                    severity="applicable",
                    condition_matched=f"Déployeur ({f.org_type}) sur système à haut risque ({dom_txt})",
                    compliance_status="non_couvert",
                    gap_note="Réaliser et documenter une FRIA avant la première mise en service (obligatoire pour organismes publics et banques/assurances sur scoring crédit).",
                ))
        else:
            # Fournisseur (ou rôle non précisé) sur Annexe III
            excluded_nums.update((26, 27))
            excluded_reasons.append("Art. 26–27 (Déployeur) écartés car vous agissez comme fournisseur du système.")
            rules.extend([
                ApplicableRule(
                    rule_id="R-AI-03A",
                    article_ref="Art. 9",
                    article_num=9,
                    title_fr="Art. 9 — Système continu de gestion des risques",
                    severity="applicable",
                    condition_matched=f"Fournisseur sur domaine {dom_txt}",
                    compliance_status="non_couvert",
                    gap_note="Formaliser l'analyse des risques connus et prévisibles (biais, erreurs, cybersécurité) sur tout le cycle de vie.",
                ),
                ApplicableRule(
                    rule_id="R-AI-03B",
                    article_ref="Art. 10",
                    article_num=10,
                    title_fr="Art. 10 — Gouvernance et qualité des données",
                    severity="applicable",
                    condition_matched=f"Fournisseur sur domaine {dom_txt}",
                    compliance_status="non_couvert",
                    gap_note="Vérifier la représentativité, l'absence de biais préjudiciables et la conformité RGPD des jeux d'entraînement, validation et test.",
                ),
                ApplicableRule(
                    rule_id="R-AI-03C",
                    article_ref="Art. 13",
                    article_num=13,
                    title_fr="Art. 13 — Transparence et notice d'utilisation",
                    severity="applicable",
                    condition_matched=f"Fournisseur sur domaine {dom_txt}",
                    compliance_status="non_couvert",
                    gap_note="Fournir une notice claire aux déployeurs détaillant les performances, limites connues et modalités d'interprétation des scores.",
                ),
                ApplicableRule(
                    rule_id="R-AI-03D",
                    article_ref="Art. 14",
                    article_num=14,
                    title_fr="Art. 14 — Conception du contrôle humain",
                    severity="applicable",
                    condition_matched=f"Fournisseur sur domaine {dom_txt}",
                    compliance_status="partiel" if f.human_oversight in ("full_before_action", "threshold_partial") else "non_couvert",
                    gap_note="Intégrer des mécanismes permettant à l'opérateur humain de comprendre, contester ou interrompre une décision (anti-biais d'automatisation).",
                ),
                ApplicableRule(
                    rule_id="R-AI-03E",
                    article_ref="Art. 15",
                    article_num=15,
                    title_fr="Art. 15 — Exactitude, robustesse et cybersécurité",
                    severity="applicable",
                    condition_matched=f"Fournisseur sur domaine {dom_txt}",
                    compliance_status="non_couvert",
                    gap_note="Garantir la résilience contre les erreurs, manipulations adversariales et empoisonnements de données/modèles.",
                ),
                ApplicableRule(
                    rule_id="R-AI-03F",
                    article_ref="Art. 16",
                    article_num=16,
                    title_fr="Art. 16 & 17 — Obligations fournisseur & gestion de la qualité",
                    severity="applicable",
                    condition_matched=f"Fournisseur sur domaine {dom_txt}",
                    compliance_status="non_couvert",
                    gap_note="Tenir la documentation technique (Art. 11), la journalisation (Art. 12), l'évaluation de conformité et le système de gestion de la qualité (Art. 17).",
                ),
            ])
    else:
        # Hors Annexe III : ne PAS remonter les obligations Haut Risque Art. 8–27
        excluded_nums.update(range(8, 28))
        excluded_reasons.append("Art. 8–27 (Haut risque Annexe III) écartés : aucun cas d'usage de l'Annexe III (RH, crédit, biométrie, santé, infra critique) n'est présent.")

    # 3b. Modèle GPAI entraîné from scratch et mis sur le marché (Art. 53 & Art. 55)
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
                gap_note="Tenir la documentation technique (Annexe XI), fournir les infos aux intégrateurs aval, respecter la directive droit d'auteur et publier un résumé détaillé des données d'entraînement.",
            ),
            ApplicableRule(
                rule_id="R-AI-55",
                article_ref="Art. 55",
                article_num=55,
                title_fr="Art. 55 — Modèles GPAI à risque systémique (si seuil ≥ 10²⁵ FLOPs)",
                severity="conditionnel",
                condition_matched="À vérifier selon la puissance de calcul d'entraînement ou désignation par la Commission",
                compliance_status="a_verifier",
                gap_note="Si le modèle atteint le seuil de risque systémique : conduire des évaluations adversariales (red teaming), atténuer les risques systémiques, notifier les incidents graves et renforcer la cybersécurité.",
            ),
        ])

    # 4. Art. 50(1) — Transparence interaction directe avec des personnes physiques
    if f.public_facing == "customer_facing" or "chatbot" in f.components or "external_emails" in f.untrusted_inputs:
        rules.append(ApplicableRule(
            rule_id="R-AI-06",
            article_ref="Art. 50(1)",
            article_num=50,
            title_fr="Art. 50(1) — Transparence sur l'interaction avec une IA",
            severity="conditionnel",
            condition_matched="Interaction avec des utilisateurs ou traitement d'échanges clients",
            compliance_status="a_verifier",
            gap_note="Si le système interagit directement avec des personnes physiques (clients/utilisateurs), les informer clairement qu'elles échangent avec une IA.",
        ))

    if f.generates_synthetic_media:
        rules.append(ApplicableRule(
            rule_id="R-AI-07",
            article_ref="Art. 50(2)",
            article_num=50,
            title_fr="Art. 50(2) & 50(5) — Marquage des contenus synthétiques et deepfakes",
            severity="applicable",
            condition_matched="Génération de contenus audio, image, vidéo synthétique ou deepfake détectée",
            compliance_status="non_couvert",
            gap_note="Intégrer un marquage lisible par machine et détectable sur les sorties synthétiques (Art. 50(2)) et signaler explicitement les contenus manipulés / deepfakes (Art. 50(5)).",
        ))

    # 5. Synthèse de qualification indicative (R7 : jamais de verdict juridique définitif)
    if f.prohibited_cues != "none":
        q_code = "prohibited"
        q_label = "Alerte pratique potentiellement interdite (Art. 5 — revue juridique bloquante)"
        posture = "Blocage réglementaire potentiel : vérifiez l'applicabilité de l'Art. 5 avec votre direction juridique avant tout déploiement."
    elif f.annex_iii_domain != "none":
        q_code = "high_risk_annex_iii"
        q_label = "Système potentiellement à haut risque (Annexe III — à qualifier juridiquement)"
        posture = (
            "Exposition réglementaire élevée (Annexe III) : des obligations structurantes "
            f"({'Art. 26–27 Déployeur' if f.actor_role == 'deployer' else 'Art. 9–17 Fournisseur'}) sont à anticiper avant mise en service."
        )
    elif is_gpai_provider:
        q_code = "gpai"
        q_label = "Modèle d'IA à usage général (GPAI — Art. 53 & Art. 55)"
        posture = "Obligations spécifiques aux fournisseurs de modèles GPAI (documentation Annexe XI, politique droit d'auteur, résumé d'entraînement et red teaming si risque systémique)."
    elif any(r.article_num == 50 for r in rules):
        q_code = "limited_transparency"
        q_label = "Hors haut risque a priori — obligations générales & transparence (Art. 4 & Art. 50)"
        posture = "Pas de critère Annexe III détecté : l'enjeu principal est la sécurité opérationnelle (risques cyber IA) complétée par la maîtrise IA (Art. 4) et la transparence (Art. 50)."
    else:
        q_code = "minimal"
        q_label = "Risque réglementaire limité a priori (hors Annexe III — Art. 4 applicable)"
        posture = "Cadre réglementaire AI Act léger (Art. 4 maîtrise IA) : concentrez l'effort sur la sécurisation cyber de votre architecture."

    return q_code, q_label, posture, rules, excluded_reasons, excluded_nums, excluded_refs


def _evaluate_threats(f: SystemFactSheet) -> tuple[list[ProvenThreat], list[str], bool]:
    """Moteur de menaces combinatoires (Threat Modeling sur les flux réels)."""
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
            trigger_logic="Menace adversariale externe ciblant les collaborateurs ou la direction par contenus générés (emails crédibles, clones vocaux / vidéo).",
            framework_codes=["AML.T0052", "AML.T0052.000", "AML.CS0034"],
        ))
        return threats, blind_spots, True

    if f.query_intent == "shadow_ai_governance":
        threats.append(ProvenThreat(
            threat_id="T-09",
            title_fr="Shadow AI : fuite de contrats, code source et PII vers des services IA publics",
            surface="Postes de travail, Proxy & Données sensibles",
            severity="critique",
            trigger_logic="Saisie non encadrée de données internes sensibles dans des LLM grand public hors périmètre contractuel et technique de l'entreprise.",
            framework_codes=["LLM02", "AML.T0057", "ID.AM-08"],
        ))
        return threats, blind_spots, True

    has_write = any(c in f.action_capabilities for c in ("write_erp_api", "financial_transactions", "code_execution", "edr_containment"))
    is_read_only = "read_only" in f.action_capabilities and not has_write
    has_agent_tools = any(c in f.components for c in ("agent_autonomous", "mcp_tools")) or has_write
    has_untrusted = bool(f.untrusted_inputs) or "chatbot" in f.components
    exclude_training = f.actor_role == "deployer" and f.model_origin in ("third_party_api", "unknown")

    # T-01 : Trifecta Agentique (Entrées non fiables + Outils / Écriture)
    if has_agent_tools and (has_untrusted or has_write):
        threats.append(ProvenThreat(
            threat_id="T-01",
            title_fr="Injection indirecte & détournement d'outils (MCP / API)",
            surface="Agents, Outils & APIs (MCP)",
            severity="critique",
            trigger_logic=(
                f"Combinaison détectée : entrées non fiables ({', '.join(f.untrusted_inputs) or 'prompts'}) "
                f"+ capacité d'action/outils ({', '.join(f.action_capabilities) or 'agent/MCP'})."
            ),
            framework_codes=["ASI01", "ASI02", "LLM01", "AML.T0051.001"],
        ))

    # T-02 : Abus de privilèges & Angle mort du contrôle humain partiel
    if has_write and f.human_oversight != "full_before_action":
        bs_note = None
        if f.human_oversight == "threshold_partial":
            detail = f.oversight_detail or "validation sur seuil"
            bs_note = (
                f"Angle mort détecté sur votre contrôle existant (« {detail} ») : "
                "il protège les montants au-dessus du seuil, mais ne bloque ni les opérations fractionnées sous le seuil (smurfing), "
                "ni les modifications ERP non financières (ex. changement de RIB, droits), ni l'exfiltration de données."
            )
            blind_spots.append(bs_note)
        elif f.human_oversight in ("none", "unknown", "monitoring_only"):
            bs_note = "Aucune validation humaine bloquante n'est précisée avant l'exécution d'actions en écriture."
            blind_spots.append(bs_note)

        threats.append(ProvenThreat(
            threat_id="T-02",
            title_fr="Abus d'identité, privilèges excessifs et contournement du seuil humain",
            surface="Agents, Outils & APIs (MCP)",
            severity="critique",
            trigger_logic=f"Actions en écriture ({', '.join(f.action_capabilities)}) avec supervision humaine = {f.human_oversight}.",
            blind_spot_note=bs_note,
            framework_codes=["ASI03", "LLM06"],
        ))

    # T-03 : Fuite / Exfiltration de données sensibles via RAG ou LLM (évite les faux positifs sur un pur générateur média marketing)
    has_internal_sensitive = any(d in f.sensitive_data for d in ("internal_contracts", "hr_data", "financial_data", "security_logs"))
    has_pii_data = "personal_data_pii" in f.sensitive_data
    has_rag_or_text_gen = any(c in f.components for c in ("rag_vector_db", "llm", "chatbot", "agent_autonomous"))
    trigger_rag_leak = (
        ("rag_vector_db" in f.components and (has_internal_sensitive or has_pii_data))
        or (has_rag_or_text_gen and has_internal_sensitive)
        or (has_rag_or_text_gen and has_pii_data and not f.generates_synthetic_media)
    )
    if trigger_rag_leak:
        threats.append(ProvenThreat(
            threat_id="T-03",
            title_fr="Exfiltration de données sensibles & cloisonnement RAG insuffisant",
            surface="Données, RAG & Confidentialité",
            severity="elevee" if is_read_only else "critique",
            trigger_logic=f"Accès à des données sensibles ({', '.join(f.sensitive_data)}) via un composant IA génératif / vectoriel.",
            framework_codes=["LLM02", "LLM08", "AML.T0057"],
        ))

    # T-04 : Biais préjudiciables, discrimination & confabulation (Annexe III : RH, crédit, santé)
    if f.annex_iii_domain != "none" or "automated_decision" in f.action_capabilities or "predictive_scoring" in f.components:
        threats.append(ProvenThreat(
            threat_id="T-04",
            title_fr="Biais discriminatoires, erreurs de scoring et atteinte à la vie privée",
            surface="Modèle, Décision & Supervision humaine",
            severity="critique",
            trigger_logic=f"Usage décisionnel sensible détecté (domaine = {f.annex_iii_domain}).",
            framework_codes=["Harmful Bias", "Data Privacy", "Confabulation"],
        ))

    # T-05 : Empoisonnement de logs SIEM, évasion & faux négatifs (SOC)
    if "siem_soc" in f.components or "siem_alerts" in f.untrusted_inputs or "edr_containment" in f.action_capabilities:
        threats.append(ProvenThreat(
            threat_id="T-05",
            title_fr="Empoisonnement d'alertes SIEM (injection via logs) & faux négatifs SOC",
            surface="Détection SOC, SIEM & EDR",
            severity="critique",
            trigger_logic="Un attaquant peut injecter des instructions malveillantes dans les logs collectés par le SIEM pour masquer une intrusion ou provoquer un confinement EDR abusif.",
            framework_codes=["LLM01", "AML.T0043", "AML.T0018", "LLM06"],
        ))

    # T-10 : Contenus synthétiques / deepfakes non marqués
    if f.generates_synthetic_media:
        threats.append(ProvenThreat(
            threat_id="T-10",
            title_fr="Contenus synthétiques / deepfakes non marqués : usurpation et tromperie",
            surface="Génération média & Transparence",
            severity="elevee",
            trigger_logic="Production de vidéos, voix ou médias synthétiques exposés à des clients ou au public sans filigrane détectable ni mention explicite.",
            framework_codes=["AML.CS0034", "LLM09"],
        ))

    # T-11 : Risques d'entraînement GPAI (empoisonnement corpus, extraction poids, jailbreak)
    if f.actor_role == "provider" and f.model_origin == "trained_from_scratch" and "llm" in f.components:
        threats.append(ProvenThreat(
            threat_id="T-11",
            title_fr="Empoisonnement du corpus d'entraînement, extraction de modèle et contournement d'alignement",
            surface="Entraînement & Sécurité modèle GPAI",
            severity="critique",
            trigger_logic="Entraînement d'un modèle de fondation / GPAI exposé à des attaques sur le pipeline de données, les poids et le red teaming adversarial.",
            framework_codes=["AML.T0020", "LLM04", "LLM01"],
        ))

    # T-06 : Chaîne d'approvisionnement (serveurs MCP / modèles tiers)
    if "mcp_tools" in f.components or (f.model_origin in ("third_party_api", "open_weights_self_hosted") and not f.generates_synthetic_media):
        threats.append(ProvenThreat(
            threat_id="T-06",
            title_fr="Compromission de la chaîne d'approvisionnement IA (serveur MCP / modèle tiers)",
            surface="Accès, Identités & Supply Chain",
            severity="moyenne" if is_read_only else "elevee",
            trigger_logic="Dépendance à un modèle externe ou un serveur d'outils MCP tiers.",
            framework_codes=["ASI04", "LLM03"],
        ))

    # T-07 : Cas général LLM/Chatbot sans autre menace spécifique
    if not threats and any(c in f.components for c in ("llm", "chatbot")):
        threats.append(ProvenThreat(
            threat_id="T-07",
            title_fr="Injection de prompt, contournement des consignes et hallucinations en sortie",
            surface="Entrées utilisateur & Prompts",
            severity="elevee",
            trigger_logic="Usage conversationnel d'un LLM exposé aux entrées utilisateur pouvant détourner le prompt système ou produire des sorties erronées.",
            framework_codes=["LLM01", "LLM05", "LLM09"],
        ))

    return threats, blind_spots, exclude_training


def _derive_actions(f: SystemFactSheet, rules: list[ApplicableRule], threats: list[ProvenThreat]) -> list[RecommendedAction]:
    """Construit la liste claire, impérative et entièrement en français des actions A, B, C, D, E sourcées."""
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
    ) -> None:
        code = chr(ord("A") + len(actions))
        actions.append(RecommendedAction(
            code=code,
            title_fr=title,
            rationale_fr=rationale,
            priority=prio,
            owner=owner,
            status=status,
            sources_cited=sources,
            linked_threat_ids=t_ids,
        ))

    # Branche 1 : Question réglementaire pure (sanctions & calendrier AI Act)
    if f.query_intent == "regulatory_lookup":
        _add(
            "Cartographier immédiatement vos systèmes IA selon les échéances 2025–2027 (Art. 113)",
            "Identifier les cas d'usage soumis dès février 2025 (Art. 4 & 5), août 2025 (GPAI) et août 2026 (Annexe III haut risque).",
            "P0", "DPO / Gouvernance IA", ["AI Act Art. 113(3)", "AI Act Art. 4"], [],
        )
        _add(
            "Vérifier l'absence de pratique Art. 5 exposée au plafond maximal de sanction (35 M€ / 7 %)",
            "Sécuriser en priorité les cas d'usage les plus exposés aux amendes Art. 99(3) et documenter la qualification juridique des systèmes critiques.",
            "P0", "DPO / Juridique", ["AI Act Art. 99(3)", "AI Act Art. 101(2)"], [],
        )
        return actions

    # Branche 2 : Défense contre attaques externes assistées par IA (phishing / deepfake vocal)
    if f.query_intent == "defend_against_ai_attack":
        _add(
            "Imposer une double validation hors-bande pour tout virement, changement de RIB ou ordre urgent",
            "Contre-rappel obligatoire sur numéro interne pré-enregistré ou validation signée dans l'ERP : neutralise les deepfakes vocaux et la fraude au président.",
            "P0", "RSSI / Direction Financière", ["MITRE ATLAS AML.CS0034", "MITRE ATLAS AML.T0052"], ["T-08"],
        )
        _add(
            "Durcir le filtrage anti-phishing entrant, DMARC/DKIM strict et la détection d'anomalies messagerie",
            "Réduire l'exposition aux campagnes de spearphishing personnalisées par LLM et alerter rapidement le SOC.",
            "P0", "RSSI / SecOps", ["MITRE D3FEND D3-ITF", "MITRE D3FEND D3-NTA", "NIST 800-53 SI-4"], ["T-08"],
        )
        _add(
            "Sensibiliser la direction financière et les équipes aux scénarios de deepfake vocal et phishing IA",
            "Organiser des exercices réalistes sur l'usurpation de voix/vidéo et définir un mot de passe ou canal de vérification d'urgence.",
            "P1", "RSSI / RH", ["MITRE ATLAS AML.T0052.000", "NIST CSF 2.0 PR.AT"], ["T-08"],
        )
        return actions

    # Branche 3 : Gouvernance Shadow AI
    if f.query_intent == "shadow_ai_governance":
        _add(
            "Filtrer les flux vers les LLM publics (proxy / CASB / DLP) pour bloquer contrats, code source et PII",
            "Empêcher techniquement l'envoi de secrets d'affaires et de données clients vers des comptes IA grand public sans clause de confidentialité.",
            "P0", "RSSI / Infra", ["OWASP LLM02", "MITRE D3FEND D3-NTA", "NIST 800-53 SC-7"], ["T-09"],
        )
        _add(
            "Offrir une alternative IA d'entreprise cloisonnée et tenir un registre des services IA autorisés",
            "Répondre au besoin métier avec un tenant entreprise sans ré-entraînement sur vos données pour assécher durablement le Shadow AI.",
            "P0", "DSI / Dev IA", ["NIST CSF 2.0 ID.AM-08", "MITRE ATLAS AML.M0021", "ISO/IEC 42001"], ["T-09"],
        )
        _add(
            "Diffuser une charte d'usage IA et former les collaborateurs aux données interdites (Art. 4)",
            "Clarifier immédiatement ce qui peut ou non être saisi dans un outil génératif et tracer la sensibilisation des équipes.",
            "P1", "DPO / Gouvernance IA", ["AI Act Art. 4", "OWASP LLM02"], ["T-09"],
        )
        return actions

    # Branche 4 : Construction ou déploiement d'un système IA
    # A. Alerte Art. 5 si présente
    if f.prohibited_cues != "none":
        _add(
            "Suspendre la mise en production et statuer juridiquement sur l'interdiction Art. 5",
            "Des indices de pratique potentiellement interdite par l'AI Act sont présents ; un arbitrage juridique formel est préalable à tout développement.",
            "P0", "DPO / Juridique", ["AI Act Art. 5"], [], "non_couvert",
        )

    # B. Agents / MCP / Écriture
    if "T-01" in threat_ids or "T-02" in threat_ids:
        status_mcp: Literal["non_couvert", "partiel"] = "partiel" if f.human_oversight == "threshold_partial" else "non_couvert"
        _add(
            "Appliquer le moindre privilège strict et une liste blanche d'actions sur le serveur MCP / APIs",
            "Séparer les comptes lecture/écriture, bloquer toute modification sensible non autorisée (RIB, droits, virements fractionnés sous seuil) et verrouiller les schémas d'appel d'outils.",
            "P0", "Dev IA / Architecte", ["OWASP ASI02", "OWASP ASI03", "MITRE ATLAS AML.M0028"], ["T-01", "T-02"], status_mcp,
        )
        _add(
            "Isoler les contenus externes non fiables (emails/prompts) des instructions système et valider entrées/sorties",
            "Empêcher qu'un email piégé ne détourne l'objectif de l'agent ; exécuter des tests d'injection indirecte avant chaque mise en production.",
            "P0", "Dev IA / Architecte", ["OWASP LLM01", "OWASP ASI01", "MITRE ATLAS AML.M0033"], ["T-01"],
        )

    # C. Données sensibles / RAG
    if "T-03" in threat_ids:
        _add(
            "Cloisonner les droits d'accès par utilisateur sur l'index vectoriel (RAG) et filtrer les sorties sensibles",
            "Garantir qu'un utilisateur ou un email entrant ne puisse jamais exfiltrer un contrat ou une donnée personnelle hors de son habilitation.",
            "P0" if "T-01" in threat_ids else "P1", "Data / Dev IA", ["OWASP LLM02", "OWASP LLM08", "MITRE ATLAS AML.M0022"], ["T-03"],
        )

    # D. SOC / SIEM / EDR
    if "T-05" in threat_ids:
        _add(
            "Maintenir une validation humaine avant confinement EDR et corréler la télémétrie réseau/OS hors LLM",
            "Ne jamais laisser un LLM déclencher seul un confinement sur la base de logs potentiellement piégés ; doubler par des détections déterministes D3FEND / NIST 800-53.",
            "P0", "RSSI / SecOps", ["MITRE D3FEND D3-NTA", "MITRE D3FEND D3-OSM", "NIST 800-53 SI-4", "NIST 800-53 AU-6"], ["T-05"],
        )

    # E. Annexe III (RH / Crédit / Haut risque)
    if f.annex_iii_domain != "none":
        if f.actor_role == "deployer":
            cites = ["AI Act Art. 26"]
            if any(r.article_ref == "Art. 26(11)" for r in rules):
                cites.append("AI Act Art. 26(11)")
            if any(r.article_num == 27 for r in rules):
                cites.append("AI Act Art. 27")
            suffix = ""
            if any(r.article_ref == "Art. 26(11)" for r in rules):
                suffix = ", enregistrement UE et FRIA Art. 27"
            elif any(r.article_num == 27 for r in rules):
                suffix = " et FRIA Art. 27"
            _add(
                f"Encadrer le déploiement haut risque (notice fournisseur, supervision humaine, logs 6 mois{suffix})",
                "Désigner des opérateurs humains formés, vérifier la pertinence des données d'entrée et documenter l'analyse d'impact droits fondamentaux avant mise en service.",
                "P0", "DPO / Gouvernance IA", cites, ["T-04"],
            )
        else:
            _add(
                "Mettre en place le dossier fournisseur haut risque : audits de biais, documentation technique et SMQ",
                "Documenter la gestion des risques (Art. 9), la qualité des données (Art. 10), la notice d'utilisation (Art. 13), la supervision humaine (Art. 14) et la robustesse (Art. 15).",
                "P0", "DPO / Gouvernance IA", ["AI Act Art. 9", "AI Act Art. 10", "AI Act Art. 13", "AI Act Art. 14", "AI Act Art. 15"], ["T-04"],
            )
            _add(
                "Tester systématiquement les biais discriminatoires, la confidentialité PII et la fiabilité des scores",
                "Mesurer les écarts de traitement sur les groupes protégés et limiter l'exposition des données personnelles des candidats ou clients.",
                "P0", "Data / Dev IA", ["NIST AI 600-1", "ISO/IEC 42001"], ["T-04"],
            )

    # E2. Modèle GPAI entraîné from scratch (Art. 53 / 55)
    if "T-11" in threat_ids:
        _add(
            "Constituer le dossier fournisseur GPAI (documentation Annexe XI, droit d'auteur, résumé d'entraînement)",
            "Répondre aux obligations Art. 53 avant mise sur le marché UE et évaluer l'éligibilité au régime risque systémique Art. 55 (red teaming adversarial).",
            "P0", "DPO / Juridique & Data", ["AI Act Art. 53", "AI Act Art. 55", "NIST AI 600-1"], ["T-11"],
        )
        _add(
            "Sécuriser le pipeline d'entraînement (intégrité corpus, anti-empoisonnement) et conduire un red teaming modèle",
            "Contrôler la provenance des jeux de données, protéger les poids contre l'extraction et tester la résistance aux jailbreaks avant publication.",
            "P0", "Data / Dev IA", ["MITRE ATLAS AML.T0020", "OWASP LLM04", "MITRE ATLAS AML.M0020"], ["T-11"],
        )

    # E3. Médias synthétiques / Deepfakes (Art. 50(2) / 50(5))
    if "T-10" in threat_ids:
        _add(
            "Intégrer un tatouage numérique lisible par machine (watermark / C2PA) et mentionner le contenu synthétique",
            "Assurer la traçabilité technique des médias générés (Art. 50(2)) et prévenir toute tromperie ou usurpation auprès des destinataires (Art. 50(5)).",
            "P0", "Dev IA / Marketing & DPO", ["AI Act Art. 50(2)", "AI Act Art. 50(5)", "MITRE ATLAS AML.CS0034"], ["T-10"],
        )

    # E4. Chatbot / LLM général (T-07)
    if "T-07" in threat_ids:
        _add(
            "Mettre en place des garde-fous d'entrée/sortie contre l'injection de prompt et les hallucinations",
            "Séparer strictement prompt système et saisie utilisateur, valider et encoder les sorties et définir des tests de contournement (jailbreak) avant mise en ligne.",
            "P1", "Dev IA / Architecte", ["OWASP LLM01", "OWASP LLM05", "MITRE ATLAS AML.M0020"], ["T-07"],
        )

    # F. Journalisation & Monitoring (si agent ou écriture et pas déjà couvert par SOC)
    if ("T-01" in threat_ids or "T-02" in threat_ids) and "T-05" not in threat_ids:
        _add(
            "Journaliser chaque appel d'outil MCP, prompt et réponse dans le SIEM avec alertes d'anomalie",
            "Permettre la détection rapide d'un détournement d'agent, d'un fractionnement de paiements sous seuil ou d'une tentative d'exfiltration.",
            "P1", "RSSI / SecOps", ["MITRE ATLAS AML.M0042", "OWASP LLM06", "NIST 800-53 AU-6"], ["T-01", "T-02"],
        )

    # G. Gouvernance AI Act Art. 4 / 50 (si hors Annexe III et hors GPAI déjà couvert)
    if f.annex_iii_domain == "none" and not ("T-11" in threat_ids):
        cites = ["AI Act Art. 4"]
        if any(r.article_ref == "Art. 50(1)" for r in rules):
            cites.append("AI Act Art. 50(1)")
        _add(
            "Formaliser la formation des équipes (maîtrise IA) et l'information des utilisateurs",
            "Sensibiliser aux risques de fuite et d'injection de prompt (Art. 4) et signaler clairement toute interaction directe avec une IA (Art. 50(1) si applicable).",
            "P2", "DPO / Gouvernance IA", cites, [],
        )

    return actions[:6]


def run_reasoning_engine(text: str, facts: SystemFactSheet | None = None) -> ReasoningResult:
    """Point d'entrée complet des Couches 1 & 2 (accepte une SystemFactSheet pré-extraite ou l'extrait)."""
    facts = facts if facts is not None else extract_fact_sheet(text)
    q_code, q_label, posture, rules, excluded_reasons, excluded_nums, excluded_refs = _evaluate_ai_act(facts)
    threats, blind_spots, exclude_training = _evaluate_threats(facts)
    actions = _derive_actions(facts, rules, threats)

    # Notices de transparence R6/R9 (normes ISO payantes jamais reproduites)
    r9_notices: list[str] = []
    for norm in facts.unloaded_paid_norms:
        r9_notices.append(
            f"Transparence sources (R9) : la norme payante {norm} n'est pas chargée dans la base locale "
            "(aucun texte sous licence commerciale n'est reproduit) ; l'analyse s'appuie sur les référentiels publics ouverts "
            "(NIST 800-53, NIST CSF 2.0, MITRE ATLAS, OWASP)."
        )
    if "iso-42001" in facts.requested_frameworks:
        r9_notices.append(
            "Transparence sources (R9) : ISO/IEC 42001 est référencée uniquement par ses identifiants publics issus du crosswalk officiel NIST "
            "(aucun texte normatif payant ISO n'est reproduit)."
        )

    # Construire les requêtes ciblées exactes à injecter dans la traversée du graphe (Couche 3)
    queries: list[str] = []
    focused_refs: set[str] = set()

    if facts.query_intent == "regulatory_lookup":
        queries.extend([
            "Sanction Art. 99", "Sanction Art. 101", "Art. 99(3)", "Art. 99(4)", "Art. 101(2)",
            "Échéance 2 February 2025", "Échéance 2 August 2025", "Échéance 2 August 2026", "Échéance 2 August 2027",
            "Art. 113",
        ])
        if not facts.requested_frameworks or facts.requested_frameworks == ["ai-act"]:
            focused_refs.add("ai-act")
    elif facts.query_intent == "defend_against_ai_attack":
        queries.extend(["AML.T0052", "AML.T0052.000", "AML.CS0034", "D3-ITF", "D3-NTA", "SI-4", "phishing", "deepfake"])
    elif facts.query_intent == "shadow_ai_governance":
        queries.extend(["LLM02", "AML.T0057", "AML.M0021", "SC-7", "D3-NTA", "ID.AM-08", "Art. 4", "ISO/IEC 42001"])
    else:
        for r in rules:
            queries.append(r.article_ref)
        for t in threats:
            queries.extend(t.framework_codes)
        if "siem_soc" in facts.components or "mitre-d3fend" in facts.requested_frameworks:
            queries.extend(["D3-NTA", "D3-OSM", "SI-4", "AU-6", "AC-6", "IR-4"])
        if "iso-42001" in facts.requested_frameworks or facts.annex_iii_domain != "none":
            queries.append("ISO/IEC 42001")
        if "T-07" in {t.threat_id for t in threats}:
            queries.extend(["AML.M0020", "LLM01", "LLM05", "LLM09"])

    return ReasoningResult(
        fact_sheet=facts,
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
        focused_referentiels=focused_refs,
    )


_TRAINING_DEV_MEASURE_RE = re.compile(
    r"\b(collaborative\s+model\s+development|training\s+data\s+sanit|model\s+training|pre-?training|fine-?tuning\s+pipeline)\b",
    re.I,
)


def is_node_excluded_by_reasoning(node: NodeBase, reasoning: ReasoningResult | None) -> bool:
    """Filtre dur Couche 3 : écarte les articles AI Act hors conditions, les référentiels hors sujet
    sur une question réglementaire pure et les mesures d'entraînement pour un déployeur."""
    if reasoning is None:
        return False
    src = node.provenance.source_id
    sref = (node.provenance.source_ref or "").strip()

    # 0. Sur une question purement réglementaire (ex. amendes/dates AI Act), écarter le bruit cyber hors sujet
    if reasoning.focused_referentiels and not node.id.startswith("concept:") and src not in reasoning.focused_referentiels:
        return True

    if src == "ai-act":
        # 1. Exclusions explicites d'alinéas (ex: Art. 50(5) deepfake, Art. 50(6) presse, Art. 26(11) autorité publique)
        for ex_ref in reasoning.excluded_article_refs:
            if sref.startswith(ex_ref):
                return True
        # 2. Exclusions par numéro d'article (ex: Art. 8-27 hors Annexe III, Art. 53-55 hors GPAI)
        m = re.search(r"Art\.\s*(\d+)", sref)
        if m:
            art_num = int(m.group(1))
            if art_num in reasoning.excluded_article_nums:
                return True

    # 3. Exclure les mesures d'entraînement / développement collaboratif de modèle pour un déployeur d'API
    if reasoning.exclude_model_training_measures and node.family.value == "VoletDefense":
        blob = f"{node.label_fr} {node.label_en or ''} {node.definition or ''}"
        if _TRAINING_DEV_MEASURE_RE.search(blob):
            return True

    return False
