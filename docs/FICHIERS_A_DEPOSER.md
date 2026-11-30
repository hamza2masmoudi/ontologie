# FICHIERS À DÉPOSER MANUELLEMENT (R1, R12)

Ce fichier liste les sources inaccessibles automatiquement (anti-bot, fichier interne ou norme payante) et l'emplacement exact où déposer les fichiers bruts.

## ai-act — AI Act (UE) 2024/1689 + Omnibus 2026/1744 (Tier 1)
- **Raison** : https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=OJ:L_202401689 -> HTTP 202 (0 bytes); https://eur-lex.europa.eu/legal-content/FR/TXT/HTML/?uri=OJ:L_202401689 -> HTTP 202 (0 bytes); https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32026R1744 -> HTTP 202 (0 bytes)
- **URLs officielles** :
  - https://eur-lex.europa.eu/eli/reg/2024/1689/oj
  - https://data.europa.eu/eli/reg/2024/1689/oj
  - https://eur-lex.europa.eu/eli/reg/2026/1744/oj
- **Chemins attendus** :
  - `data/raw/ai-act/2024-1689+2026-1744/ai_act_2024_1689_en.html`
  - `data/raw/ai-act/2024-1689+2026-1744/ai_act_2024_1689_fr.html`
  - `data/raw/ai-act/2024-1689+2026-1744/omnibus_2026_1744_en.html`

## nist-csf-2-0 — NIST CSF 2.0 (Tier 2)
- **Raison** : Téléchargé depuis source officielle
- **URLs officielles** :
  - https://github.com/usnistgov/oscal-content
  - https://csrc.nist.gov/pubs/cswp/29/2024/final
- **Chemins attendus** :
  - `data/raw/nist-csf-2-0/2.0/csf_2.0.oscal.json`

## nist-800-53-r5 — NIST SP 800-53 Rev. 5 (Tier 2)
- **Raison** : Téléchargé depuis source officielle
- **URLs officielles** :
  - https://github.com/usnistgov/oscal-content/tree/main/nist.gov/SP800-53/rev5
- **Chemins attendus** :
  - `data/raw/nist-800-53-r5/rev5/800-53_rev5.oscal.json`

## mitre-d3fend — MITRE D3FEND (Tier 2)
- **Raison** : Téléchargé depuis source officielle
- **URLs officielles** :
  - https://d3fend.mitre.org/
- **Chemins attendus** :
  - `data/raw/mitre-d3fend/latest/d3fend.json`

## nist-cyber-ai-profile — NIST Cyber AI Profile (IR 8596 draft) (Tier 2)
- **Raison** : Tier 2 — optionnel ; projet préliminaire non téléchargé
- **URLs officielles** :
  - https://csrc.nist.gov/news/2025/nist-releases-prelim-draft-cyber-ai-profile
- **Chemins attendus** :
  - `data/raw/nist-cyber-ai-profile/draft/IR_8596_draft.pdf`

## internal-excel — Exigences internes (Excel) (Tier 2)
- **Raison** : Fichier Excel à fournir par l'utilisateur (onglets: 1. Exigences, 2. Moyens, 3. Exceptions, PARAM)
- **Chemins attendus** :
  - `data/raw/internal/excel/requirements.xlsx`
