"""src/cartographe/retrieve/fr_labels.py — Couche de lisibilité française (Vague 2).

Fournit des titres français naturels et des intitulés de sujets AI Act clairs pour
les référentiels anglophones (OWASP LLM/Agentic, MITRE ATLAS, MITRE D3FEND, NIST)
tout en conservant systématiquement le code et l'intitulé officiel source (R1/R3).
"""

from __future__ import annotations

import re

# Titres thématiques officiels des articles opérateurs clés du Règlement (UE) 2024/1689 (AI Act)
AI_ACT_ARTICLE_TOPICS: dict[int, str] = {
    4: "Maîtrise de l'IA (formation des équipes)",
    5: "Pratiques d'IA interdites",
    6: "Classification des systèmes d'IA à haut risque",
    8: "Conformité aux exigences (haut risque)",
    9: "Système de gestion des risques",
    10: "Données et gouvernance des données",
    11: "Documentation technique",
    12: "Enregistrement et journalisation automatique",
    13: "Transparence et notice d'utilisation",
    14: "Contrôle humain (supervision)",
    15: "Exactitude, robustesse et cybersécurité",
    16: "Obligations des fournisseurs (haut risque)",
    17: "Système de gestion de la qualité",
    18: "Conservation de la documentation",
    19: "Journaux générés automatiquement",
    20: "Mesures correctives et devoir d'information",
    21: "Coopération avec les autorités compétentes",
    22: "Mandataires des fournisseurs de SIA à haut risque",
    23: "Obligations des importateurs",
    24: "Obligations des distributeurs",
    25: "Responsabilités tout au long de la chaîne de valeur IA",
    26: "Obligations des déployeurs (haut risque)",
    27: "Analyse d'impact sur les droits fondamentaux (FRIA)",
    43: "Évaluation de la conformité",
    47: "Déclaration UE de conformité",
    48: "Marquage CE de conformité",
    49: "Enregistrement dans la base de données de l'UE",
    50: "Obligations de transparence (interactions & contenus IA)",
    51: "Classification des modèles GPAI à risque systémique",
    52: "Procédure de notification (modèles GPAI à risque systémique)",
    53: "Obligations des fournisseurs de modèles GPAI",
    54: "Mandataires des fournisseurs de modèles GPAI",
    55: "Modèles GPAI présentant un risque systémique",
    72: "Surveillance après commercialisation",
    73: "Signalement des incidents graves",
    86: "Droit à une explication des décisions individuelles",
    99: "Sanctions administratives",
    101: "Amendes applicables aux modèles GPAI",
    113: "Entrée en vigueur et calendrier d'application",
}

# Traductions françaises curées pour les identifiants majeurs OWASP / ATLAS / D3FEND / NIST
CODE_FR_TITLES: dict[str, str] = {
    # OWASP Top 10 LLM 2026 (renumérotation officielle 2026 — évaluée avant les codes nus 2025)
    "LLM01:2026": "Injection de prompt (Prompt Injection)",
    "LLM02:2026": "Divulgation d'informations sensibles",
    "LLM03:2026": "Autonomie excessive (Excessive Agency)",
    "LLM04:2026": "Vulnérabilités de la chaîne d'approvisionnement IA",
    "LLM05:2026": "Empoisonnement des données et du modèle",
    "LLM06:2026": "Consommation non bornée de ressources",
    "LLM07:2026": "Désinformation et hallucinations",
    "LLM08:2026": "Exposition du contexte caché / prompt système",
    "LLM09:2026": "Faiblesses des vecteurs et embeddings (RAG)",
    "LLM10:2026": "Traitement non sécurisé des sorties",
    # OWASP Top 10 LLM 2025 (numérotation 2025)
    "LLM01": "Injection de prompt (Prompt Injection)",
    "LLM02": "Divulgation d'informations sensibles",
    "LLM03": "Vulnérabilités de la chaîne d'approvisionnement IA",
    "LLM04": "Empoisonnement des données et du modèle",
    "LLM05": "Traitement non sécurisé des sorties",
    "LLM06": "Autonomie excessive (Excessive Agency)",
    "LLM07": "Fuite du prompt système",
    "LLM08": "Faiblesses des vecteurs et embeddings (RAG)",
    "LLM09": "Désinformation et hallucinations",
    "LLM10": "Consommation non bornée de ressources",
    # OWASP Top 10 Agentic (2026)
    "ASI01": "Détournement d'objectif de l'agent",
    "ASI02": "Détournement et exploitation d'outils (API/MCP)",
    "ASI03": "Abus d'identité et de privilèges agentiques",
    "ASI04": "Chaîne d'approvisionnement agentique compromise",
    "ASI05": "Exécution de code inattendue (RCE)",
    "ASI06": "Empoisonnement de la mémoire et du contexte",
    "ASI07": "Communication inter-agents non sécurisée",
    "ASI08": "Défaillances en cascade",
    "ASI09": "Exploitation de la confiance humaine",
    "ASI10": "Agents hors de contrôle (Rogue Agents)",
    # MITRE ATLAS Techniques majeures
    "AML.T0002": "Acquisition d'artefacts IA publics",
    "AML.T0002.002": "Exposition de la configuration de l'agent IA",
    "AML.T0005": "Réplication du comportement du modèle IA",
    "AML.T0006": "Scan actif des surfaces d'inférence IA",
    "AML.T0010": "Compromission de la chaîne d'approvisionnement ML",
    "AML.T0015": "Évasion du modèle IA (contournement détection)",
    "AML.T0016": "Acquisition de capacités offensives IA",
    "AML.T0018": "Manipulation et empoisonnement du modèle IA",
    "AML.T0018.000": "Empoisonnement du modèle IA › Manipulation des poids",
    "AML.T0020": "Empoisonnement des données d'entraînement",
    "AML.T0024": "Exfiltration via l'API d'inférence",
    "AML.T0024.000": "Inférence d'appartenance (Membership Inference)",
    "AML.T0024.001": "Inversion de modèle (reconstruction de données)",
    "AML.T0024.002": "Extraction de modèle via requêtes API",
    "AML.T0025": "Exfiltration de données sensibles par voie cyber",
    "AML.T0029": "Déni de service sur le service IA",
    "AML.T0031": "Érosion de l'intégrité du modèle IA",
    "AML.T0034": "Épuisement des coûts et ressources IA",
    "AML.T0034.002": "Consommation abusive de ressources par agent",
    "AML.T0035": "Collecte d'artefacts et poids de modèles IA",
    "AML.T0040": "Accès abusif à l'API d'inférence du modèle",
    "AML.T0041": "Accès physique à l'environnement du modèle (Edge/capteurs)",
    "AML.T0043": "Fabrication de données adversariales (évasion)",
    "AML.T0044": "Accès complet au modèle IA (vol de poids)",
    "AML.T0046": "Saturation du système IA par données parasites",
    "AML.T0048": "Impact externe sur la fiabilité du système IA",
    "AML.T0051": "Injection de prompt LLM",
    "AML.T0051.000": "Injection de prompt › Directe",
    "AML.T0051.001": "Injection de prompt › Indirecte (via données/emails)",
    "AML.T0052": "Hameçonnage assisté par IA (Phishing)",
    "AML.T0052.000": "Hameçonnage ciblé par ingénierie sociale LLM",
    "AML.T0053": "Invocation non autorisée d'outils par agent IA",
    "AML.T0054": "Contournement des garde-fous (Jailbreak)",
    "AML.T0057": "Fuite de données via LLM",
    "AML.T0059": "Dégradation de l'intégrité du jeu de données",
    "AML.T0063": "Découverte et collecte des sorties du modèle IA",
    "AML.T0064": "Repérage de cibles indexées dans la base RAG",
    "AML.T0070": "Empoisonnement de la base RAG",
    "AML.T0071": "Injection de fausses entrées dans la base RAG",
    "AML.T0073": "Usurpation d'identité (Impersonation)",
    "AML.T0080": "Empoisonnement du contexte et de la mémoire de l'agent",
    "AML.T0082": "Vol d'identifiants via la base RAG",
    "AML.T0085": "Collecte de données depuis les services IA",
    "AML.T0086": "Exfiltration via invocation d'outils par l'agent IA",
    "AML.T0088": "Génération de deepfakes (usurpation audio/vidéo)",
    "AML.T0098": "Vol d'identifiants via outils d'agent IA",
    "AML.T0099": "Empoisonnement de données via outil d'agent IA",
    "AML.T0101": "Destruction de données via outil d'agent IA",
    "AML.T0109": "Retrait malveillant d'artefact IA (Supply Chain Rug Pull)",
    "AML.T0110": "Empoisonnement d'outil / serveur MCP d'agent IA",
    "AML.T0114": "Exploitation de l'interface web du service IA",
    "AML.T0129": "Déclencheurs cachés dans des entrées multimodales",
    "AML.T0130": "Biais forcé des réponses de l'agent IA",
    "AML.T0131": "Liens piégés générés par l'assistant IA",
    "AML.T0132": "Services IA mal configurés ou exposés publiquement",
    "AML.T0136": "Exfiltration via l'interface utilisateur IA",
    "AML.T0137": "Extraction d'informations d'entraînement depuis le modèle",
    "AML.T0138": "Effacement de traces d'attaque (Indicator Removal)",
    "AML.T0144": "Récupération des paramètres internes du modèle IA",
    "AML.T0145": "Empoisonnement de l'environnement d'apprentissage d'agent",
    # MITRE ATLAS Mitigations majeures (vérifiées 1:1 contre ATLAS 2026.10 officiel)
    "AML.M0000": "Limitation de la divulgation publique d'informations",
    "AML.M0002": "Obfuscation des sorties du modèle IA prédictif",
    "AML.M0003": "Durcissement du modèle contre l'évasion",
    "AML.M0004": "Limitation du débit et des requêtes vers le service IA",
    "AML.M0007": "Assainissement des données d'entraînement",
    "AML.M0015": "Détection des entrées adversariales (IA prédictive)",
    "AML.M0016": "Analyse et scan de vulnérabilités",
    "AML.M0018": "Formation et sensibilisation des équipes IA",
    "AML.M0019": "Contrôle d'accès aux modèles et données IA en production",
    "AML.M0020": "Garde-fous (Guardrails) pour IA générative",
    "AML.M0022": "Alignement de sécurité du modèle génératif",
    "AML.M0023": "Inventaire des composants IA (AI-BOM)",
    "AML.M0024": "Journalisation et télémétrie IA (Monitoring)",
    "AML.M0028": "Contrôle d'accès aux outils de l'agent IA",
    "AML.M0033": "Validation des entrées et sorties de l'agent",
    "AML.M0042": "Programme de veille sur les menaces IA (Threat Intelligence)",
    # MITRE D3FEND
    "D3-NTA": "Analyse du trafic réseau (Network Traffic Analysis)",
    "D3-OSM": "Supervision du système d'exploitation (OS Monitoring)",
    "D3-PA": "Analyse des processus système",
    "D3-SCA": "Analyse des appels système",
    "D3-ITF": "Filtrage du trafic entrant",
    "D3-DA": "Analyse dynamique comportementale",
    "D3-FA": "Analyse de fichiers",
    "D3-FIM": "Surveillance d'intégrité des fichiers et artefacts (FIM)",
    "D3-IAA": "Analyse comportementale des identifiants et comptes",
    "D3-MFA": "Authentification multi-facteurs",
    "D3-IAM": "Gestion des identités et accès",
    # NIST 800-53 r5
    "SI-4": "Surveillance continue du système et détection",
    "AU-6": "Revue, analyse et corrélation des journaux d'audit",
    "AC-6": "Principe du moindre privilège",
    "AC-2": "Gestion des comptes et droits d'accès",
    "AC-8": "Notification et bannière d'utilisation du système",
    "AC-21": "Contrôle du partage d'informations",
    "IA-2": "Identification et authentification forte (MFA)",
    "IR-4": "Traitement et réponse aux incidents de sécurité",
    "SC-7": "Protection et filtrage des frontières réseau",
    "SI-7": "Contrôle d'intégrité des logiciels et données",
    "RA-5": "Surveillance et analyse des vulnérabilités",
}

# Mots-clés anglais -> intitulés français pour NIST AI 600-1 & techniques génériques
KEYWORD_FR_MAP: list[tuple[str, str]] = [
    ("harmful bias", "Biais préjudiciables et risques de discrimination"),
    ("data privacy", "Atteinte à la confidentialité et aux données personnelles"),
    ("confabulation", "Hallucinations et informations erronées (Confabulation)"),
    ("information integrity", "Atteinte à l'intégrité de l'information"),
    ("information security", "Sécurité des systèmes et données IA"),
    ("human-ai configuration", "Défaut de supervision et configuration Humain-IA"),
    ("value chain and component", "Risques de la chaîne de valeur et des composants tiers"),
    ("intellectual property", "Risques de propriété intellectuelle et droits d'auteur"),
    ("dangerous, violent, or hateful", "Génération de contenus dangereux ou illicites"),
    ("obscene, degrading", "Génération de contenus abusifs ou dégradants"),
    ("environmental impacts", "Impacts environnementaux et consommation énergétique"),
    ("cbrn", "Risques liés aux usages critiques (CBRN)"),
    ("homogenization", "Homogénéisation et biais systémiques du modèle"),
    ("restrict ai agent tool invocation", "Restreindre l'invocation d'outils d'agent sur données non fiables"),
    ("enforce access controls for ai agent", "Imposer un contrôle d'accès strict sur les outils de l'agent IA"),
    ("segmentation of ai agent", "Isoler et segmenter l'environnement d'exécution de l'agent"),
    ("ai telemetry logging", "Journalisation et télémétrie des actions de l'IA"),
    ("control access to ai models and data", "Contrôler les accès aux modèles et bases de données IA"),
    ("predictive ai output obfuscation", "Limiter l'exposition des scores bruts en sortie de modèle"),
    ("threat intelligence program", "Programme de veille sur les menaces IA"),
    ("maintain an ai bill of materials", "Maintenir un inventaire des composants IA (AI-BOM)"),
]


def format_display_title(
    source_id: str,
    source_ref: str,
    raw_title: str,
    parent_label: str | None = None,
    raw_text: str | None = None,
) -> tuple[str, str | None]:
    """Retourne (titre_fr_clair, sous_titre_officiel_si_different)."""
    sref = (source_ref or "").strip()
    clean_raw = re.sub(r"\s+", " ", (raw_title or "").replace("\xa0", " ")).strip()

    # 1. AI Act : corriger le numéro de paragraphe HTML (<p> index) par le VRAI numéro juridique en début de texte ("1. ...", "2. ...")
    if source_id == "ai-act":
        m = re.search(r"Art\.\s*(\d+)", sref)
        art_num = int(m.group(1)) if m else 0
        display_ref = sref
        body_check = re.sub(r"\s+", " ", (raw_text or "").replace("\xa0", " ")).strip()
        m_real = re.match(r"^(\d+)\.\s+", body_check) or re.search(r"Art\.\s*\d+\(\d+\):\s*(\d+)\.\s+", clean_raw)
        # Ne jamais réécrire un nœud d'Annexe rangé par erreur sous Art. 113(x) en faux Art. 113(3)
        is_art113_annex_leak = art_num == 113 and bool(re.search(r"(?:système\s+de\s+gestion|annexe|fournisseur|documentation\s+technique)", body_check, re.I))
        if art_num and m_real and not is_art113_annex_leak:
            display_ref = f"Art. {art_num}({m_real.group(1)})"
        elif art_num and re.search(r"exploite\s+les\s+[ée]ventuelles\s+vuln[ée]rabilit", body_check, re.I):
            display_ref = f"Art. {art_num}(1)(b)"
        elif art_num and re.search(r"techniques\s+subliminales", body_check, re.I):
            display_ref = f"Art. {art_num}(1)(a)"
        topic = AI_ACT_ARTICLE_TOPICS.get(art_num)
        cleaned = re.sub(r"^Art\.\s*\d+\(\d+\):\s*(?:\d+\.\s*)?", f"{display_ref} — ", clean_raw)
        is_frag = cleaned.endswith(":") or len(cleaned) < 22 or bool(re.search(r"Art\.\s*\d+(?:\(\d+\))?:\s*[a-zà-ÿ]", cleaned))
        if topic and is_frag:
            return f"{display_ref} — {topic}", None
        if topic and not any(w in cleaned.lower() for w in topic.lower().split()[:2]):
            return f"{display_ref} · {topic}", cleaned if cleaned != display_ref else None
        return cleaned, None

    # 2. Recherche directe par code normalisé (OWASP, ATLAS, D3FEND, NIST 800-53)
    # Ne pas écraser les mitigations OWASP ("LLM06:2026 Prevention 1") par le nom du risque parent !
    is_owasp_mitigation = bool(re.search(r"\b(prevention|mitigation|defense|control)\b", sref, re.I))
    code_candidates: list[str] = []
    for pat in (
        r"(LLM\d{2}:202[56])",
        r"(LLM\d{2})",
        r"(ASI\d{2})",
        r"(AML\.[A-Z]+\d+(?:\.\d+)?)",
        r"(D3-[A-Z]+)",
        r"\b([A-Z]{2}-\d+)\b",
    ):
        m = re.search(pat, f"{sref} {clean_raw}")
        if m:
            c = m.group(1)
            if is_owasp_mitigation and (c.startswith("LLM") or c.startswith("ASI")):
                continue
            code_candidates.append(c)

    for code in code_candidates:
        if code in CODE_FR_TITLES:
            fr_name = CODE_FR_TITLES[code]
            official = clean_raw if clean_raw.lower() != fr_name.lower() else None
            return f"{code} — {fr_name}", official

    # 3. Recherche par motif mot-clé (NIST AI 600-1, mitigations ATLAS longues)
    low_raw = clean_raw.lower()
    for kw, fr_label in KEYWORD_FR_MAP:
        if kw in low_raw:
            prefix = f"{sref} — " if sref and sref.lower() not in low_raw and len(sref) <= 22 else ""
            return f"{prefix}{fr_label}", clean_raw

    # 4. Sous-technique ATLAS sans traduction dédiée : préfixer par la technique parente (évite "Indirect" ou "Models" seul)
    if parent_label and parent_label.lower() not in low_raw:
        combined = f"{parent_label} › {clean_raw}"
        return combined, sref if sref else None

    return clean_raw, None
