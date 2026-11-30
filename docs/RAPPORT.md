# RAPPORT — Construction de Cartographe

> **Aide à l'analyse, pas un avis juridique.**

## 1. Synthèse de la construction

Cartographe a été construit de zéro selon la spécification `docs/terminologie.md` (ontologie à 6 familles : `Element`, `Acteur`, `SystemeIA`, `VoletAttaque`, `VoletDefense`, `Pilotage`) et les règles non négociables R1 à R13.

## 2. État des sources (issu de `cartographe stats` et `cartographe verify --strict`)

| Source ID | Version | Statut | Nœuds chargés | Statut `verify --strict` | Notes |
|---|---|---|---|---|---|
| `nist-ai-rmf` | 1.0 | `loaded` | 701 | `OK` (701/701) | 4 fonctions, 19 catégories, 72 sous-catégories, 606 actions |
| `nist-ai-600-1` | 2024 | `loaded` | 224 | `OK` | 12 risques IA générative, 212 actions suggérées |
| `nist-ai-100-2` | E2025 | `partial` | 43 | `OK` | 4 objectifs attaquant, 33 techniques, 6 mitigations |
| `mitre-atlas` | 2026.10 | `loaded` | 358 | `OK` (358/358) | 16 tactiques, 221 techniques, 44 mitigations, 77 études de cas |
| `owasp-llm-2025` | 2025 | `loaded` | 36 | `OK` | 10 entrées LLM01–LLM10 + 26 mesures |
| `owasp-llm-2026` | 2026 | `loaded` | 10 | `OK` | 10 entrées LLM01–LLM10:2026 + 9 liens inter-éditions |
| `owasp-agentic-2026` | 2026-agentic | `loaded` | 10 | `OK` | 10 entrées ASI01–ASI10:2026 |
| `ai-act` | 2024-1689+2026-1744 | `not_loaded` | 0 | `NOT_LOADED` | EUR-Lex retourne HTTP 202 (CloudFront anti-bot). Parseur `ai_act.py` prêt ; dépôt manuel documenté dans `docs/FICHIERS_A_DEPOSER.md` |
| Tier 2 (`nist-csf-2-0`, `nist-800-53-r5`, `mitre-d3fend`, `nist-cyber-ai-profile`, `internal-excel`) | — | `not_loaded` | 0 | `NOT_LOADED` | Optionnels Tier 2 |
| Tier 3 (`iso-42001`, `iso-22989`, `iso-31000`, `ebios-rm`) | — | `not_loaded` | 0 | N/A | Normes payantes / hors chargement automatique (R9) |

## 3. Comptages globaux du graphe

- **Nœuds totaux** : 1 505 (dont 123 concepts canoniques `terminologie-v0.1` + 1 382 nœuds de référentiels Tier 1)
- **Arêtes totales** : 3 269 (dont 12 correspondances natives OWASP→ATLAS et 28 candidates inter-référentiels `MAPS_TO` marquées `needs_human_review`)
- **Validation du schéma et des preuves (`ontology/validate.py`)** : 0 erreur
- **Recomptage indépendant (`cartographe verify --all --strict`)** : 0 écart (`MISMATCH`)

## 4. Tests & Évaluation

- **Suite de tests (`pytest tests/`)** : **48 passés, 10 ignorés** (les 10 tests de parité Neo4j sont ignorés en l'absence de démon Docker sur cette machine ; tous les tests `MemoryRepo`, modèles, validateur R4, propriétés Hypothesis, fumée pipeline et contrat API FastAPI passent).
- **Évaluation sur le corpus (`eval/corpus.yaml`, 63 entrées)** :
  - 61 entrées analysées, 2 entrées invalides (`eval-049` vide, `eval-050` > 8000 caractères) rejetées par validation Pydantic (HTTP 422).
  - Couverture dans périmètre (n=51) : médiane 9,0 concepts ancrés exactement ; hors périmètre (n=10) : médiane 0,0.
  - Latences observées (ASGI en mémoire, sans Ollama) : p50 = 82,9 ms, p95 = 125,8 ms, max = 155,8 ms.
  - Fichiers produits : `eval/report.md` et `eval/grading_sheet.csv` (prêt pour notation humaine).

## 5. Limites connues et actions manuelles

1. **AI Act (EUR-Lex)** : bloqué par HTTP 202 anti-bot CloudFront. Déposer les fichiers HTML officiels selon `docs/FICHIERS_A_DEPOSER.md`, puis lancer `cartographe ingest ai-act && cartographe load --all && cartographe verify --all --strict`.
2. **Docker / Neo4j** : Docker n'est pas installé sur cette machine ; `docker-compose.yml`, `Dockerfile` et `Neo4jRepo` sont prêts pour exécution sur un hôte disposant de Docker.
3. **Revue humaine (R6)** : aucune assertion n'a encore reçu de validation humaine (`validated`). Tous les badges et avertissements reflètent fidèlement les statuts `unreviewed` et `needs_human_review`.
