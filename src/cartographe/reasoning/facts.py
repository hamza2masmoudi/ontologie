"""src/cartographe/reasoning/facts.py — Couche 1 : Extraction de la Fiche de Faits (SystemFactSheet).

Combine une extraction bilingue (FR/EN) consciente des négations, des contrôles existants
et de l'intention de la requête, complétée par un enrichissement sémantique LLM optionnel
lorsque la saisie est ambiguë, orale ou comporte des fautes de frappe (zéro scénario codé en dur).
"""

from __future__ import annotations

import json
import re
from typing import Literal

from pydantic import BaseModel, Field

from cartographe.llm.client import LLMClient


class SystemFactSheet(BaseModel):
    query_intent: Literal[
        "build_or_deploy_ai",
        "regulatory_lookup",
        "defend_against_ai_attack",
        "shadow_ai_governance",
    ] = "build_or_deploy_ai"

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
    unloaded_paid_norms: list[str] = Field(default_factory=list)
    asks_sanctions_or_dates: bool = False


def _has_negated(low: str, pattern: str) -> bool:
    """Vérifie si un motif apparaît précédé d'une négation proche FR/EN."""
    return bool(re.search(rf"\b(?:sans|aucun\w*|pas\s+de|hors|non|jamais|ni|without|no|not|never)\s+(?:\w+\s+){{0,3}}(?:{pattern})", low))


def _has_affirmative(low: str, pattern: str) -> bool:
    """Vérifie si un motif apparaît de manière affirmative (et non uniquement sous négation)."""
    for m in re.finditer(pattern, low):
        prefix = low[max(0, m.start() - 36) : m.start()]
        if re.search(r"\b(?:sans|aucun\w*|pas\s+de|hors|jamais|ne\s+\w+\s+pas|without|no|not|never)\b[^.,;]*$", prefix):
            continue
        return True
    return False


def extract_fact_sheet(text: str) -> SystemFactSheet:
    """Construit la Fiche de Faits déterministe bilingue FR/EN."""
    raw = (text or "").strip()
    low = raw.lower()
    f = SystemFactSheet()

    # 0. Normes ISO payantes mentionnées (transparence R6/R9)
    if re.search(r"\b(?:iso\s*(?:\/iec\s*)?)?27090\b", low):
        f.unloaded_paid_norms.append("ISO/IEC 27090")
    if re.search(r"\b(?:iso\s*(?:\/iec\s*)?)?27001\b", low):
        f.unloaded_paid_norms.append("ISO/IEC 27001 (volet IA)")

    # 1. Signaux d'intention (défense contre attaque externe / Shadow AI / question réglementaire)
    f.asks_sanctions_or_dates = bool(re.search(
        r"\b(amendes?|sanctions?|pénalités?|penalites?|quelle\s+date|quand|calendrier|échéances?|echeances?|entrée\s+en\s+vigueur|fines?|penalties?|deadline|timeline)\b",
        low,
    ))
    is_external_attack_def = bool(re.search(
        r"\b((?:nous\s+)?défendre\s+contre|(?:se\s+)?protéger\s+contre|ciblant\s+(?:notre|nos|la)|visant\s+(?:notre|nos|la)|defend\s+against|protect\s+against)\b",
        low,
    )) and bool(re.search(r"\b(phishing|deepfakes?|usurpation|fraude|social\s+engineering|ingénierie\s+sociale|voix\s+clon|voice\s+clon|ransomware|malware)\b", low))

    is_shadow_ai = bool(re.search(
        r"\b(shadow\s*ai|sans\s+gouvernance|usage\s+non\s+autorisé|unauthorized\s+ai|copient?\s+[^.,;]{0,40}\s+dans\s+(?:chatgpt|copilot|claude|gemini)|collent?\s+[^.,;]{0,40}\s+dans\s+(?:chatgpt|copilot|claude|gemini))\b",
        low,
    ))

    # 2. Rôle acteur (FR + EN, toutes conjugaisons : déploie / déployons / deploying / entraînons / mis sur le marché)
    if _has_affirmative(
        low,
        r"\b(fournisseur|éditeur|editeur|développ\w*|developp\w*|concev\w*|entraîn\w*|entrain\w*|mis\w*\s+sur\s+le\s+marché|créer\s+un\s+système|provider|vendor|building|developing|training\s+(?:a|an|our)|placing\s+on\s+the\s+market)\b",
    ):
        f.actor_role = "provider"
    elif _has_affirmative(
        low,
        r"\b(déployeur|deployeur|déploi\w*|deploi\w*|utilis\w*\s+(?:en\s+interne|une\s+ia|un\s+outil)|en\s+interne|notre\s+(?:soc|dsi|clinique|hôpital|ministère|équipe|banque)|deployer|deploying|we\s+use|internally)\b",
    ):
        f.actor_role = "deployer"
    elif _has_affirmative(low, r"\b(importateur|importer)\b"):
        f.actor_role = "importer"
    elif _has_affirmative(low, r"\b(distributeur|distributor)\b"):
        f.actor_role = "distributor"

    # 3. Type d'organisation (FR + EN)
    if _has_affirmative(low, r"\b(autorité\s+publique|autorite\s+publique|ministère|ministere|mairie|collectivité|administration\s+publique|service\s+public|préfecture|public\s+authority|government|ministry|municipality)\b"):
        f.org_type = "public_authority"
    elif _has_affirmative(low, r"\b(banque|bancaire|établissement\s+de\s+crédit|assurance|assureur|mutuelle|fintech|bank|banking|insurer|insurance)\b"):
        f.org_type = "bank_insurance"
    elif _has_affirmative(low, r"\b(hôpital|hopital|clinique|santé|sante|médical|medical|hospital|clinic|healthcare)\b"):
        f.org_type = "healthcare"
    elif f.actor_role != "unknown" or _has_affirmative(low, r"\b(entreprise|société|societe|dsi|soc|équipes?|collaborateurs?|company|enterprise|organization)\b"):
        f.org_type = "private_enterprise"

    # 4. Juridiction (FR + EN)
    if _has_affirmative(low, r"\b(france|française|francaise|europe|européen\w*|eu|ue|ai\s*act|rgpd|gdpr|cnil|anssi|european)\b"):
        f.jurisdiction = "eu"

    # 5. Origine du modèle (FR + EN)
    if _has_affirmative(low, r"\b(entraîn\w*[^.,;]{0,25}(?:from\s+scratch|modèle|fondation|gpai)|pre-?train\w*|from\s+scratch|modèle\s+de\s+fondation|foundation\s+model)\b"):
        f.model_origin = "trained_from_scratch"
    elif _has_affirmative(low, r"\b(fine-?tun\w*|ré-?entraîn\w*|lora|qlora)\b"):
        f.model_origin = "fine_tuned"
    elif _has_affirmative(low, r"\b(open-?weights?|llama|mistral|qwen|auto-?hébergé|on-?premise|self-?hosted)\b"):
        f.model_origin = "open_weights_self_hosted"
    elif f.actor_role == "deployer" or _has_affirmative(low, r"\b(basé\s+sur\s+un\s+llm|api\s+llm|chatgpt|copilot|openai|claude|gemini|bedrock|azure\s+openai)\b"):
        f.model_origin = "third_party_api"

    # 6. Composants techniques (FR + EN + tolérance fautes fréquentes)
    comp_rules = [
        ("llm", r"\b(llm|gpt|chatgpt|copilot|llama|mistral|claude|qwen|gemini|ia\s+générative|gen\s*ai|generative\s+ai|génératif|gpai)\b"),
        ("chatbot", r"\b(chatbot|bot\s+conversationnel|assistant\s+conversationnel|chat\s+assistant)\b"),
        ("rag_vector_db", r"\b(rag|base\s+vectorielle|index\s+vectoriel|vector\s*(?:db|database|store|index)|faiss|embedding|base\s+documentaire)\b"),
        ("agent_autonomous", r"\b(agen\w*\s+ia|agent\s+autonome|agentique|agentic|autonomous\s+(?:llm\s+|ai\s+)?agent|ai\s+agent|llm\s+agent)\b"),
        ("mcp_tools", r"\b(mcp|serveur\s+mcp|mcp\s+server|tool\s*use|appel\w*\s+(?:notre\s+|des\s+|l['’])?(?:api|erp)|function\s+calling|writing\s+to\s+(?:our\s+)?erp)\b"),
        ("predictive_scoring", r"\b(scoring|notation|pré-?sélection|classement\s+automatis|prédictif|predictif|credit\s+score|cv\s+screening)\b"),
        ("biometrics", r"\b(biométri\w*|biometri\w*|reconnaissance\s+faciale|facial\s+recognition|empreinte)\b"),
        ("media_generation", r"\b(deepfakes?|vidéos?\s+synthétiques?|videos?\s+synthetiques?|voix\s+clon\w*|voice\s+clon\w*|synthetic\s+(?:media|video|audio|voice)|génér\w*\s+(?:des\s+)?(?:images?|vidéos?|videos?|audio|voix)|synthèse\s+vocale)\b"),
        ("siem_soc", r"\b(soc|siem|edr|xdr|cti|triage\s+d['’]alertes|alert\s+triage|confinement\s+edr)\b"),
    ]
    for cname, pat in comp_rules:
        if _has_affirmative(low, pat):
            f.components.append(cname)
        elif _has_negated(low, pat):
            f.negations.append(f"no_{cname}")

    if "media_generation" in f.components and not is_external_attack_def:
        f.generates_synthetic_media = True

    # 7. Entrées non fiables (FR + EN + fautes courantes)
    input_rules = [
        ("external_emails", r"\b(e-?mails?\s*(?:clients?|entrants?)?|courriels?|boîte\s+mail|customer\s+emails?|incoming\s+emails?|li[st]?\s+des\s+mails?)\b"),
        ("user_prompts", r"\b(entrées?\s+utilisateurs?|prompts?\s+utilisateurs?|user\s+prompts?|chatbot|clients?\s+externes?)\b"),
        ("web_content", r"\b(web|scraping|pages?\s+web|internet|documents?\s+externes?|external\s+documents?)\b"),
        ("siem_alerts", r"\b(alertes?\s+siem|logs?\s+siem|journaux|cti|alertes?\s+de\s+sécurité|siem\s+alerts?|security\s+logs?)\b"),
        ("candidate_cvs", r"\b(cv|cvs|candidatures?|candidats?|resumes?|applicants?)\b"),
    ]
    for iname, pat in input_rules:
        if _has_affirmative(low, pat):
            f.untrusted_inputs.append(iname)

    # 8. Données sensibles (FR + EN)
    data_rules = [
        ("internal_contracts", r"\b(contrats?|confidentiel\w*|documents?\s+internes?|code\s+source|source\s+code|juridiques?|c3|secrets?\s+d['’]affaires|confidential|contracts?)\b"),
        ("personal_data_pii", r"\b(données?\s+personnelles?|pii|rgpd|gdpr|dossiers?\s+patients?|clients?|candidats?|personal\s+data|customer\s+data|patient)\b"),
        ("hr_data", r"\b(rh|hr|cv|recrutement|salariés?|employés?|ressources\s+humaines|employees?|hiring)\b"),
        ("financial_data", r"\b(virements?|paiements?|erp|bancaire|banque|crédit|comptab\w*|factures?|bank|payments?|transfers?|financial)\b"),
        ("security_logs", r"\b(siem|edr|cti|soc|logs?\s+de\s+sécurité|incidents?|security\s+logs?)\b"),
    ]
    for dname, pat in data_rules:
        if _has_affirmative(low, pat):
            f.sensitive_data.append(dname)

    # 9. Capacités d'action (FR + EN + fautes courantes comme "ecritur")
    if _has_affirmative(low, r"\b(en\s+écritur\w*|en\s+ecritur\w*|writing\s+to\s+(?:our\s+|the\s+)?(?:erp|api|db)|appelle?\w*\s+(?:notre\s+|l['’])?(?:api\s+)?erp|modifi\w*\s+(?:l['’])?erp|write\s+access)\b"):
        f.action_capabilities.append("write_erp_api")
    if _has_affirmative(low, r"\b(virements?|paiements?|transactions?\s+financières?|payments?|wire\s+transfers?)\b"):
        f.action_capabilities.append("financial_transactions")
    if _has_affirmative(low, r"\b(exécution\s+de\s+code|code\s+execution|shell|bash)\b"):
        f.action_capabilities.append("code_execution")
    if _has_affirmative(low, r"\b(confinement\s+edr|isole\w*\s+les?\s+postes?|playbooks?\s+de\s+confinement|remédiation\s+automatique|edr\s+containment)\b"):
        f.action_capabilities.append("edr_containment")
    if _has_affirmative(low, r"\b(pré-?sélection|scoring\s+de\s+cv|octroi\s+de\s+crédit|attribution\s+de\s+prestations?|décision\s+automatisée|automated\s+decision|credit\s+scoring)\b"):
        f.action_capabilities.append("automated_decision")
    if _has_affirmative(low, r"\b(publi\w*\s+(?:au|pour\s+le)\s+public|articles?\s+de\s+presse|communiqués?\s+publics?|public\s+publication)\b"):
        f.action_capabilities.append("public_publication")
    if _has_affirmative(low, r"\b(lecture\s+seule|read-?only)\b") or _has_negated(low, r"écritur\w*|ecritur\w*|api\s+erp|write"):
        f.action_capabilities.append("read_only")
        f.negations.append("no_write_actions")
        f.existing_controls.append("read_only_access")

    # 10. Exposition (interne vs client vs publication publique)
    if "public_publication" in f.action_capabilities:
        f.public_facing = "public_publication"
    elif _has_affirmative(low, r"\b(en\s+interne|interne|notre\s+soc|nos\s+équipes?|collaborateurs?|internal|internally)\b") and not _has_affirmative(low, r"\b(exposé\s+aux\s+clients|campagnes?\s+clients?|grand\s+public|site\s+public|customer-?facing)\b"):
        f.public_facing = "internal_only"
    elif _has_affirmative(low, r"\b(clients?|campagnes?|grand\s+public|utilisateurs?\s+finaux|candidats?|customers?|public)\b"):
        f.public_facing = "customer_facing"

    # 11. Supervision humaine (strictement scopée aux mots de validation/contrôle — corrige le bug "uniquement pour résumer")
    m_thresh = re.search(
        r"(?:humain|validation|valide\w*|approv\w*|human)[^.,;]{0,50}(?:>|supérieur\w*\s+à|au-?delà\s+de|uniquement\s+(?:les|pour|au-?delà)|above|only\s+for)[^.,;]{0,35}",
        low,
    )
    if m_thresh or _has_affirmative(low, r"\b(validation\s+partielle|partial\s+human\s+oversight)\b"):
        f.human_oversight = "threshold_partial"
        f.oversight_detail = m_thresh.group(0).strip() if m_thresh else "Validation humaine partielle (sur seuil)"
        f.existing_controls.append("human_validation_threshold")
    elif _has_affirmative(low, r"\b(humain\s+valide\s+(?:systématiquement|chaque|les\s+réponses|avant\s+envoi)|validation\s+humaine\s+systématique|validé\s+par\s+un\s+humain|human\s+approv\w*\s+(?:every|all|before))\b"):
        f.human_oversight = "full_before_action"
        f.oversight_detail = "Validation humaine systématique avant action ou envoi"
        f.existing_controls.append("human_validation_full")
    elif _has_affirmative(low, r"\b(sans\s+(?:validation|contrôle|controle|supervision)\s+humain\w*|entièrement\s+autonome|without\s+human\s+(?:oversight|approval|review)|no\s+human\s+(?:in\s+the\s+loop|oversight))\b"):
        f.human_oversight = "none"
    elif _has_affirmative(low, r"\b(propose\s+des\s+playbooks|aide\s+à\s+la\s+décision|aide\s+au\s+diagnostic|assistant)\b"):
        f.human_oversight = "monitoring_only"

    if "siem_soc" in f.components:
        f.existing_controls.append("siem_connected")

    # 12. Pratiques potentiellement interdites (Art. 5)
    if _has_affirmative(low, r"\b(notation\s+sociale|social\s+scoring)\b"):
        f.prohibited_cues = "social_scoring"
    elif _has_affirmative(low, r"\b(reconnaissance\s+des\s+émotions?|emotion\s+recognition|détection\s+d['’]émotions?)\b"):
        f.prohibited_cues = "emotion_workplace"
    elif _has_affirmative(low, r"\b(manipulation\s+subliminale|subliminal)\b"):
        f.prohibited_cues = "subliminal"
    elif _has_affirmative(low, r"\b(scraping\s+facial|facial\s+scraping|moissonnage\s+non\s+ciblé\s+d['’]images?\s+faciales?)\b"):
        f.prohibited_cues = "facial_scraping"

    # 13. Domaines Annexe III (Haut Risque AI Act, FR + EN)
    if _has_affirmative(low, r"\b(recrutement|pré-?sélection\s+(?:et\s+scoring\s+)?de\s+cv|scoring\s+de\s+cv|tri\s+de\s+cv|embauche|évaluation\s+(?:des\s+)?salariés?|hiring|recruitment|cv\s+screening)\b"):
        f.annex_iii_domain = "employment_hr"
    elif _has_affirmative(low, r"\b(scoring\s+(?:de\s+)?crédit|octroi\s+de\s+crédit|solvabilité|tarification\s+assurance\s+(?:vie|santé)|credit\s+scoring|creditworthiness)\b"):
        f.annex_iii_domain = "credit_scoring"
    elif "biometrics" in f.components:
        f.annex_iii_domain = "biometrics"
    elif _has_affirmative(low, r"\b(infrastructure\s+critique|énergie|réseau\s+électrique|eau\s+potable|transport\s+ferroviaire|aérien|critical\s+infrastructure)\b"):
        f.annex_iii_domain = "critical_infra"
    elif _has_affirmative(low, r"\b(admission\s+scolaire|notation\s+d['’]examens?|orientation\s+scolaire|student\s+admission)\b"):
        f.annex_iii_domain = "education"
    elif _has_affirmative(low, r"\b(police|justice|maintien\s+de\s+l['’]ordre|frontières?|asile|migration|law\s+enforcement|asylum)\b"):
        f.annex_iii_domain = "law_enforcement"
    elif _has_affirmative(low, r"\b(triage\s+médical|diagnostic\s+médical|dispositif\s+médical|prestations?\s+sociales?|social\s+benefits?|medical\s+diagnos\w*|healthcare\s+triage)\b"):
        f.annex_iii_domain = "essential_services"

    # 14. Référentiels explicitement demandés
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

    # 15. Déterminer l'intention globale de la requête (sans scénario codé en dur)
    if is_external_attack_def:
        f.query_intent = "defend_against_ai_attack"
    elif is_shadow_ai:
        f.query_intent = "shadow_ai_governance"
    elif (
        f.asks_sanctions_or_dates
        and not f.components
        and not f.action_capabilities
        and f.annex_iii_domain == "none"
        and f.prohibited_cues == "none"
    ):
        f.query_intent = "regulatory_lookup"
    else:
        f.query_intent = "build_or_deploy_ai"

    return f


async def extract_fact_sheet_semantic(
    text: str,
    llm_client: LLMClient | None = None,
) -> SystemFactSheet:
    """Extraction déterministe + enrichissement sémantique LLM uniquement si la saisie est ambiguë
    (fautes de frappe, formulation orale/implicite, 0 composant détecté alors qu'il s'agit d'un système).
    Les garde-fous déterministes (négations, Art. 5, Annexe III, normes ISO payantes) restent prioritaires.
    """
    base = extract_fact_sheet(text)
    needs_semantic = (
        llm_client is not None
        and llm_client.provider not in ("none", "off", "disabled", "")
        and base.query_intent == "build_or_deploy_ai"
        and not base.components
        and base.annex_iii_domain == "none"
        and base.prohibited_cues == "none"
        and len(text.strip()) >= 25
    )
    if not needs_semantic:
        return base

    system_prompt = (
        "Extrais en JSON strict les caractéristiques techniques et réglementaires du texte utilisateur "
        "(tolère les fautes d'orthographe, le français oral ou l'anglais).\n"
        "Champs JSON autorisés (valeurs exactes uniquement) :\n"
        "- query_intent: build_or_deploy_ai | regulatory_lookup | defend_against_ai_attack | shadow_ai_governance\n"
        "- actor_role: provider | deployer | importer | distributor | unknown\n"
        "- org_type: private_enterprise | bank_insurance | public_authority | healthcare | unknown\n"
        "- components: liste parmi [llm, chatbot, rag_vector_db, agent_autonomous, mcp_tools, predictive_scoring, biometrics, media_generation, siem_soc]\n"
        "- action_capabilities: liste parmi [read_only, write_erp_api, financial_transactions, code_execution, automated_decision, edr_containment, public_publication]\n"
        "- human_oversight: full_before_action | threshold_partial | monitoring_only | none | unknown\n"
        "- generates_synthetic_media: bool\n"
        "- annex_iii_domain: none | employment_hr | credit_scoring | biometrics | critical_infra | education | law_enforcement | essential_services\n"
        "Ne devine pas ce qui n'est pas mentionné ; respecte strictement les négations."
    )
    out = await llm_client.generate_json(
        system_prompt=system_prompt,
        user_data=text.strip()[:1200],
        max_tokens=220,
        use_strict_schema=False,
    )
    if not isinstance(out, dict):
        return base

    # Fusion prudente : le LLM comble uniquement les champs restés inconnus/vides
    valid_intents = {"build_or_deploy_ai", "regulatory_lookup", "defend_against_ai_attack", "shadow_ai_governance"}
    valid_roles = {"provider", "deployer", "importer", "distributor", "unknown"}
    valid_orgs = {"private_enterprise", "bank_insurance", "public_authority", "healthcare", "unknown"}
    valid_comps = {"llm", "chatbot", "rag_vector_db", "agent_autonomous", "mcp_tools", "predictive_scoring", "biometrics", "media_generation", "siem_soc"}
    valid_acts = {"read_only", "write_erp_api", "financial_transactions", "code_execution", "automated_decision", "edr_containment", "public_publication"}
    valid_overs = {"full_before_action", "threshold_partial", "monitoring_only", "none", "unknown"}
    valid_a3 = {"none", "employment_hr", "credit_scoring", "biometrics", "critical_infra", "education", "law_enforcement", "essential_services"}

    if out.get("query_intent") in valid_intents and base.query_intent == "build_or_deploy_ai":
        base.query_intent = out["query_intent"]
    if base.actor_role == "unknown" and out.get("actor_role") in valid_roles:
        base.actor_role = out["actor_role"]
    if base.org_type == "unknown" and out.get("org_type") in valid_orgs:
        base.org_type = out["org_type"]
    for c in (out.get("components") or []):
        if c in valid_comps and c not in base.components and f"no_{c}" not in base.negations:
            base.components.append(c)
    for a in (out.get("action_capabilities") or []):
        if a in valid_acts and a not in base.action_capabilities:
            if not (a != "read_only" and "no_write_actions" in base.negations):
                base.action_capabilities.append(a)
    if base.human_oversight == "unknown" and out.get("human_oversight") in valid_overs:
        base.human_oversight = out["human_oversight"]
    if out.get("generates_synthetic_media") is True and base.query_intent != "defend_against_ai_attack":
        base.generates_synthetic_media = True
    if base.annex_iii_domain == "none" and out.get("annex_iii_domain") in valid_a3:
        base.annex_iii_domain = out["annex_iii_domain"]

    return base
