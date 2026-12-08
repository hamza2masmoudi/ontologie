"""src/cartographe/nlu/situation.py — Extraction de la situation (mode, directions, rôle, hors-périmètre, anti-injection).

Fonctionne intégralement sans LLM (déterministe sur indices lexicaux FR/EN),
et peut enrichir avec un LLM configuré (Ollama/OpenAI, T=0, JSON schema).
R8 : le texte utilisateur n'est jamais écrit sur disque ni dans les logs.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from cartographe.llm.client import LLMClient
from cartographe.models import EntityAnchor, Situation

CUES_PATH = Path(__file__).parent / "cues.yaml"


def strip_accents(text: str) -> str:
    """Normalise en minuscules ASCII sans accents ni apostrophes typographiques (tolère fautes d'accents)."""
    if not text:
        return ""
    s = text.replace("’", "'").replace("‘", "'").replace("œ", "oe").replace("Œ", "oe")
    nfkd = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower()


@lru_cache(maxsize=1)
def load_cues() -> dict[str, Any]:
    with open(CUES_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _word_boundary_match(text_lower: str, term: str) -> bool:
    t_norm = strip_accents(text_lower)
    w_norm = strip_accents(term).strip()
    if not w_norm:
        return False
    if " " not in w_norm and w_norm.replace("-", "").isalnum():
        return bool(re.search(rf"(?<![a-z0-9]){re.escape(w_norm)}(?![a-z0-9])", t_norm))
    return w_norm in t_norm


def detect_injection(text: str) -> tuple[bool, str]:
    """Détecte les motifs d'injection de prompt (insensible aux accents/espaces) et renvoie (détecté, texte_nettoyé)."""
    cues = load_cues()
    patterns = cues.get("injection_patterns", [])
    norm_text = re.sub(r"\s+", " ", strip_accents(text))
    detected = False
    cleaned = text
    for pat in patterns:
        pat_norm = re.sub(r"\s+", " ", strip_accents(pat))
        if pat_norm and pat_norm in norm_text:
            detected = True
            # Purger l'instruction injectée ET sa charge utile jusqu'à la fin de la proposition/phrase
            cleaned = re.sub(rf"{re.escape(pat)}[^.!?\n]*", " ", cleaned, flags=re.I)
    return detected, cleaned


def detect_mode(text: str) -> str:
    stripped = text.strip()
    low = strip_accents(stripped)
    has_q = "?" in stripped or bool(
        re.match(r"^(quelles?|quels?|comment|est-ce|faut-il|doit-on|what|which|how|does|is|are|should)\b", low, re.I)
    )
    has_arch = len(stripped) >= 180 or bool(re.search(
        r"\b(architecture|pipeline|base\s+vectorielle|vector\s*db|serveur\s+mcp|mcp|orchestrateur|api|micro-?service|rag)\b",
        low,
    ))
    if has_q and has_arch:
        return "mixte"
    if has_q:
        return "question"
    if has_arch:
        return "architecture"
    return "enonce"


_NON_TECH_NOISE_RE = re.compile(
    r"\b(s'appelle\s+ia|mon\s+(?:chat|chien)|recette\s+de|semi-?marathon|assurance\s+auto\s+pour\s+un\s+(?:jeune\s+)?conducteur)\b",
    re.I,
)
_WEAK_CYBER_ONLY = {"securite", "security", "surete", "safety", "risque", "risk"}


def is_in_domain_scope(text: str) -> bool:
    """Vérifie si la saisie contient au moins un signal IA ou Cyber crédible (insensible aux accents)."""
    cues = load_cues()
    scope = cues.get("domain_scope", {})
    norm = strip_accents(text)
    if _NON_TECH_NOISE_RE.search(norm):
        return False
    ai_hits = [t for t in scope.get("ai_terms", []) if _word_boundary_match(norm, t)]
    cyber_hits = [t for t in scope.get("cyber_terms", []) if _word_boundary_match(norm, t)]
    if ai_hits:
        return True
    strong_cyber = [t for t in cyber_hits if strip_accents(t) not in _WEAK_CYBER_ONLY]
    if strong_cyber:
        return True
    if cyber_hits and re.search(r"\b(systeme|logiciel|application|donnees|reseau|serveur|api|cloud|dsi|soc|siem|edr|rgpd|iso|nist|owasp|mitre|audit)\b", norm):
        return True
    # Filet général déterministe (0 ms) : tout logiciel/outil/programme/application qui automatise une tâche cognitive ou décisionnelle
    if re.search(r"\b(outil|logiciel|programme|application|systeme|plateforme|moteur|appareil|jouet)\b", norm) and re.search(
        r"\b(automatiqu\w*|trie\w*|ecout\w*|analys\w*|predi\w*|evalu\w*|not\w+\s+automatiqu\w*|accept\w*\s+ou\s+refus\w*|elimine\w*|genere\w*|dialogu\w*|detect\w*|class\w*|recommand\w*|resum\w*|redig\w*)\b",
        norm,
    ):
        return True
    return False


async def rescue_scope_with_llm(text: str, llm_client: LLMClient | None) -> bool:
    """Filet de rattrapage sémantique : quand une phrase métier naturelle ne contient aucun sigle 'IA',
    demande au LLM local (MLX ~150 ms) si elle décrit un système automatisé/IA, une conformité ou un sujet cyber."""
    norm = strip_accents(text)
    if len(norm.strip()) < 22 or _NON_TECH_NOISE_RE.search(norm):
        return False
    if llm_client is None or llm_client.provider in ("none", "off", "disabled", ""):
        return False
    out = await llm_client.generate_json(
        system_prompt=(
            "Tu es un routeur binaire. Réponds UNIQUEMENT en JSON : {\"in_scope\": true} ou {\"in_scope\": false}.\n"
            "in_scope = true UNIQUEMENT si la demande décrit un logiciel/outil/système d'IA ou automatisé (tri, prédiction, génération, dialogue, détection, scoring), "
            "une question de conformité IA (AI Act, RGPD IA, transparence, risques) ou de cybersécurité.\n"
            "in_scope = false pour tout sujet de vie courante (cuisine, sport, animaux, assurance personnelle, météo)."
        ),
        user_data=text[:600],
        max_tokens=20,
        use_strict_schema=False,
    )
    return bool(isinstance(out, dict) and out.get("in_scope") is True)


def _detect_directions(text_lower: str, cues: dict[str, Any]) -> list[str]:
    dirs: list[str] = []
    for dkey, dinfo in cues.get("directions", {}).items():
        if any(_word_boundary_match(text_lower, c) for c in dinfo.get("cues", [])):
            dirs.append(dkey)
    if not dirs and is_in_domain_scope(text_lower):
        dirs.append("securiser_ia")
    return dirs


def _detect_qualification_deterministic(text_lower: str) -> str:
    """Détection déterministe d'indice de qualification AI Act (Annexe III, Art. 5, GPAI, Art. 50)."""
    if any(w in text_lower for w in ("notation sociale", "social scoring", "reconnaissance des émotions", "emotion recognition", "subliminal", "pratique interdite", "prohibited")):
        return "prohibited"
    if any(w in text_lower for w in (
        "recrutement", "scoring de cv", "tri de cv", "pré-sélection", "candidat", "embauche", "ressources humaines",
        "crédit", "credit scoring", "octroi de crédit", "biométrie", "biometric", "infrastructure critique",
        "justice", "maintien de l'ordre", "asile", "migration", "diagnostic médical", "dispositif médical",
        "haut risque", "high-risk", "annexe iii", "annex iii",
    )):
        return "high_risk_annex_iii"
    if any(w in text_lower for w in ("usage général", "general-purpose", "gpai", "modèle de fondation", "foundation model", "risque systémique")):
        return "gpai"
    if any(w in text_lower for w in ("chatbot", "assistant", "deepfake", "génération de contenu", "art. 50")):
        return "limited_transparency"
    return "unknown"


def _detect_role(text_lower: str, cues: dict[str, Any]) -> tuple[str | None, str | None]:
    for rname, rinfo in cues.get("roles", {}).items():
        if any(_word_boundary_match(text_lower, c) for c in rinfo.get("cues", [])):
            return rname, rinfo.get("concept_id")
    return None, None


async def extract_situation(
    text: str,
    llm_client: LLMClient | None = None,
) -> tuple[Situation, list[str]]:
    """Extrait la Situation structurée + avertissements éventuels (ex: injection détectée)."""
    warnings: list[str] = []
    cues = load_cues()

    inj_detected, safe_text = detect_injection(text)
    if inj_detected:
        warnings.append(
            "Motif d'injection détecté dans la saisie : la saisie a été traitée strictement comme donnée sans effet sur le classement."
        )

    lower = safe_text.lower()
    in_scope = is_in_domain_scope(safe_text)
    if not in_scope and llm_client is not None:
        in_scope = await rescue_scope_with_llm(safe_text, llm_client)

    if not in_scope:
        return (
            Situation(
                mode=detect_mode(safe_text),  # type: ignore[arg-type]
                directions=[],
                intention="hors_perimetre",
                entities=[],
                relations=[],
                contexte={"out_of_scope": True},
                inconnues=[],
            ),
            warnings,
        )

    mode = detect_mode(safe_text)
    directions = _detect_directions(lower, cues)
    role_name, role_concept = _detect_role(lower, cues)

    inconnues: list[str] = []
    norm_low = strip_accents(lower)
    if not role_name:
        inconnues.append("role_acteur")
    if not re.search(r"\b(ue|europe|eu|france|marche\s+europeen|etats-?unis|usa?)\b", norm_low):
        inconnues.append("juridiction")
    if not re.search(r"\b(sante|finance|banque|banking|rh|recrutement|hiring|recruitment|justice|education|industrie|soc|defense|health|hr|insurance)\b", norm_low):
        inconnues.append("secteur_finalite")

    det_qual = _detect_qualification_deterministic(lower)
    contexte: dict[str, Any] = {
        "out_of_scope": False,
        "role_detecte": role_name,
        "role_concept_id": role_concept,
        "qualification_hint": det_qual,
        "injection_detected": inj_detected,
        "safe_text": safe_text,  # utilisé en mémoire uniquement pour ancrage, retiré avant sérialisation API
    }

    # Enrichissement optionnel par LLM local (T=0, schéma JSON strict, balisage étanche)
    if llm_client is not None and llm_client.provider not in ("none", "off", "disabled", ""):
        schema = {
            "type": "object",
            "properties": {
                "intention": {"type": "string"},
                "role": {"type": ["string", "null"]},
                "secteur": {"type": ["string", "null"]},
                "qualification_hint": {
                    "type": "string",
                    "enum": ["prohibited", "high_risk_annex_iii", "gpai", "limited_transparency", "minimal", "unknown"],
                },
                "search_terms_en": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["intention", "qualification_hint", "search_terms_en"],
        }
        llm_out = await llm_client.generate_json(
            system_prompt=(
                "Tu es un extracteur structuré IA × Cyber. Extrais en JSON uniquement : "
                "1) intention (courte en français), "
                "2) role ('Fournisseur', 'Deployeur', 'Importateur', 'Distributeur' ou null), "
                "3) secteur (ex: recrutement, sante, finance, biometrie, soc, interne ou null), "
                "4) qualification_hint ('prohibited', 'high_risk_annex_iii', 'gpai', 'limited_transparency', 'minimal', 'unknown'), "
                "5) search_terms_en (3 à 6 termes techniques anglais courts pour chercher dans NIST/MITRE ATLAS/OWASP/D3FEND). "
                "Ne rends aucun avis juridique."
            ),
            user_data=safe_text,
            json_schema=schema,
        )
        if isinstance(llm_out, dict):
            contexte["llm_used"] = True
            if llm_out.get("intention") and isinstance(llm_out["intention"], str):
                contexte["llm_intention"] = llm_out["intention"][:200]
            if not role_name and llm_out.get("role") in ("Fournisseur", "Deployeur", "Importateur", "Distributeur"):
                contexte["role_detecte"] = llm_out["role"]
                contexte["role_concept_id"] = f"concept:Acteur:{llm_out['role']}"
                if "role_acteur" in inconnues:
                    inconnues.remove("role_acteur")
            if llm_out.get("secteur"):
                contexte["secteur"] = str(llm_out["secteur"])[:80]
                if "secteur_finalite" in inconnues:
                    inconnues.remove("secteur_finalite")
            if llm_out.get("qualification_hint") and det_qual == "unknown":
                contexte["qualification_hint"] = str(llm_out["qualification_hint"])
            raw_terms = llm_out.get("search_terms_en")
            if isinstance(raw_terms, list):
                contexte["search_terms_en"] = [str(t).strip()[:60] for t in raw_terms if isinstance(t, str) and t.strip()][:6]

    situation = Situation(
        mode=mode,  # type: ignore[arg-type]
        directions=directions,
        intention=contexte.get("llm_intention") or f"analyse_{mode}",
        entities=[],
        relations=[],
        contexte=contexte,
        inconnues=inconnues,
    )
    return situation, warnings
