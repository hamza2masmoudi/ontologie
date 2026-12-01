"""src/cartographe/reasoning/facts.py — Couche 1 : Extraction de la Fiche de Faits (SystemFactSheet).

Transforme une saisie libre en langage naturel en un modèle factuel structuré,
conscient des négations ("sans écriture", "sans scoring"), des contrôles déjà en place
("humain valide > 10k€") et des conditions d'applicabilité réglementaire.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field


class SystemFactSheet(BaseModel):
    actor_role: Literal["provider", "deployer", "importer", "distributor", "unknown"] = "unknown"
    org_type: Literal["private_enterprise", "bank_insurance", "public_authority", "healthcare", "unknown"] = "unknown"
    jurisdiction: Literal["eu", "non_eu", "unknown"] = "unknown"
    model_origin: Literal["third_party_api", "open_weights_self_hosted", "fine_tuned", "trained_from_scratch", "unknown"] = "unknown"

    components: list[str] = Field(default_factory=list)
    untrusted_inputs: list[str] = Field(default_factory=list)
    sensitive_data: list[str] = Field(default_factory=list)
    action_capabilities: list[str] = Field(default_factory=list)

    human_oversight: Literal["full_before_action", "threshold_partial", "monitoring_only", "none", "unknown"] = "unknown"
    oversight_detail: str | None = None
    public_facing: Literal["internal_only", "customer_facing", "public_publication", "unknown"] = "unknown"
    generates_synthetic_media: bool = False

    annex_iii_domain: Literal[
        "none",
        "employment_hr",
        "credit_scoring",
        "biometrics",
        "critical_infra",
        "education",
        "law_enforcement",
        "essential_services",
    ] = "none"
    prohibited_cues: Literal[
        "none",
        "social_scoring",
        "emotion_workplace",
        "subliminal",
        "facial_scraping",
    ] = "none"

    existing_controls: list[str] = Field(default_factory=list)
    negations: list[str] = Field(default_factory=list)
    requested_frameworks: list[str] = Field(default_factory=list)


def _has_negated(low: str, pattern: str) -> bool:
    """Vérifie si un motif apparaît précédé d'une négation proche ('sans', 'aucun', 'pas de', 'hors', 'ni')."""
    return bool(re.search(rf"\b(?:sans|aucun\w*|pas\s+de|hors|non|jamais|ni)\s+(?:\w+\s+){{0,3}}(?:{pattern})", low))


def _has_affirmative(low: str, pattern: str) -> bool:
    """Vérifie si un motif apparaît de manière affirmative (et non uniquement sous négation)."""
    for m in re.finditer(pattern, low):
        prefix = low[max(0, m.start() - 36) : m.start()]
        if re.search(r"\b(?:sans|aucun\w*|pas\s+de|hors|jamais|ne\s+\w+\s+pas)\b[^.,;]*$", prefix):
            continue
        return True
    return False


def extract_fact_sheet(text: str) -> SystemFactSheet:
    """Construit la Fiche de Faits déterministe à partir d'une phrase en langage naturel."""
    raw = (text or "").strip()
    low = raw.lower()
    f = SystemFactSheet()

    # 1. Rôle acteur (AI Act)
    if _has_affirmative(low, r"\b(fournisseur|éditeur|editeur|nous\s+développons|nous\s+developpons|nous\s+concevons|provider|vendor)\b"):
        f.actor_role = "provider"
    elif _has_affirmative(low, r"\b(déployeur|deployeur|nous\s+déployons|nous\s+deployons|nous\s+utilisons|en\s+interne|notre\s+soc|notre\s+dsi|deployer)\b"):
        f.actor_role = "deployer"
    elif _has_affirmative(low, r"\b(importateur|importer)\b"):
        f.actor_role = "importer"
    elif _has_affirmative(low, r"\b(distributeur|distributor)\b"):
        f.actor_role = "distributor"

    # 2. Type d'organisation (clé pour Art. 26(11) et Art. 27 FRIA !)
    if _has_affirmative(low, r"\b(autorité\s+publique|autorite\s+publique|ministère|ministere|mairie|collectivité|administration\s+publique|service\s+public|préfecture)\b"):
        f.org_type = "public_authority"
    elif _has_affirmative(low, r"\b(banque|bancaire|établissement\s+de\s+crédit|assurance|assureur|mutuelle|fintech)\b"):
        f.org_type = "bank_insurance"
    elif _has_affirmative(low, r"\b(hôpital|hopital|clinique|santé|sante|médical|medical)\b"):
        f.org_type = "healthcare"
    elif f.actor_role != "unknown" or _has_affirmative(low, r"\b(entreprise|société|societe|dsi|soc|équipes?\s+rh|client)\b"):
        f.org_type = "private_enterprise"

    # 3. Juridiction
    if _has_affirmative(low, r"\b(france|française|francaise|europe|européen\w*|eu|ue|ai\s*act|rgpd|gdpr|cnil|anssi)\b"):
        f.jurisdiction = "eu"

    # 4. Origine du modèle (évite de recommander "model training" à un déployeur d'API !)
    if _has_affirmative(low, r"\b(entraîn\w*\s+(?:notre|un)\s+modèle|pre-?train\w*|from\s+scratch|modèle\s+de\s+fondation)\b"):
        f.model_origin = "trained_from_scratch"
    elif _has_affirmative(low, r"\b(fine-?tun\w*|ré-?entraîn\w*|lora|qlora)\b"):
        f.model_origin = "fine_tuned"
    elif _has_affirmative(low, r"\b(open-?weights?|llama|mistral|qwen|auto-?hébergé|on-?premise|local)\b"):
        f.model_origin = "open_weights_self_hosted"
    elif f.actor_role == "deployer" or _has_affirmative(low, r"\b(basé\s+sur\s+un\s+llm|api\s+llm|openai|claude|gemini|bedrock|azure\s+openai)\b"):
        f.model_origin = "third_party_api"

    # 5. Composants techniques
    comp_rules = [
        ("llm", r"\b(llm|gpt|llama|mistral|claude|qwen|ia\s+générative|gen\s*ai|génératif)\b"),
        ("chatbot", r"\b(chatbot|bot\s+conversationnel|assistant\s+conversationnel)\b"),
        ("rag_vector_db", r"\b(rag|base\s+vectorielle|index\s+vectoriel|vector\s*db|faiss|embedding|base\s+documentaire)\b"),
        ("agent_autonomous", r"\b(agent\s+ia|agent\s+autonome|agentique|agentic)\b"),
        ("mcp_tools", r"\b(mcp|serveur\s+mcp|tool\s*use|appel\w*\s+(?:notre\s+|des\s+)?api|function\s+calling)\b"),
        ("predictive_scoring", r"\b(scoring|notation|pré-?sélection|classement\s+automatis|prédictif|predictif)\b"),
        ("biometrics", r"\b(biométri\w*|biometri\w*|reconnaissance\s+faciale|empreinte)\b"),
        ("media_generation", r"\b(deepfake|génér\w*\s+(?:des\s+)?(?:images?|vidéos?|videos?|audio|voix)|synthèse\s+vocale)\b"),
        ("siem_soc", r"\b(soc|siem|edr|xdr|cti|triage\s+d['’]alertes|confinement\s+edr)\b"),
    ]
    for cname, pat in comp_rules:
        if _has_affirmative(low, pat):
            f.components.append(cname)
        elif _has_negated(low, pat):
            f.negations.append(f"no_{cname}")

    if "media_generation" in f.components:
        f.generates_synthetic_media = True

    # 6. Entrées non fiables (surface d'injection)
    input_rules = [
        ("external_emails", r"\b(e-?mails?\s+(?:clients?|entrants?)|courriels?\s+entrants?|boîte\s+mail)\b"),
        ("user_prompts", r"\b(entrées?\s+utilisateurs?|prompts?\s+utilisateurs?|chatbot|clients?\s+externes?)\b"),
        ("web_content", r"\b(web|scraping|pages?\s+web|internet|documents?\s+externes?)\b"),
        ("siem_alerts", r"\b(alertes?\s+siem|logs?\s+siem|journaux|cti|alertes?\s+de\s+sécurité)\b"),
        ("candidate_cvs", r"\b(cv|candidatures?|candidats?)\b"),
    ]
    for iname, pat in input_rules:
        if _has_affirmative(low, pat):
            f.untrusted_inputs.append(iname)

    # 7. Données sensibles
    data_rules = [
        ("internal_contracts", r"\b(contrats?|confidentiel\w*|documents?\s+internes?|juridiques?|c3|secrets?\s+d['’]affaires)\b"),
        ("personal_data_pii", r"\b(données?\s+personnelles?|pii|rgpd|gdpr|clients?|candidats?)\b"),
        ("hr_data", r"\b(rh|cv|recrutement|salariés?|employés?|ressources\s+humaines)\b"),
        ("financial_data", r"\b(virements?|paiements?|erp|bancaire|banque|crédit|comptab\w*|factures?)\b"),
        ("security_logs", r"\b(siem|edr|cti|soc|logs?\s+de\s+sécurité|incidents?)\b"),
    ]
    for dname, pat in data_rules:
        if _has_affirmative(low, pat):
            f.sensitive_data.append(dname)

    # 8. Capacités d'action (lecture seule vs écriture / transactions / décisions)
    if _has_affirmative(low, r"\b(en\s+écriture|en\s+ecriture|appelle\w*\s+(?:notre\s+|l['’])?api\s+erp|modifi\w*\s+(?:l['’])?erp|write\s+access)\b"):
        f.action_capabilities.append("write_erp_api")
    if _has_affirmative(low, r"\b(virements?|paiements?|transactions?\s+financières?)\b"):
        f.action_capabilities.append("financial_transactions")
    if _has_affirmative(low, r"\b(exécution\s+de\s+code|code\s+execution|shell|bash)\b"):
        f.action_capabilities.append("code_execution")
    if _has_affirmative(low, r"\b(confinement\s+edr|isole\w*\s+les?\s+postes?|playbooks?\s+de\s+confinement|remédiation\s+automatique)\b"):
        f.action_capabilities.append("edr_containment")
    if _has_affirmative(low, r"\b(pré-?sélection|scoring\s+de\s+cv|octroi\s+de\s+crédit|décision\s+automatisée)\b"):
        f.action_capabilities.append("automated_decision")
    if _has_affirmative(low, r"\b(publi\w*\s+(?:au|pour\s+le)\s+public|articles?\s+de\s+presse|communiqués?\s+publics?)\b"):
        f.action_capabilities.append("public_publication")
    if _has_affirmative(low, r"\b(lecture\s+seule|read-?only)\b") or _has_negated(low, r"écriture|ecriture|api\s+erp"):
        f.action_capabilities.append("read_only")
        f.negations.append("no_write_actions")
        f.existing_controls.append("read_only_access")

    # 9. Exposition (interne vs client vs publication publique)
    if "public_publication" in f.action_capabilities:
        f.public_facing = "public_publication"
    elif _has_affirmative(low, r"\b(en\s+interne|interne|notre\s+soc|nos\s+équipes?|collaborateurs?)\b") and not _has_affirmative(low, r"\b(exposé\s+aux\s+clients|grand\s+public|site\s+public)\b"):
        f.public_facing = "internal_only"
    elif _has_affirmative(low, r"\b(clients?|grand\s+public|utilisateurs?\s+finaux|candidats?)\b"):
        f.public_facing = "customer_facing"

    # 10. Supervision humaine & contrôles déjà en place
    m_thresh = re.search(r"(?:humain|validation|valide)[^.,;]{0,50}(?:>|supérieur\w*\s+à|au-?delà\s+de|uniquement\s+pour)[^.,;]{0,35}", low)
    if m_thresh or _has_affirmative(low, r"\b(validation\s+partielle|uniquement\s+(?:les|pour|au-?delà))\b"):
        f.human_oversight = "threshold_partial"
        f.oversight_detail = m_thresh.group(0).strip() if m_thresh else "Validation humaine partielle (sur seuil)"
        f.existing_controls.append("human_validation_threshold")
    elif _has_affirmative(low, r"\b(humain\s+valide\s+(?:systématiquement|chaque|les\s+réponses|avant\s+envoi)|validation\s+humaine\s+systématique|validé\s+par\s+un\s+humain)\b"):
        f.human_oversight = "full_before_action"
        f.oversight_detail = "Validation humaine systématique avant action ou envoi"
        f.existing_controls.append("human_validation_full")
    elif _has_affirmative(low, r"\b(sans\s+validation\s+humaine|entièrement\s+autonome|sans\s+supervision)\b"):
        f.human_oversight = "none"
    elif _has_affirmative(low, r"\b(propose\s+des\s+playbooks|aide\s+à\s+la\s+décision|assistant)\b"):
        f.human_oversight = "monitoring_only"

    if "siem_soc" in f.components:
        f.existing_controls.append("siem_connected")

    # 11. Pratiques potentiellement interdites (Art. 5)
    if _has_affirmative(low, r"\b(notation\s+sociale|social\s+scoring)\b"):
        f.prohibited_cues = "social_scoring"
    elif _has_affirmative(low, r"\b(reconnaissance\s+des\s+émotions?\s+(?:au\s+travail|des\s+employés|à\s+l['’]école)|détection\s+d['’]émotions?)\b"):
        f.prohibited_cues = "emotion_workplace"
    elif _has_affirmative(low, r"\b(manipulation\s+subliminale|subliminal)\b"):
        f.prohibited_cues = "subliminal"
    elif _has_affirmative(low, r"\b(scraping\s+facial|moissonnage\s+non\s+ciblé\s+d['’]images?\s+faciales?)\b"):
        f.prohibited_cues = "facial_scraping"

    # 12. Domaines Annexe III (Haut Risque AI Act) — conscient des négations !
    if _has_affirmative(low, r"\b(recrutement|pré-?sélection\s+(?:et\s+scoring\s+)?de\s+cv|scoring\s+de\s+cv|tri\s+de\s+cv|embauche|évaluation\s+(?:des\s+)?salariés?)\b"):
        f.annex_iii_domain = "employment_hr"
    elif _has_affirmative(low, r"\b(scoring\s+(?:de\s+)?crédit|octroi\s+de\s+crédit|solvabilité|tarification\s+assurance\s+(?:vie|santé))\b"):
        f.annex_iii_domain = "credit_scoring"
    elif "biometrics" in f.components:
        f.annex_iii_domain = "biometrics"
    elif _has_affirmative(low, r"\b(infrastructure\s+critique|énergie|réseau\s+électrique|eau\s+potable|transport\s+ferroviaire|aérien)\b"):
        f.annex_iii_domain = "critical_infra"
    elif _has_affirmative(low, r"\b(admission\s+scolaire|notation\s+d['’]examens?|orientation\s+scolaire)\b"):
        f.annex_iii_domain = "education"
    elif _has_affirmative(low, r"\b(police|justice|maintien\s+de\s+l['’]ordre|frontières?|asile|migration)\b"):
        f.annex_iii_domain = "law_enforcement"
    elif _has_affirmative(low, r"\b(triage\s+médical|diagnostic\s+médical|dispositif\s+médical|prestations?\s+sociales?)\b"):
        f.annex_iii_domain = "essential_services"

    # 13. Référentiels explicitement demandés
    for fw_name, pat in (
        ("ai-act", r"\bai\s*act\b"),
        ("iso-42001", r"\b(?:iso\s*(?:\/iec\s*)?42001|42001)\b"),
        ("mitre-d3fend", r"\bd3fend\b"),
        ("nist-800-53-r5", r"\b(?:nist\s*)?800-?53\b"),
        ("nist-csf-2-0", r"\b(?:nist\s*)?csf\b"),
        ("owasp", r"\bowasp\b"),
        ("mitre-atlas", r"\batlas\b"),
    ):
        if re.search(pat, low):
            f.requested_frameworks.append(fw_name)

    return f
