# DECISIONS.md

Décisions prises lors de la construction, conformément aux règles non négociables (R1-R13). Chaque décision est tracée avec sa justification.

## Décisions issues du document terminologique (v0.1)

| ID | Point | Décision | Justification | Statut |
|----|-------|----------|---------------|--------|
| D1 | Kind pour "Système d'IA" | `SystemeIA:AISystem` | Unité de qualification juridique (AI Act art. 3(1)) | Validée |
| D2 | Kind pour "Modèle d'IA" | `SystemeIA:Model` | Composant, non objet réglementé | Validée |
| D3 | Kind pour "Application d'IA" | `SystemeIA:Application` | Échelle des menaces OWASP (chatbot, assistant) | Validée |
| D4 | Kind pour "Agent" | `SystemeIA:Agent` | Application qui planifie/appelle des outils ; autonomie = attribut | Validée |
| D5 | Kind pour "Composant" | `SystemeIA:Component` | Granularité d'applicabilité (données, index, outils, MCP, pipeline) | Validée |
| D6 | Kind pour "Usage prévu" | `SystemeIA:UseCase` | Pivot de la classification (AI Act 3(12)) | Validée |
| D7 | Kind pour "Qualification réglementaire" | `SystemeIA:RiskClass` | Ce qu'est le système ≠ comment le droit le qualifie (P1) | Validée |
| D8 | Acteur = Entity + Role | `Acteur:Entity`, `Acteur:Role` | Personne physique/morale uniquement ; rôle relatif à un système (C2) | Validée |
| D9 | Rôles canoniques | Fournisseur, Déployeur, Opérateur (parapluie), Source de risque, Mandataire, Importateur, Distributeur, Fabricant de produit | AI Act art. 3 en français ; rôles ISO = intersects (jamais equal) | Validée |
| D10 | "Risque" jamais nœud nu | `VoletAttaque:RiskScenario`, `SystemeIA:RiskClass`, attribut niveau | Cinq usages divergents (C3) | Validée |
| D11 | VoletAttaque kinds | Tactic, Technique, Vulnerability, Harm, RiskScenario, ProhibitedUse, Incident | Sépare pourquoi/comment/quelle faille/quel mal (C4) | Validée |
| D12 | Typage entrées OWASP | Kind primaire + kinds secondaires selon question (pourquoi/comment/quelle faille/quel mal) | Ex: Prompt Injection = Technique primaire + Vulnerability secondaire | Validée |
| D13 | "Abus" vs "usage détourné prévisible" | Deux concepts distincts | AI Act (légal) vs NIST (attaque) | Validée |
| D14 | Quatre concepts défense | Norm, ControlObjective, ControlImplementation, EvidenceType | Trois niveaux d'abstraction (C5) | Validée |
| D15 | Libellés UI | "objectif de contrôle" et "mesure" ; "contrôle" proscrit sauf "point de contrôle" et "contrôle d'accès" | Évite confusion audit/inspection (C5, R13) | Validée |
| D16 | Force normative = attribut de Norm | Obligation légale, Exigence certifiable, Exigence interne, Recommandation, Information + autorité | "Directive" réservé à l'acte juridique UE (C6) | Validée |
| D17 | Sûreté vs Cybersécurité | Deux libellés canoniques qualifiés : "sûreté (safety)" et "cybersécurité (security)" | Faux ami français (C7) | Validée |
| D18 | "Composant de sécurité" | Libellé légal conservé, alias "safety component", mention sûreté | AI Act art. 3(14) | Validée |
| D19 | Cycle de vie | Attribut `lifecycle_phase` (vocabulaire ISO 22989) + nœud `Pilotage:Milestone` pour jalons juridiques | "Déploiement" ≠ acte juridique (C8) | Validée |
| D20 | Données = Components | Classés par rôle : entraînement, fine-tuning, évaluation, corpus récupération, entrée inférence, sortie | Sensibilité = attribut renvoi schéma interchangeable (C9) | Validée |
| D21 | Identité nœud source | Triplet (source_id, version, id_local) → id = `{source_id}:{version}:{id_local}` | Identifiant ≠ concept ; versions reliées par arêtes explicites (C10, P5) | Validée |
| D22 | Concepts = nœuds distincts | `concept:{famille}:{slug}` avec `asserted_by: spec`, `source_id: terminologie-v0.1` | Glossaire canonique §4 du document | Validée |

## Points ouverts du document (§7) — décisions par défaut conservatoires

| ID | Point | Décision par défaut | À valider par |
|----|-------|---------------------|---------------|
| OP1 | Tactique : nœud dédié ou attribut ? | Nœud dédié (`VoletAttaque:Tactic`), optionnel | Juriste + RSSI |
| OP2 | Identité agent logiciel | `Acteur:Entity` type "identité non humaine" reliée à l'agent | Juriste + RSSI |
| OP3 | Incident : événement vs notification | Événement → `VoletAttaque:Incident` ; notification → `Element:Norm` (art. 73) | Juriste |
| OP4 | "Mesure" ou "contrôle" en UI | "Mesure" (cohérence avec décision D15) | RSSI |
| OP5 | Granularité Provision AI Act | Paragraphe (niveau où apparaissent obligations/interdictions) | Juriste |
| OP6 | Langue de référence | FR pour textes UE, EN pour NIST/ATLAS/OWASP, aliases croisés | Validée |
| OP7 | Concepts lot suivant | Transparence, explicabilité, supervision humaine, évaluation (TEVV), risque systémique GPAI | Prochaine version |

## Décisions techniques (architecture)

| ID | Point | Décision | Justification |
|----|-------|----------|---------------|
| T1 | Répertoire projet | `/Users/hamza/cartographe` | FS racine read-only |
| T2 | Python | 3.12 | Imposé |
| T3 | Neo4j | 5.x Community (Docker) | Imposé |
| T4 | API Framework | FastAPI + Pydantic v2 | Imposé |
| T5 | Client Neo4j | `neo4j` driver officiel | Imposé |
| T6 | Frontend | HTML/JS modules + Cytoscape.js vendoré dans `web/vendor/` | Sans bundler, imposé |
| T7 | LLM Provider | Ollama local (défaut), endpoint OpenAI compatible, ou aucun | Configurable via `.env` |
| T8 | Embeddings | Ollama `bge-m3` ou sentence-transformers multilingue, ou repli lexical | Configurable |
| T9 | CLI | `typer` + `rich` | Imposé |
| T10 | Tests | `pytest` + `hypothesis` | Imposé |
| T11 | Repo Pattern | `GraphRepo` interface ≈ 8 méthodes ; `Neo4jRepo` (prod) + `MemoryRepo` (tests/CI) | Parité obligatoire |
| T12 | Ids nœuds | `{source_id}:{version}:{id_local}` ; concepts `concept:{famille}:{slug}` | R3 |
| T13 | Provenance sur tout nœud/arête | `source_id`, `source_version`, `source_ref`, `source_url`, `retrieved_at`, `asserted_by`, `confidence`, `review_status`, `valid_from`, `valid_to` | R3 |
| T14 | Preuves R4 | `evidence: [{source_id, version, locator, quote}]` avec quote ≤ 25 mots retrouvée littéralement | R4 |
| T15 | Validateur | `ontology/validate.py` bloquant à chaque chargement | R3, R4 |
| T16 | Vérification indépendante | `cartographe verify` recompte fichiers bruts vs Neo4j (code séparé des loaders) | R5 |
| T17 | Pas de données démo dans le produit | Fixtures dans `tests/fixtures/` = extraits RÉELS avec provenance | R11 |
| T18 | Réseau au démarrage | Test accès réseau, Docker, Ollama ; sans réseau → terminer ce qui est possible + `FICHIERS_A_DEPOSER.md` | R12 |
| T19 | Confidentialité saisie | Jamais sur disque ni logs ; ne quitte pas la machine sauf vers LLM configuré | R8 |
| T20 | Licences | Consignées dans manifest ; extraits ≤ 1200 chars avec attribution ; ISO payante = aucun texte | R9 |
| T21 | Reproductibilité | Dépendances épinglées (`requirements.lock`), fichiers bruts hachés (sha256), `make rebuild` identique | R10 |
| T22 | Pas de verdict | Bandeau permanent : "Aide à l'analyse, pas un avis juridique" | R7 |
| T23 | Vocabulaire UI/docs | Respecte R13 (objectif de contrôle, mesure, sûreté/cybersécurité, composant de sécurité = sûreté, directive = acte UE, déploiement ≠ acte juridique, risque jamais nœud nu) | R13 |

## Fichiers à créer (checklist)

- [x] `docs/terminologie.md` — Copie du document joint
- [x] `PROGRESS.md` — Suivi phases
- [x] `docs/DECISIONS.md` — Ce fichier
- [ ] `docs/SOURCES.md` — Généré par `stats`/`verify`
- [ ] `docs/SCORING.md` — Documenté par `retrieve/score.py`
- [ ] `docs/RUNBOOK.md` — Opérations
- [ ] `docs/FICHIERS_A_DEPOSER.md` — Si réseau indisponible (R12)
- [ ] `ontology/schema/kinds.yaml` — Kinds par famille
- [ ] `ontology/schema/edges.yaml` — Arêtes avec domaine/portée/attributs/cardinalités
- [ ] `ontology/concepts/*.yaml` — Concepts canoniques + extensions (asserted_by: spec, needs_human_review)
- [ ] `ontology/mapping/*.yaml` — Tables mapping par source
- [ ] `ontology/curated/owasp_kinds.yaml` — Kinds primaires/secondaires OWASP avec preuves
- [ ] `ontology/sources/manifest.yaml` — Manifest sources Tier 1/2/3
- [ ] `src/cartographe/config.py` — Configuration Pydantic Settings
- [ ] `src/cartographe/models.py` — Modèles Pydantic (nœuds, arêtes, API)
- [ ] `src/cartographe/cli.py` — CLI Typer
- [ ] `src/cartographe/repo/base.py` — Interface GraphRepo
- [ ] `src/cartographe/repo/neo4j_repo.py` — Implémentation Neo4j
- [ ] `src/cartographe/repo/memory_repo.py` — Implémentation mémoire
- [ ] `src/cartographe/ingest/` — Fetchers, parseurs, loaders
- [ ] `src/cartographe/verify/` — Vérificateur indépendant
- [ ] `src/cartographe/nlu/` — Situation, ancrage
- [ ] `src/cartographe/retrieve/` — Traversée, score, assemblage
- [ ] `src/cartographe/llm/` — Client LLM/embeddings
- [ ] `src/cartographe/api/` — FastAPI routes
- [ ] `web/index.html` + `app.js` + `graph.js` + `style.css` — Interface
- [ ] `web/vendor/cytoscape.min.js` — Vendorisé
- [ ] `tests/` — Unitaires, parité, propriétés, contract
- [ ] `eval/corpus.yaml` — ≥ 60 entrées étiquetées unreviewed
- [ ] `eval/run_eval.py` — Produit report.md + grading_sheet.csv
- [ ] `Makefile` — bootstrap, rebuild, test, run, eval
- [ ] `docker-compose.yml` — Neo4j + app (+ Ollama profil optionnel)
- [ ] `pyproject.toml` + `requirements.lock` — Dépendances
- [ ] `.env.example` — Variables d'environnement