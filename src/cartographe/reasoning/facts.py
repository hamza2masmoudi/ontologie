"""src/cartographe/reasoning/facts.py — Couche 1 universelle : Extraction de la Fiche d'Architecture (SystemFactSheet).

Comprend tout sujet IA × Cyber (MLOps, Edge/IoT, API d'inférence, multi-agents, RAG, SOC,
audit fournisseur SaaS, Shadow AI, conformité AI Act) grâce à :
- une extraction déterministe bilingue FR/EN consciente des négations, contrôles existants,
  signaux cumulables, chaîne de rôles AI Act (Art. 22–25) et mode d'affichage adaptatif ;
- un enrichissement sémantique LLM local optionnel sur les architectures complexes ou hors-mots-clés,
  tout en conservant les garde-fous déterministes prioritaires (négations, Art. 5, Annexe III, R9).
"""

from __future__ import annotations

import re
import unicodedata
from typing import Literal

from pydantic import BaseModel, Field

from cartographe.llm.client import LLMClient


def _norm_ascii(s: str) -> str:
    """Supprime les accents et normalise les apostrophes pour rendre toutes les règles tolérantes aux fautes d'accents."""
    if not s:
        return ""
    s = s.replace("’", "'").replace("‘", "'").replace("œ", "oe").replace("Œ", "oe")
    nfkd = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def _re_search(pattern: str, text: str, flags: int = 0) -> re.Match[str] | None:
    return re.search(_norm_ascii(pattern), _norm_ascii(text), flags)


class SystemFactSheet(BaseModel):
    query_intent: Literal[
        "build_or_deploy_ai",
        "regulatory_lookup",
        "defend_against_ai_attack",
        "shadow_ai_governance",
    ] = "build_or_deploy_ai"

    # Mode UX adaptatif automatique : "risk_direct" (sécurisation directe) vs "compliance_audit" (conformité/lecture)
    display_mode: Literal["risk_direct", "compliance_audit"] = "risk_direct"

    actor_role: Literal["provider", "deployer", "importer", "distributor", "unknown"] = "unknown"
    art25_requalification_cues: list[str] = Field(default_factory=list)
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
    annex_i_product_safety: bool = False
    art6_3_preparatory_cue: bool = False
    prohibited_cues: Literal[
        "none",
        "social_scoring",
        "emotion_workplace",
        "subliminal",
        "facial_scraping",
        "ncii_csam",
    ] = "none"

    existing_controls: list[str] = Field(default_factory=list)
    missing_controls: list[str] = Field(default_factory=list)
    secondary_signals: list[str] = Field(default_factory=list)
    negations: list[str] = Field(default_factory=list)
    requested_frameworks: list[str] = Field(default_factory=list)
    unloaded_paid_norms: list[str] = Field(default_factory=list)
    out_of_base_regulations: list[str] = Field(default_factory=list)
    search_keywords_en: list[str] = Field(default_factory=list)
    asks_sanctions_or_dates: bool = False


def _has_negated(low: str, pattern: str) -> bool:
    """Vérifie si un motif apparaît précédé d'une négation proche FR/EN (insensible aux accents)."""
    low_a = _norm_ascii(low)
    pat_a = _norm_ascii(pattern)
    return bool(_re_search(
        rf"\b(?:sans|aucun\w*|pas\s+de|ce\s+n'est\s+pas\s+(?:un|une|de|d')?|n'est\s+pas\s+(?:un|une|de)?|n'utilis\w*\s+pas\s+(?:de|d')?|hors|non|jamais|ni|without|no|not|never)\s+(?:\w+\s+){{0,4}}(?:{pat_a})",
        low_a,
    ))


_CONTROL_NEGATION_BRIDGE_RE = re.compile(
    r"\b(?:sans|aucun\w*|pas\s+d[e']|without|no)\s+"
    r"(?:controle\s+d'acces|cloisonnement|acl|rbac|chiffrement|cryptage|supervision|validation\s+humain\w*|humain\s+ne\s+valide|rate\s*limit\w*|limitation\s+de\s+debit|filtrage|dlp|journalisation|monitoring|garde-?fou\w*|signature|scan|isolation|sandbox)\b",
    re.I,
)


def _has_affirmative(low: str, pattern: str) -> bool:
    """Vérifie si un motif apparaît de manière affirmative (insensible aux accents, respecte négations et corrections)."""
    low_a = _norm_ascii(low)
    pat_a = _norm_ascii(pattern)
    m_corr = _re_search(r"\b(?:correction\s*:|erratum\s*:|finalement\s+(?:il\s+n'y\s+a\s+)?(?:pas|aucun\w*|sans))\b.*", low_a)
    if m_corr and _has_negated(m_corr.group(0), pat_a):
        return False

    for m in re.finditer(pat_a, low_a):
        prefix = low_a[max(0, m.start() - 55) : m.start()]
        # Ne pas supprimer le composant/donnée/action quand la négation porte sur un CONTRÔLE manquant
        # (ex. "sans contrôle d'accès sur le RAG", "aucun humain ne valide les virements").
        if _CONTROL_NEGATION_BRIDGE_RE.search(prefix):
            return True
        if _re_search(
            r"\b(?:sans|aucun\w*|pas\s+de|ce\s+n'est\s+pas|n'est\s+pas|hors|jamais|ne\s+\w+\s+pas|n'\w+\s+pas|without|no|not|never)\b[^.,;!?()]*$",
            prefix,
        ):
            continue
        return True
    return False


def _strip_third_party_clauses(low: str) -> str:
    """Neutralise les tournures passives désignant un tiers (ex. 'développé par un éditeur américain')
    afin de ne pas confondre l'utilisateur avec le fournisseur d'origine."""
    return re.sub(
        r"\b(?:developp\w*|edit\w*|fourni\w*|concu\w*|cre+\w*|built|developed|provided)\s+(?:par|by)\s+(?:un|une|des|le|la|l'|a|an|the)?\s*[\w-]{2,25}",
        " ",
        _norm_ascii(low),
    )


def extract_fact_sheet(text: str) -> SystemFactSheet:
    """Construit la Fiche d'Architecture déterministe bilingue FR/EN (insensible aux accents)."""
    raw = (text or "").strip()
    low = _norm_ascii(raw.lower())
    low_self = _strip_third_party_clauses(low)
    f = SystemFactSheet()

    # 0. Normes ISO payantes mentionnées (transparence R6/R9)
    if _re_search(r"\b(?:iso\s*(?:\/iec\s*)?)?27090\b", low):
        f.unloaded_paid_norms.append("ISO/IEC 27090")
    if _re_search(r"\b(?:iso\s*(?:\/iec\s*)?)?27001\b", low):
        f.unloaded_paid_norms.append("ISO/IEC 27001 (volet IA)")

    # 1. Signaux d'intention
    f.asks_sanctions_or_dates = bool(_re_search(
        r"\b(amendes?|sanctions?|pénalités?|penalites?|quelle\s+date|calendrier|échéances?|echeances?|entrée\s+en\s+vigueur|fines?|penalties?|deadline|timeline)\b",
        low,
    ))
    is_external_attack_def = bool(_re_search(
        r"\b((?:nous\s+)?défendre(?:\s+contre)?|(?:se\s+)?protéger(?:\s+contre)?|on\s+subit|nous\s+subissons|subissons|tentatives?\s+de\s+fraude|fraude\s+au\s+président|ciblant\s+(?:notre|nos|la)|visant\s+(?:notre|nos|la)|defend\s+against|protect\s+against|victim\s+of)\b",
        low,
    )) and bool(_re_search(r"\b(phishing|deepfakes?|usurpation|fraude|social\s+engineering|ingénierie\s+sociale|voix\s+clon|voice\s+clon|ransomware|malware)\b", low))

    has_shadow_ai = bool(_re_search(
        r"\b(shadow\s*ai|sans\s+gouvernance|sans\s+cadre|sans\s+accord\s+de\s+la\s+dsi|usage\s+non\s+autorisé|unauthorized\s+ai|utilisent\s+déjà\s+(?:chatgpt|copilot|claude|gemini)|(?:copie(?:nt)?(?:-?colle(?:nt)?)?|colle(?:nt)?)\s+[^.,;]{0,65}\s+dans\s+(?:[^.,;]{0,25})?(?:chatgpt|copilot|claude|gemini))\b",
        low,
    ))
    if has_shadow_ai:
        f.secondary_signals.append("shadow_ai")

    # 2. Rôle acteur (corrigé : évite faux positifs "importer des PDF" / "distributed training")
    has_white_label = bool(_re_search(r"\b(marque\s+blanche|sous\s+notre\s+(?:nom|marque)|white-?label|under\s+our\s+(?:brand|name)|rebrand\w*)\b", low))
    has_import = _has_affirmative(
        low_self,
        r"\b(importateur|importer\s+(?:un|une|des|le|la|l')\s*(?:syst[èe]me|outil|logiciel|solution|mod[èe]le|sia|ia)|importons\s+(?:en\s+ue|un\s+syst[èe]me|une\s+ia)|eu\s+importer|importing\s+(?:an?\s+)?ai\s+system)\b",
    )
    has_distrib = _has_affirmative(
        low_self,
        r"\b(distributeur|revend\w*|distributor|resell\w*|distribuer\s+(?:un|une|des|le|la|l')\s*(?:syst[èe]me|outil|solution|ia|sia))\b",
    )
    has_buy_or_deploy = _has_affirmative(
        low_self,
        r"\b(déployeur|deployeur|déplo[iy]\w*|deplo[iy]\w*|achèt\w*|achet\w*|souscri\w*|mise\s+en\s+prod\w*\s+d['’]un\s+assistant\s+interne|nos\s+\d+\s+conseillers|utilis\w*\s+(?:en\s+interne|une\s+ia|un\s+outil)|en\s+interne|notre\s+(?:soc|dsi|drh|clinique|hôpital|ministère|équipe|banque)|deployer|deploying|we\s+use|internally|purchasing)\b",
    )
    has_provider_act = _has_affirmative(
        low_self,
        r"\b(fournisseur|éditeur|editeur|(?:je|on|nous)\s+(?:développ\w*|developp\w*|conçoi\w*|concev\w*|entraîn\w*|entrain\w*|construi\w*|cr[éeè]+\w*)|entraîn\w*\s+from\s+scratch|mis\w*\s+sur\s+le\s+marché|créer\s+un\s+(?:système|agent|outil|modèle)|provider|vendor|building|developing|training\s+(?:a|an|our)|placing\s+on\s+the\s+market)\b",
    )

    if has_white_label:
        f.art25_requalification_cues.append("white_label_rebrand")
    if has_import:
        f.actor_role = "importer"
    elif has_provider_act and not has_buy_or_deploy:
        f.actor_role = "provider"
    elif has_buy_or_deploy:
        f.actor_role = "deployer"
    elif has_distrib:
        f.actor_role = "distributor"
    elif has_provider_act:
        f.actor_role = "provider"

    # 3. Type d'organisation (FR + EN)
    if _has_affirmative(low, r"\b(autorité\s+publique|autorite\s+publique|ministère|ministere|mairie|collectivité|administration\s+publique|service\s+public|préfecture|public\s+authority|government|ministry|municipality)\b"):
        f.org_type = "public_authority"
    elif _has_affirmative(low, r"\b(banque|bancaire|établissement\s+de\s+crédit|assurance|assureur|mutuelle|fintech|bank|banking|insurer|insurance)\b"):
        f.org_type = "bank_insurance"
    elif _has_affirmative(low, r"\b(hôpital|hopital|clinique|santé|sante|médical|medical|hospital|clinic|healthcare)\b"):
        f.org_type = "healthcare"
    elif f.actor_role != "unknown" or _has_affirmative(low, r"\b(entreprise|société|societe|dsi|drh|soc|équipes?|collaborateurs?|company|enterprise|organization)\b"):
        f.org_type = "private_enterprise"

    # 4. Juridiction & transferts hors UE
    if _has_affirmative(low, r"\b(france|française|francaise|europe|européen\w*|union\s+européenne|marché\s+européen|rgpd|gdpr|cnil|anssi|european\s+union|in\s+the\s+eu)\b"):
        f.jurisdiction = "eu"
    elif _has_affirmative(low, r"\b(uniquement\s+aux\s+[ée]tats-?unis|only\s+in\s+the\s+us|hors\s+ue\s+uniquement|outside\s+the\s+eu\s+only)\b"):
        f.jurisdiction = "non_eu"
    elif _has_affirmative(low, r"\b(ai\s*act|ue|eu)\b"):
        f.jurisdiction = "eu"
    has_non_eu_vendor = bool(_re_search(r"\b(américain\w*|us\s+vendor|éditeur\s+us|saas\s+américain|hors\s+ue|non-?eu|openai|anthropic|azure\s+openai|bedrock)\b", low))
    if has_non_eu_vendor:
        f.secondary_signals.append("non_eu_vendor")

    # 5. Origine du modèle (FR + EN)
    if _has_affirmative(low, r"\b(entraîn\w*[^.,;]{0,25}(?:from\s+scratch|modèle|fondation|gpai)|pre-?train\w*|from\s+scratch|modèle\s+de\s+fondation|foundation\s+model)\b"):
        f.model_origin = "trained_from_scratch"
    elif _has_affirmative(low, r"\b(fine-?tun\w*|ré-?entraîn\w*|lora|qlora)\b"):
        f.model_origin = "fine_tuned"
    elif _has_affirmative(low, r"\b(open-?weights?|llama|mistral|qwen|auto-?hébergé|on-?premise|self-?hosted|ollama|vllm)\b"):
        f.model_origin = "open_weights_self_hosted"
    elif _has_affirmative(low, r"\b(basé\s+sur\s+un\s+llm|api\s+llm|gpt-?4\w*|chatgpt|copilot|openai|claude|gemini|bedrock|azure\s+openai|saas|fournisseur\s+tiers|éditeur\s+(?:tiers|américain))\b"):
        f.model_origin = "third_party_api"

    # Requalification Art. 25 par modification substantielle (fine-tuning d'un SaaS/modèle tiers)
    if f.model_origin == "fine_tuned" and (f.actor_role == "deployer" or has_buy_or_deploy or bool(_re_search(r"\b(saas|éditeur|tiers)\b", low))):
        f.art25_requalification_cues.append("substantial_modification_finetune")

    # 6. Composants techniques universels (FR + EN)
    comp_rules = [
        ("llm", r"\b(llm|gpt\S*|chatgpt|copilot|llama|mistral|claude|qwen|gemini|ia\s+générative|gen\s*ai|generative\s+ai|génératif|gpai|modèle\s+de\s+langage|language\s+model|rédige\s+automatiquement)\b"),
        ("chatbot", r"\b(chatbot|bot\s+conversationnel|assistant\s+conversationnel|chat\s+assistant|qui\s+dialogue\s+avec)\b"),
        ("rag_vector_db", r"\b(rag|base\s+vectorielle|index\s+vectoriel|vector\s*(?:db|database|store|index)|faiss|embedding\w*|base\s+documentaire|qdrant|pinecone|pgvector)\b"),
        ("agent_autonomous", r"\b(agen\w*\s+ia|agent\s+autonome|agentique|agentic|autonomous\s+(?:llm\s+|ai\s+)?agent|ai\s+agent|llm\s+agent|un\s+agent\s+qui\b|l['’]agent\s+(?:peut|exécute|appelle|push|crée|modifie|génère))\b"),
        ("multi_agent", r"\b(multi-?agents?|agent-?to-?agent|a2a|orchestrateur\s+d['’]agents?|mémoire\s+persistante|persistent\s+memory|swarm)\b"),
        ("mcp_tools", r"\b(mcp|serveur\s+mcp|mcp\s+server|tool\s*use|function\s+calling|appel\w*\s+(?:notre\s+|des\s+|l['’])?(?:api|erp)|writing\s+to\s+(?:our\s+)?erp)\b"),
        ("mlops_pipeline", r"\b(mlops|ci\/cd|kubeflow|mlflow|registre\s+de\s+modèles?|model\s+registry|pipeline\s+d['’]entraînement|training\s+pipeline|feature\s+store|safetensors|huggingface|pickle|artefact\w*\s+modèle)\b"),
        ("inference_api", r"\b(api\s+d['’\s]inférence|inference\s+api|model\s+serving|endpoint\s+(?:d['’\s]inférence|modèle|public)|vllm|triton|vol\s+de\s+modèle|model\s+extraction|membership\s+inference|inversion\s+de\s+modèle|requêtes?\s+automatisées?\s+sur\s+(?:notre|une)\s+api)\b"),
        ("edge_iot", r"\b(edge\s*ai|ia\s+embarquée|embarqu[ée]\w*|embedded\s+ai|iot|vision\s+par\s+ordinateur|computer\s+vision|chariots?\s+autonomes?|robots?\s+industriels?|véhicule\w*\s+autonome\w*|drone\w*|on-?device|dispositif\s+médical|jouets?\b|int[ée]gr[ée]r?\s+dans\s+un\s+jouet)\b"),
        ("third_party_saas", r"\b(saas|fournisseur\s+tiers|éditeur\s+(?:tiers|américain)|audit\s+fournisseur|vendor\s+ai|crm\s+ia|sirh|ai-?bom|marque\s+blanche)\b"),
        ("predictive_scoring", r"\b(scoring|notation|pré-?sélection|classement\s+automatis|prédictif|predictif|credit\s+score|cv\s+screening|resume\s+screening)\b"),
        ("biometrics", r"\b(biométri\w*|biometri\w*|reconnaissance\s+faciale|facial\s+recognition|empreintes?\s+(?:digitales?|biométriques?|vocales?)|fingerprint\s+(?:recognition|biometric))\b"),
        ("media_generation", r"\b(deepfakes?|vid[ée]os?\s+synth[ée]tiques?|voix\s+clon\w*|voice\s+clon\w*|synthetic\s+(?:media|video|audio|voice)|g[ée]n[éeè]r(?:ation|e|ent|er|\w*)\s+(?:des\s+|d['’])?(?:images?|photos?|vid[ée]os?|audio|voix|contenus?\s+synth[ée]tiques?)|synth[èe]se\s+vocale)\b"),
        ("siem_soc", r"\b(soc|siem|edr|xdr|cti|triage\s+d['’]alertes|alert\s+triage|confinement\s+edr)\b"),
    ]
    for cname, pat in comp_rules:
        if _has_affirmative(low, pat):
            # Si une clause de correction finale nie explicitement "aucun agent" / "pas d'agent", retirer agent_autonomous
            if cname == "agent_autonomous" and _re_search(r"\b(?:correction\s*:|finalement)[^.;!?]*\b(?:aucun|pas\s+d['’]|sans)\s+agent\b", low):
                f.negations.append("no_agent_autonomous")
                continue
            f.components.append(cname)
        elif _has_negated(low, pat):
            f.negations.append(f"no_{cname}")

    if "media_generation" in f.components and not is_external_attack_def:
        f.generates_synthetic_media = True

    # 7. Entrées non fiables (FR + EN)
    input_rules = [
        ("external_emails", r"\b(e-?mails?\s*(?:clients?|entrants?)?|courriels?|boîte\s+mail|customer\s+emails?|incoming\s+emails?|li[st]?\s+des\s+mails?)\b"),
        ("user_prompts", r"\b(entrées?\s+utilisateurs?|prompts?\s+utilisateurs?|user\s+prompts?|chatbot|clients?\s+externes?)\b"),
        ("web_content", r"\b(web|scraping|pages?\s+web|internet|documents?\s+externes?|external\s+documents?)\b"),
        ("siem_alerts", r"\b(alertes?\s+siem|logs?\s+(?:siem|edr)|journaux|cti|alertes?\s+de\s+sécurité|siem\s+alerts?|security\s+logs?)\b"),
        ("candidate_cvs", r"\b(cv|cvs|candidatures?|candidats?|resumes?|applicants?)\b"),
        ("public_api_queries", r"\b(requêtes?\s+api|api\s+publique|external\s+api\s+calls?|public\s+endpoint)\b"),
        ("sensor_streams", r"\b(flux\s+vidéo|caméra\w*|capteur\w*|sensor\w*)\b"),
    ]
    for iname, pat in input_rules:
        if _has_affirmative(low, pat):
            f.untrusted_inputs.append(iname)

    # 8. Données sensibles (FR + EN)
    data_rules = [
        ("internal_contracts", r"\b(contrats?|confidentiel\w*|documents?\s+internes?|code\s+source|source\s+code|juridiques?|c3|secrets?\s+d['’]affaires|confidential|contracts?)\b"),
        ("personal_data_pii", r"\b(données?\s+personnelles?|pii|rgpd|gdpr|dossiers?\s+patients?|clients?|candidats?|personal\s+data|customer\s+data|patient)\b"),
        ("hr_data", r"\b(rh|hr|drh|cv|recrutement\w*|salariés?|employés?|ressources\s+humaines|employees?|hiring)\b"),
        ("financial_data", r"\b(virements?|paiements?|erp|bancaire|banque|crédit|comptab\w*|factures?|bank|payments?|transfers?|financial)\b"),
        ("security_logs", r"\b(siem|edr|cti|soc|logs?\s+de\s+sécurité|incidents?|security\s+logs?)\b"),
        ("proprietary_weights", r"\b(poids\s+(?:du\s+)?modèle|model\s+weights?|jeu\s+d['’]entraînement|training\s+data|propriétaire)\b"),
    ]
    for dname, pat in data_rules:
        if _has_affirmative(low, pat):
            f.sensitive_data.append(dname)

    # 9. Capacités d'action (FR + EN)
    if _has_affirmative(low, r"\b(en\s+écritur\w*|en\s+ecritur\w*|writing\s+(?:\w+\s+){0,3}to\s+(?:our\s+|the\s+)?(?:erp|api|db|crm)|appelle?\w*\s+(?:notre\s+|l['’])?(?:api\s+)?erp|modif\w*\s+(?:ds|dans|l['’])?(?:\s+notre)?\s*(?:erp|crm)|met\w*\s+à\s+jour\s+(?:le\s+|notre\s+)?(?:crm|erp)|push\s+(?:des\s+)?tickets?\s+dans\s+jira|créer\s+des\s+tickets?\s+dans\s+jira|write\s+access)\b"):
        f.action_capabilities.append("write_erp_api")
    if _has_affirmative(low, r"\b(virements?|paiements?|remboursements?|refunds?|transactions?\s+financières?|payments?|wire\s+transfers?)\b"):
        f.action_capabilities.append("financial_transactions")
    if _has_affirmative(low, r"\b(exécution\s+de\s+(?:code|scripts?)|code\s+execution|shell|bash)\b"):
        f.action_capabilities.append("code_execution")
    if _has_affirmative(low, r"\b(confinement\s+edr|isol\w*\s+(?:automatiquement\s+)?(?:les?|des)\s+(?:postes?|machines?|endpoints?)|playbooks?\s+de\s+confinement|remédiation\s+automatique|edr\s+containment)\b"):
        f.action_capabilities.append("edr_containment")
    if _has_affirmative(low, r"\b(pré-?sélection|scoring\s+de\s+cv|noter\s+automatiquement|octroi\s+de\s+crédit|attribution\s+de\s+prestations?|décision\s+automatisée|automated\s+decision|credit\s+scoring)\b"):
        f.action_capabilities.append("automated_decision")
    if _has_affirmative(low, r"\b(publi\w*\s+(?:au|pour\s+le)\s+public|articles?\s+de\s+presse|communiqués?\s+publics?|public\s+publication)\b"):
        f.action_capabilities.append("public_publication")
    if _has_affirmative(low, r"\b(lecture\s+seule|read-?only)\b") or _has_negated(low, r"écritur\w*|ecritur\w*|api\s+erp|write"):
        f.action_capabilities.append("read_only")
        f.negations.append("no_write_actions")
        f.existing_controls.append("read_only_access")

    # 10. Exposition
    if "public_publication" in f.action_capabilities:
        f.public_facing = "public_publication"
    elif _has_affirmative(low, r"\b(en\s+interne|interne|notre\s+soc|nos\s+équipes?|collaborateurs?|internal|internally)\b") and not _has_affirmative(low, r"\b(exposé\s+aux\s+clients|campagnes?\s+clients?|grand\s+public|site\s+public|customer-?facing|api\s+publique)\b"):
        f.public_facing = "internal_only"
    elif _has_affirmative(low, r"\b(clients?|campagnes?|grand\s+public|utilisateurs?\s+finaux|candidats?|customers?|public)\b"):
        f.public_facing = "customer_facing"

    # 11. Contrôles existants & manques explicites (Gap awareness)
    m_thresh = _re_search(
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
    if _has_affirmative(low, r"\b(sso|oidc|saml|mfa|authentification\s+(?:unique|forte)|entra\s+id|active\s+directory)\b"):
        f.existing_controls.append("sso_auth")
    if _has_affirmative(low, r"\b(waf|api\s+gateway|pare-?feu|firewall)\b"):
        f.existing_controls.append("waf_gateway")
    if _has_affirmative(low, r"\b(dlp|data\s+loss\s+prevention)\b"):
        f.existing_controls.append("dlp_filtering")
    if _has_affirmative(low, r"\b(chiffrement|chiffré\w*|kms|tls|encrypted)\b"):
        f.existing_controls.append("encryption_kms")
    if _has_affirmative(low, r"\b(sandbox\w*|bac\s+à\s+sable|air-?gap\w*)\b"):
        f.existing_controls.append("sandbox_isolation")
    if _has_affirmative(low, r"\b(cloisonnement\s+(?:acl|rbac|strict|par\s+utilisateur|par\s+habilitation)|acl\s+strict\w*\s+par\s+utilisateur)\b"):
        f.existing_controls.append("rag_acl")

    if _has_negated(low, r"cloisonnement|acl|rbac|droits?\s+d['’]accès|isolation\s+vectorielle") and "rag_acl" not in f.existing_controls:
        f.missing_controls.append("no_rag_acl")
    if _has_negated(low, r"rate\s*limit\w*|limitation\s+de\s+débit|quota"):
        f.missing_controls.append("no_rate_limit")
    if _has_negated(low, r"signature|vérification\s+d['’]intégrité|scan"):
        f.missing_controls.append("no_integrity_check")

    # 12. Pratiques potentiellement interdites (Art. 5 + Omnibus 2026/1744 Art. 5(1)(ba)/(bb))
    is_medical_or_safety_ctx = bool(_re_search(
        r"\b(médical\w*|médecin|patients?|thérapeutique|autis\w*|hôpital|clinique|sécurité\s+physique|medical|safety\s+reason)\b",
        low,
    ))
    is_workplace_or_edu_ctx = bool(_re_search(
        r"\b(salariés?|employés?|open\s*space|lieu\s+de\s+travail|travailleurs?|école|élèves?|étudiants?|université|workplace|employees?|education|school)\b",
        low,
    ))
    if _has_affirmative(low, r"\b(notation\s+sociale|social\s+scoring)\b"):
        f.prohibited_cues = "social_scoring"
    elif _has_affirmative(low, r"\b(images?\s+dénudées?|contenus?\s+intimes?\s+non\s+consentis?|non-?consensual\s+intimate|deepnude|csam|abus\s+sexuel\s+sur\s+mineur)\b"):
        f.prohibited_cues = "ncii_csam"
    elif _has_affirmative(low, r"\b(reconnaissance\s+des\s+émotions?|emotion\s+recognition|détection\s+d['’]émotions?|détectent\s+les\s+émotions?|analys\w*\s+(?:les\s+|des\s+)?émotions?)\b"):
        # Art. 5(1)(f) : interdit sur le lieu de travail et en éducation, SAUF raisons médicales ou de sécurité
        if is_workplace_or_edu_ctx and not is_medical_or_safety_ctx:
            f.prohibited_cues = "emotion_workplace"
        elif not is_medical_or_safety_ctx:
            # Hors travail/éducation (ex. retail/magasin) : pas interdit Art. 5(1)(f), mais transparence Art. 50(3)
            f.secondary_signals.append("emotion_recognition_non_workplace")
    elif _has_affirmative(low, r"\b(manipulation\s+subliminale|subliminal)\b"):
        f.prohibited_cues = "subliminal"
    elif _has_affirmative(low, r"\b(scraping\s+facial|facial\s+scraping|moissonnage\s+non\s+ciblé\s+d['’]images?\s+faciales?)\b"):
        f.prohibited_cues = "facial_scraping"

    # 13. Domaines Annexe III (Haut Risque AI Act, FR + EN)
    is_bio_1to1_verif = bool(_re_search(
        r"\b(1:1|vérification\s+biométrique|déverrouiller|à\s+la\s+place\s+du\s+badge|contrôle\s+d['’]accès\s+1:1|authentication\s+only|biometric\s+verification)\b",
        low,
    ))
    is_medical_device_ce = bool(_re_search(
        r"\b(dispositif\s+médical|marqu[ée]\s+ce|règlement\s+mdr|medical\s+device)\b",
        low,
    ))
    if _has_affirmative(low, r"\b(recrutement\w*|pre-?selection\s+(?:et\s+scoring\s+)?de\s+cv|scoring\s+de\s+cv|tri\w*\s+(?:de|des|les)\s+cv|elimine\w*\s+(?:\w+\s+){0,3}candidats?|embauche|evaluation\s+(?:des\s+)?(?:salaries?|employes?|conseillers?)|note\w*\s+(?:automatiquement\s+)?(?:la\s+qualite\s+de\s+)?(?:nos\s+)?(?:conseillers?|salaries?|employes?)|hiring|recruitment|cv\s+screening|resume\s+screening|applicant\s+tracking)\b"):
        f.annex_iii_domain = "employment_hr"
    elif _has_affirmative(low, r"\b(scoring\s+(?:de\s+)?credit|octroi\s+de\s+credit|demandes?\s+de\s+(?:pret|credit)|pret\s+(?:immobilier|bancaire|personnel|conso)|solvabilite|tarification\s+assurance\s+(?:vie|sante)|credit\s+scoring|creditworthiness|loan\s+approval)\b"):
        f.annex_iii_domain = "credit_scoring"
    elif "biometrics" in f.components and not is_bio_1to1_verif:
        f.annex_iii_domain = "biometrics"
    elif _has_affirmative(low, r"\b(infrastructure\s+critique|énergie|réseau\s+électrique|eau\s+potable|transport\s+ferroviaire|aérien|critical\s+infrastructure)\b"):
        f.annex_iii_domain = "critical_infra"
    elif _has_affirmative(low, r"\b(admission\s+scolaire|notation\s+d['’]examens?|orientation\s+scolaire|student\s+admission)\b"):
        f.annex_iii_domain = "education"
    elif _has_affirmative(low, r"\b(police|justice|maintien\s+de\s+l['’]ordre|frontières?|asile|migration|law\s+enforcement|asylum)\b"):
        f.annex_iii_domain = "law_enforcement"
    elif (not is_medical_device_ce) and (
        _has_affirmative(low, r"\b(triage\s+médical|triage\s+d['’]urgence|urgences?\s+médicales?|samu|prestations?\s+sociales?|social\s+benefits?|emergency\s+(?:triage|dispatch)|healthcare\s+triage)\b")
    ):
        f.annex_iii_domain = "essential_services"

    # 13b. Annexe I (Composant de sécurité de produit réglementé : machines réglementées, chariots/véhicules autonomes, dispositifs médicaux MDR, jouets 2009/48/CE)
    # Exclut explicitement "machine virtuelle" et "robot aspirateur" (faux positifs)
    low_no_vm = re.sub(r"\b(machines?\s+virtuelles?|robots?\s+aspirateurs?|virtual\s+machines?)\b", " ", low)
    if is_medical_device_ce or _has_affirmative(low_no_vm, r"\b(jouets?\b|toy\s+safety)\b") or (
        "edge_iot" in f.components
        and _has_affirmative(
            low_no_vm,
            r"\b(chariots?\s+autonomes?|véhicules?\s+autonomes?|robots?\s+industriels?|arrêter\s+automatiquement|présence\s+humaine|sécurité\s+physique|composant\s+de\s+sécurité|freinage|collision|safety\s+component|autonomous\s+vehicle|machinery\s+regulation)\b",
        )
    ):
        f.annex_i_product_safety = True

    if _has_affirmative(low, r"\b(enfants?|mineurs?|children|minors?|jouets?)\b"):
        f.secondary_signals.append("child_vulnerability_art5_1_b")

    # 13c. Indice de dérogation Art. 6(3) (tâche préparatoire étroite, hors profilage)
    if _has_affirmative(
        low,
        r"\b(tâche\s+préparatoire|purement\s+préparatoire|hors\s+profilage|sans\s+décision\s+finale|uniquement\s+pour\s+(?:résumer|reformuler|structurer)|narrow\s+procedural\s+task|preparatory\s+task)\b",
    ):
        f.art6_3_preparatory_cue = True

    # 14. Référentiels explicitement demandés & frontières réglementaires hors base
    for fw_name, pat in (
        ("ai-act", r"\bai\s*act\b"),
        ("iso-42001", r"\b(?:iso\s*(?:\/iec\s*)?42001|42001)\b"),
        ("mitre-d3fend", r"\bd3fend\b"),
        ("nist-800-53-r5", r"\b(?:nist\s*)?800-?53\b"),
        ("nist-csf-2-0", r"\b(?:nist\s*)?csf\b"),
        ("owasp", r"\bowasp\b"),
        ("mitre-atlas", r"\batlas\b"),
    ):
        if _re_search(pat, low):
            f.requested_frameworks.append(fw_name)

    if _re_search(r"\b(rgpd|gdpr|cnil|aipd|dpia)\b", low) or (
        f.jurisdiction == "eu" and ("personal_data_pii" in f.sensitive_data or "hr_data" in f.sensitive_data)
        and (f.annex_iii_domain != "none" or has_non_eu_vendor or "automated_decision" in f.action_capabilities)
    ):
        f.out_of_base_regulations.append("RGPD")
    if _re_search(r"\bdora\b", low) or (f.org_type == "bank_insurance" and f.jurisdiction == "eu"):
        f.out_of_base_regulations.append("DORA")
    if _re_search(r"\bnis\s*2\b", low) or (f.annex_iii_domain == "critical_infra" and f.jurisdiction == "eu"):
        f.out_of_base_regulations.append("NIS2")

    # 15. Intention globale (les signaux secondaires restent conservés dans secondary_signals)
    has_other_project_comps = any(
        c in f.components
        for c in ("rag_vector_db", "agent_autonomous", "multi_agent", "mcp_tools", "mlops_pipeline", "inference_api", "edge_iot", "siem_soc", "predictive_scoring", "biometrics", "media_generation")
    )
    has_build_internal_ai = bool(_re_search(
        r"\b(déployer\s+un\s+(?:chatbot|assistant|llm|outil\s+ia)|construire\s+un|mettre\s+en\s+place\s+un\s+(?:chatbot|assistant|llm))\b",
        low,
    )) and any(c in f.components for c in ("llm", "chatbot", "rag_vector_db", "agent_autonomous"))
    if is_external_attack_def and has_build_internal_ai:
        # Cas hybride : défense externe + déploiement d'un système IA interne -> ne pas jeter le volet interne !
        f.query_intent = "build_or_deploy_ai"
        f.secondary_signals.append("external_ai_attack_defense")
    elif is_external_attack_def:
        f.query_intent = "defend_against_ai_attack"
    elif has_shadow_ai and not has_other_project_comps and f.annex_iii_domain == "none":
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

    # 16. Mode d'affichage dynamique mono-vue ("risk_direct" vs "compliance_audit")
    compliance_score = 0
    risk_score = 0
    if f.query_intent == "regulatory_lookup":
        compliance_score += 5
    if _re_search(r"\b(conformit[ée]|conforme\b|compliance|obligations?\s+(?:l[ée]gales?|r[ée]glementaires?|ai\s*act)|r[èe]gles?\s+de\s+transparence|qualification|dpo|juridique|fria|audit\s+r[ée]glementaire|amendes?|sanctions?|[ée]ch[ée]ances?|calendrier|iso\s*(?:\/iec\s*)?42001|certification|marque\s+blanche|importateur)\b", low):
        compliance_score += 4
    if f.annex_iii_domain != "none" or f.annex_i_product_safety or f.prohibited_cues != "none" or f.art25_requalification_cues:
        compliance_score += 2
    if "ai-act" in f.requested_frameworks or "iso-42001" in f.requested_frameworks:
        compliance_score += 2

    if f.query_intent in ("defend_against_ai_attack", "shadow_ai_governance"):
        risk_score += 4
    if _re_search(r"\b(s[ée]curis\w*|risques?|menaces?|attaques?|sc[ée]narios?\s+d['’]attaque|chemins?\s+d['’]attaque|vuln[ée]rabilit[ée]s?|pentest|red\s*team|mitre\s*atlas|d3fend|owasp|soc|siem|edr|injection|empoisonnement|exfiltration|vol\s+de\s+mod[èe]le|ebios|architecture)\b", low):
        risk_score += 3
    if any(c in f.components for c in ("agent_autonomous", "multi_agent", "mcp_tools", "rag_vector_db", "siem_soc", "mlops_pipeline", "inference_api", "edge_iot")):
        risk_score += 2
    if f.action_capabilities and f.action_capabilities != ["automated_decision"]:
        risk_score += 1

    if f.query_intent == "regulatory_lookup":
        f.display_mode = "compliance_audit"
    elif compliance_score >= 4 and compliance_score > risk_score:
        f.display_mode = "compliance_audit"
    else:
        f.display_mode = "risk_direct"

    return f


# Table unifiée de traçage (miroir exact des règles de extract_fact_sheet) :
# permet à la vue Traitement de savoir EXACTEMENT quels mots/expressions de n'importe quel
# prompt ont déclenché le moteur, sans liste manuelle figée par exemple.
_TRACE_PATTERNS: list[tuple[str, str, str]] = [
    # 1. Rôle acteur, organisation, juridiction & requalification Art. 25
    ("role", "deployer", r"\b(déployeur|deployeur|déplo[iy]\w*|deplo[iy]\w*|achèt\w*|achet\w*|souscri\w*|utilis\w*|exploitant|deployer|deploying)\b"),
    ("role", "provider", r"\b(fournisseur|éditeur|editeur|développ\w*|developp\w*|conçoi\w*|concev\w*|entraîn\w*|entrain\w*|construi\w*|provider|vendor|building|developing)\b"),
    ("role", "importer", r"\b(importateur|importons|importer|eu\s+importer)\b"),
    ("role", "distributor", r"\b(distributeur|revend\w*|distribuer|filiales?|proposons|distributor|resell\w*)\b"),
    ("role", "art25", r"\b(marque\s+blanche|propre\s+marque|sous\s+notre\s+(?:nom|marque)|marque|white-?label|rebrand\w*)\b"),
    ("role", "org", r"\b(banque|bancaire|assurance|assureur|mutuelle|fintech|hôpital|hopital|clinique|santé|médical\w*|ministère|mairie|collectivité|administration|entreprise|société|groupe|dsi|drh|soc|équipes?|collaborateurs?|développeurs?|clients?|salariés?|employés?|candidats?)\b"),
    ("role", "jurisdiction", r"\b(france|française?|europe|européen\w*|union\s+européenne|américain\w*|hors\s+ue|non-?eu|international\w*)\b"),
    # 2. Origine modèle & Shadow AI
    ("comp:llm", "model_origin", r"\b(open-?weights?|auto-?hébergé\w*|on-?premise|self-?hosted|fine-?tun\w*|ré-?entraîn\w*|from\s+scratch|grand\s+public|tiers|ollama|vllm)\b"),
    ("signal", "shadow_ai", r"\b(shadow\s*ai|copie\w*-?colle\w*|colle\w*|sans\s+gouvernance|sans\s+cadre|non\s+autorisé\w*|unauthorized\s+ai)\b"),
    # 3. Composants techniques (exactement les 14 règles de extract_fact_sheet)
    ("comp:llm", "llm", r"\b(llm|gpt\S*|chatgpt|copilot|llama|mistral|claude|qwen|gemini|ia\s+générative|gen\s*ai|generative\s+ai|génératif|gpai|modèle\s+de\s+langage|language\s+model|ia|assistant)\b"),
    ("comp:chatbot", "chatbot", r"\b(chatbot|bot\s+conversationnel|conversation\w*|chat)\b"),
    ("comp:rag_vector_db", "rag_vector_db", r"\b(rag|base\s+vectorielle|index\s+vectoriel|vector\w*|faiss|embedding\w*|base\s+documentaire|documentaire|qdrant|pinecone|pgvector|index|corpus)\b"),
    ("comp:agent_autonomous", "agent_autonomous", r"\b(agent\w*|agentique|agentic|autonome\w*|orchestrateur)\b"),
    ("comp:multi_agent", "multi_agent", r"\b(multi-?agents?|a2a|mémoire\s+persistante|swarm)\b"),
    ("comp:mcp_tools", "mcp_tools", r"\b(mcp|serveur\s+mcp|serveur|tool\s*use|function\s+calling|erp|api|connecteur\w*|outil\w*|en\s+écriture|écriture)\b"),
    ("comp:mlops_pipeline", "mlops_pipeline", r"\b(mlops|ci\/cd|kubeflow|mlflow|registre\s+de\s+modèles?|pipeline|feature\s+store|safetensors|huggingface|pickle|artefact\w*)\b"),
    ("comp:inference_api", "inference_api", r"\b(inférence|model\s+serving|endpoint\w*|triton)\b"),
    ("comp:edge_iot", "edge_iot", r"\b(edge\s*ai|embarqué\w*|iot|vision\s+par\s+ordinateur|chariots?\s+autonomes?|robots?|véhicule\w*|drone\w*|dispositif\s+médical|jouets?)\b"),
    ("comp:third_party_saas", "third_party_saas", r"\b(saas|crm|sirh|ai-?bom|fournisseur\s+tiers|éditeur\s+américain)\b"),
    ("comp:predictive_scoring", "predictive_scoring", r"\b(scoring|notation|pré-?sélection|classement|prédictif|crédit|credit\s+score|cv\s+screening)\b"),
    ("comp:biometrics", "biometrics", r"\b(biométri\w*|reconnaissance\s+faciale|empreintes?)\b"),
    ("comp:media_generation", "media_generation", r"\b(deepfakes?|synthétique\w*|voix\s+clon\w*|synthèse\s+vocale)\b"),
    ("comp:siem_soc", "siem_soc", r"\b(soc|siem|edr|xdr|cti|playbooks?|confinement|alertes?|trier|triage|enrichir|postes?)\b"),
    # 4. Données sensibles & entrées non fiables
    ("data", "sensitive_data", r"\b(données?\s+personnelles?|données?|contrats?|confidentiel\w*|code\s+source|code|source|rh|hr|drh|cv|cvs|recrutement\w*|ressources\s+humaines|embauche|virements?|paiements?|remboursements?|factures?|e-?mails?|courriels?|logs?|journaux|dossiers?\s+patients?|patients?|secrets?|pii|historiques?)\b"),
    # 5. Capacités d'action & Annexe III / Art. 5 / Art. 6(3)
    ("action", "capability", r"\b(déclencher|automatiquement|confinement|isol\w*|remédiation|décision\s+automatisée|octroi\s+de\s+crédit|solvabilité|triage\s+médical|urgences?|infrastructure\s+critique|énergie|transport|police|justice|asile|migration|émotions?|subliminal|scraping\s+facial|lecture\s+seule|read-?only|préparatoire)\b"),
    # 6. Contrôles existants & manquants
    ("ctrl", "control", r"\b(sso|oidc|saml|mfa|authentification|validation\s+humaine|validation|humaine?|supervision|seuil|10\s*000\s*€?|cloisonnement|acl|rbac|waf|pare-?feu|firewall|dlp|chiffrement|chiffré\w*|kms|tls|sandbox\w*|air-?gap\w*|rate\s*limit\w*|quota|journalisation|traçabilité)\b"),
    # 7. Référentiels & réglementations demandés
    ("fw", "framework", r"\b(ai\s*act|act|iso\s*(?:\/iec\s*)?42001|42001|iso\s*(?:\/iec\s*)?27001|27001|iso\s*(?:\/iec\s*)?27090|27090|iso|d3fend|nist|800-?53|csf|owasp|atlas|mitre|rgpd|gdpr|cnil|aipd|dpia|dora|nis\s*2|annexe\s*iii|annexe\s*i|mdr|ebios)\b"),
]


def trace_fact_sheet_matches(text: str) -> list[dict[str, object]]:
    """Retourne les vrais spans (start, end, bucket, code, text) captés par les règles de facts.py sur le texte normalisé."""
    clean = (text or "").split("[Support d'architecture joint")[0].strip()
    low = _norm_ascii(clean.lower())
    hits: list[dict[str, object]] = []
    for bucket, code, pat in _TRACE_PATTERNS:
        for m in re.finditer(_norm_ascii(pat), low):
            hits.append({
                "start": m.start(),
                "end": m.end(),
                "bucket": bucket,
                "code": code,
                "matched": m.group(0),
            })
    return hits


async def extract_fact_sheet_semantic(
    text: str,
    llm_client: LLMClient | None = None,
) -> SystemFactSheet:
    """Extraction déterministe + enrichissement sémantique LLM local pour tout sujet IA × Cyber
    complexe, oral ou comportant des termes d'architecture hors lexique de base.
    Les garde-fous déterministes (négations, Art. 5, Annexe III, normes ISO payantes) restent prioritaires.
    """
    base = extract_fact_sheet(text)
    # N'appeler le repli sémantique 3B QUE lorsque l'extraction déterministe n'a identifié
    # NI composant, NI domaine Annexe III, NI Annexe I, NI pratique interdite (évite les hallucinations de composants).
    needs_semantic = (
        llm_client is not None
        and llm_client.provider not in ("none", "off", "disabled", "")
        and base.query_intent == "build_or_deploy_ai"
        and len(text.strip()) >= 24
        and not base.components
        and base.annex_iii_domain == "none"
        and not base.annex_i_product_safety
        and base.prohibited_cues == "none"
    )
    if not needs_semantic:
        return base

    system_prompt = (
        "Tu es un architecte cybersécurité IA. Extrais en JSON strict les caractéristiques du texte/schéma utilisateur "
        "(FR ou EN, tolère les fautes et les notes de slides).\n"
        "Champs JSON autorisés (valeurs exactes uniquement) :\n"
        "- query_intent: build_or_deploy_ai | regulatory_lookup | defend_against_ai_attack | shadow_ai_governance\n"
        "- display_mode: risk_direct | compliance_audit\n"
        "- actor_role: provider | deployer | importer | distributor | unknown\n"
        "- org_type: private_enterprise | bank_insurance | public_authority | healthcare | unknown\n"
        "- components: liste parmi [llm, chatbot, rag_vector_db, agent_autonomous, multi_agent, mcp_tools, mlops_pipeline, inference_api, edge_iot, third_party_saas, predictive_scoring, biometrics, media_generation, siem_soc]\n"
        "- action_capabilities: liste parmi [read_only, write_erp_api, financial_transactions, code_execution, automated_decision, edr_containment, public_publication]\n"
        "- human_oversight: full_before_action | threshold_partial | monitoring_only | none | unknown\n"
        "- existing_controls: liste parmi [sso_auth, waf_gateway, dlp_filtering, encryption_kms, sandbox_isolation, read_only_access, human_validation_full, human_validation_threshold, siem_connected]\n"
        "- generates_synthetic_media: bool\n"
        "- annex_iii_domain: none | employment_hr | credit_scoring | biometrics | critical_infra | education | law_enforcement | essential_services\n"
        "- search_keywords_en: 2 à 5 termes techniques EN précis pour MITRE ATLAS / OWASP / NIST (ex: 'model extraction', 'supply chain', 'MLOps pipeline', 'memory poisoning', 'evasion', 'edge device')\n"
        "Respecte strictement les négations ; n'invente pas ce qui n'est pas mentionné."
    )
    out = await llm_client.generate_json(
        system_prompt=system_prompt,
        user_data=text.strip()[:2200],
        max_tokens=280,
        use_strict_schema=False,
    )
    if not isinstance(out, dict):
        return base

    valid_intents = {"build_or_deploy_ai", "regulatory_lookup", "defend_against_ai_attack", "shadow_ai_governance"}
    valid_modes = {"risk_direct", "compliance_audit"}
    valid_roles = {"provider", "deployer", "importer", "distributor", "unknown"}
    valid_orgs = {"private_enterprise", "bank_insurance", "public_authority", "healthcare", "unknown"}
    valid_comps = {
        "llm", "chatbot", "rag_vector_db", "agent_autonomous", "multi_agent", "mcp_tools",
        "mlops_pipeline", "inference_api", "edge_iot", "third_party_saas",
        "predictive_scoring", "biometrics", "media_generation", "siem_soc",
    }
    valid_acts = {"read_only", "write_erp_api", "financial_transactions", "code_execution", "automated_decision", "edr_containment", "public_publication"}
    valid_overs = {"full_before_action", "threshold_partial", "monitoring_only", "none", "unknown"}
    valid_ctrls = {"sso_auth", "waf_gateway", "dlp_filtering", "encryption_kms", "sandbox_isolation", "read_only_access", "human_validation_full", "human_validation_threshold", "siem_connected"}
    valid_a3 = {"none", "employment_hr", "credit_scoring", "biometrics", "critical_infra", "education", "law_enforcement", "essential_services"}

    # Invariant absolu : le repli sémantique enrichit les attributs techniques/domaine mais ne détourne jamais
    # query_intent vers regulatory_lookup ou defend_against_ai_attack (déjà détectés de façon fiable en déterministe).
    llm_intent = out.get("query_intent")
    if llm_intent == "shadow_ai_governance" and base.query_intent == "build_or_deploy_ai" and not base.components:
        base.query_intent = llm_intent
    if out.get("display_mode") in valid_modes and base.display_mode != "compliance_audit" and not base.requested_frameworks and not base.asks_sanctions_or_dates:
        base.display_mode = out["display_mode"]
    if base.actor_role == "unknown" and out.get("actor_role") in valid_roles:
        base.actor_role = out["actor_role"]
    if base.org_type == "unknown" and out.get("org_type") in valid_orgs:
        base.org_type = out["org_type"]
    # Composants techniques stricts : n'accepter depuis le 3B que les composants génériques non-hallucinogènes
    # (jamais inventer rag_vector_db, mcp_tools, agent_autonomous, inference_api ou siem_soc s'ils ne figurent pas dans le texte)
    safe_llm_comps = {"llm", "chatbot", "predictive_scoring", "media_generation", "edge_iot", "third_party_saas"}
    for c in (out.get("components") or []):
        if c in safe_llm_comps and c not in base.components and f"no_{c}" not in base.negations:
            base.components.append(c)
    for a in (out.get("action_capabilities") or []):
        if a in valid_acts and a not in base.action_capabilities:
            if not (a != "read_only" and "no_write_actions" in base.negations):
                base.action_capabilities.append(a)
    for ctrl in (out.get("existing_controls") or []):
        if ctrl in valid_ctrls and ctrl not in base.existing_controls:
            base.existing_controls.append(ctrl)
    if base.human_oversight == "unknown" and out.get("human_oversight") in valid_overs:
        base.human_oversight = out["human_oversight"]
    if out.get("generates_synthetic_media") is True and base.query_intent != "defend_against_ai_attack":
        base.generates_synthetic_media = True
    if base.annex_iii_domain == "none" and out.get("annex_iii_domain") in valid_a3:
        base.annex_iii_domain = out["annex_iii_domain"]
    for kw in (out.get("search_keywords_en") or [])[:5]:
        s = str(kw or "").strip()
        if 3 <= len(s) <= 60 and s not in base.search_keywords_en:
            base.search_keywords_en.append(s)

    return base


def patch_fact_sheet(base: SystemFactSheet, refinement: str) -> SystemFactSheet:
    """Applique une mutation structurée (additive et soustractive) directement sur `SystemFactSheet`.

    Garantit qu'une chaîne de 3 à 5 précisions dans le chat de suivi met à jour exactement
    les attributs modifiés (rôle, composants, écritures, contrôles, supervision, Annexe III/I)
    sans jamais laisser traîner un ancien drapeau contredit.
    """
    patched = base.model_copy(deep=True)
    delta = extract_fact_sheet(refinement)
    low = (refinement or "").lower()

    def _add_unique(lst: list[str], vals: list[str]) -> None:
        for v in vals:
            if v and v not in lst:
                lst.append(v)

    def _remove_any(lst: list[str], to_drop: set[str]) -> list[str]:
        return [x for x in lst if x not in to_drop]

    # 0. Bascule d'intention ou remise à zéro partielle ("ce n'est plus un projet interne", "juste un chatbot")
    if delta.query_intent == "defend_against_ai_attack" and _re_search(
        r"\b(plus\s+(?:du\s+tout\s+)?un\s+projet|en\s+fait\s+on\s+subit|finalement\s+.*subit)\b",
        low,
    ):
        patched.query_intent = "defend_against_ai_attack"
        patched.components = []
        patched.action_capabilities = []
        patched.annex_iii_domain = "none"
        patched.art25_requalification_cues = []
        patched.negations = []
        return patched

    if _re_search(r"\b(juste\s+un\s+chatbot|uniquement\s+un\s+chatbot|simple\s+chatbot)\b", low):
        patched.components = ["chatbot"]
        patched.action_capabilities = ["read_only"]
        patched.annex_iii_domain = "none"
        patched.art25_requalification_cues = []
        patched.negations = ["no_write_actions"]
        patched.existing_controls = [c for c in patched.existing_controls if c != "human_validation_threshold"]
        return patched

    # 1. Passage en lecture seule / retrait d'actions d'écriture / suppression MCP / agent / RAG
    goes_read_only = bool(_re_search(
        r"\b(lecture\s+seule|read-?only|sans\s+(?:écriture|ecriture|action\s+d['’]écriture|remboursement|virement|paiement))\b",
        low,
    ))
    drops_mcp = bool(_re_search(
        r"\b(sans\s+(?:serveur\s+)?mcp|retire\w*\s+(?:le\s+)?(?:serveur\s+)?mcp|supprime\w*\s+(?:le\s+)?(?:serveur\s+)?mcp|plus\s+de\s+(?:serveur\s+)?mcp)\b",
        low,
    ))
    drops_agent = bool(_re_search(
        r"\b(sans\s+agent\w*|retire\w*\s+l['’]agent|supprime\w*\s+l['’]agent|plus\s+d['’]agent|pas\s+d['’]agent)\b",
        low,
    ))
    drops_rag = bool(_re_search(
        r"\b(sans\s+(?:rag|base\s+vectorielle)|retire\w*\s+le\s+rag|supprime\w*\s+le\s+rag|plus\s+de\s+rag)\b",
        low,
    ))

    if goes_read_only:
        patched.action_capabilities = _remove_any(
            patched.action_capabilities,
            {"write_erp_api", "financial_transactions", "code_execution", "edr_containment"},
        )
        _add_unique(patched.action_capabilities, ["read_only"])
        _add_unique(patched.existing_controls, ["read_only_access"])
        _add_unique(patched.negations, ["no_write_actions"])
        # Un passage en lecture seule sans écriture supprime l'autonomie d'écriture agentique
        if drops_mcp or "mcp_tools" in patched.components:
            patched.components = _remove_any(patched.components, {"mcp_tools"})
        if not _re_search(r"\b(garde\w*\s+l['’]agent|agent\s+en\s+lecture)\b", low):
            patched.components = _remove_any(patched.components, {"agent_autonomous", "multi_agent"})
    if drops_mcp:
        patched.components = _remove_any(patched.components, {"mcp_tools"})
        _add_unique(patched.negations, ["no_mcp_tools"])
    if drops_agent:
        patched.components = _remove_any(patched.components, {"agent_autonomous", "multi_agent"})
        _add_unique(patched.negations, ["no_agent_autonomous"])
    if drops_rag:
        patched.components = _remove_any(patched.components, {"rag_vector_db"})
        patched.missing_controls = _remove_any(patched.missing_controls, {"no_rag_acl"})
        _add_unique(patched.negations, ["no_rag_vector_db"])

    # 2. Composants, entrées, données, capacités additives (respectant les retraits ci-dessus + purge des négations réactivées)
    if delta.components:
        for c in delta.components:
            if c == "mcp_tools" and drops_mcp:
                continue
            if c in ("agent_autonomous", "multi_agent") and (drops_agent or goes_read_only):
                continue
            if c == "rag_vector_db" and drops_rag:
                continue
            if c not in patched.components:
                patched.components.append(c)
            # Purger toute ancienne négation contredite par la réactivation
            patched.negations = _remove_any(patched.negations, {f"no_{c}"})
    _add_unique(patched.untrusted_inputs, delta.untrusted_inputs)
    _add_unique(patched.sensitive_data, delta.sensitive_data)
    if not goes_read_only:
        _add_unique(patched.action_capabilities, delta.action_capabilities)
        if any(a in patched.action_capabilities for a in ("write_erp_api", "financial_transactions", "code_execution")):
            patched.action_capabilities = _remove_any(patched.action_capabilities, {"read_only"})
            patched.existing_controls = _remove_any(patched.existing_controls, {"read_only_access"})
            patched.negations = _remove_any(patched.negations, {"no_write_actions"})

    # 3. Contrôles existants vs contrôles manquants (réconciliation symétrique)
    _add_unique(patched.existing_controls, delta.existing_controls)
    _add_unique(patched.missing_controls, delta.missing_controls)
    if "rag_acl" in delta.existing_controls or _re_search(r"\b(cloisonnement\s+(?:acl|rbac|strict|par\s+utilisateur)|acl\s+strict)\b", low):
        _add_unique(patched.existing_controls, ["rag_acl"])
        patched.missing_controls = _remove_any(patched.missing_controls, {"no_rag_acl"})
    if _re_search(r"\b(rate\s*limit\w*|limitation\s+de\s+débit|quotas?)\b", low) and not _has_negated(low, r"rate\s*limit\w*|limitation\s+de\s+débit|quota"):
        patched.missing_controls = _remove_any(patched.missing_controls, {"no_rate_limit"})
    if _re_search(r"\b(signature|cosign|safetensors|sbom|ai-bom|scan\s+d['’]artefacts)\b", low) and not _has_negated(low, r"signature|scan"):
        patched.missing_controls = _remove_any(patched.missing_controls, {"no_integrity_check"})
    if "no_rag_acl" in delta.missing_controls:
        patched.existing_controls = _remove_any(patched.existing_controls, {"rag_acl"})

    # 4. Supervision humaine
    if delta.human_oversight != "unknown":
        patched.human_oversight = delta.human_oversight
        if delta.oversight_detail:
            patched.oversight_detail = delta.oversight_detail
        if delta.human_oversight == "full_before_action":
            patched.existing_controls = _remove_any(patched.existing_controls, {"human_validation_threshold"})
            _add_unique(patched.existing_controls, ["human_validation_full"])
        elif delta.human_oversight == "none":
            patched.existing_controls = _remove_any(patched.existing_controls, {"human_validation_full", "human_validation_threshold"})

    # 5. Rôle acteur, Art. 25, modèle, organisation, juridiction, exposition
    if delta.actor_role != "unknown":
        patched.actor_role = delta.actor_role
    if delta.art25_requalification_cues:
        _add_unique(patched.art25_requalification_cues, delta.art25_requalification_cues)
    if _re_search(r"\b(sans\s+marque\s+blanche|pas\s+de\s+marque\s+blanche|ni\s+(?:de\s+)?marque\s+blanche|pas\s+de\s+revente|usage\s+purement\s+interne)\b", low):
        patched.art25_requalification_cues = _remove_any(patched.art25_requalification_cues, {"white_label_rebrand"})
    if delta.model_origin != "unknown":
        patched.model_origin = delta.model_origin
    if delta.org_type != "unknown":
        patched.org_type = delta.org_type
    if delta.jurisdiction != "unknown":
        patched.jurisdiction = delta.jurisdiction
    if delta.public_facing != "unknown":
        patched.public_facing = delta.public_facing
    if delta.generates_synthetic_media:
        patched.generates_synthetic_media = True

    # 6. Qualifications réglementaires (Annexe III, Annexe I, Art. 6(3), Art. 5)
    if delta.annex_iii_domain != "none":
        patched.annex_iii_domain = delta.annex_iii_domain
    elif _re_search(r"\b(hors\s+(?:rh|recrutement|crédit|annexe\s*iii)|pas\s+de\s+(?:recrutement|scoring|biométrie))\b", low):
        patched.annex_iii_domain = "none"
    if delta.annex_i_product_safety:
        patched.annex_i_product_safety = True
    if delta.art6_3_preparatory_cue:
        patched.art6_3_preparatory_cue = True
    if delta.prohibited_cues != "none":
        patched.prohibited_cues = delta.prohibited_cues

    _add_unique(patched.requested_frameworks, delta.requested_frameworks)
    _add_unique(patched.unloaded_paid_norms, delta.unloaded_paid_norms)
    _add_unique(patched.out_of_base_regulations, delta.out_of_base_regulations)
    _add_unique(patched.secondary_signals, delta.secondary_signals)
    if delta.asks_sanctions_or_dates:
        patched.asks_sanctions_or_dates = True

    return patched
