# PROGRESS

## Phase / Statut / Notes

| Phase | Description | Statut | Notes |
|-------|-------------|--------|-------|
| P0 | Découverte : réseau, Docker, Ollama, versions ; arborescence | ✅ Terminé | Réseau OK, Python 3.12 OK, Ollama installé, Docker absent sur cette machine (MemoryRepo utilisé pour CI/tests, Docker Compose prêt) |
| P1 | Schéma (kinds, edges), validateur, GraphRepo (Neo4j + mémoire) et parité | ✅ Terminé | `ontology/validate.py`, `MemoryRepo`/`Neo4jRepo`, tests unitaires et parité MemoryRepo verts |
| P2 | Concepts depuis le document joint | ✅ Terminé | 6 fichiers YAML dans `ontology/concepts/`, validés par `ontology/validate.py` |
| P3 | Manifest, fetchers, couche brute hachée | ✅ Terminé | 7/8 sources Tier 1 téléchargées et hachées (sha256) ; `ai-act` bloqué HTTP 202 CloudFront -> `not_loaded` + `docs/FICHIERS_A_DEPOSER.md` ; `cytoscape.min.js` vendoré |
| P4 | Tables de mapping puis loaders Tier 1, validateur de preuves, verify indépendant | ✅ Terminé | 7/8 sources Tier 1 ingérées, validées (0 erreurs, 1505 nœuds, 3229 arêtes) et vérifiées (`verify --strict`: 0 mismatch) ; `docs/SOURCES.md` généré |
| P5 | Couche normative AI Act (Norms, IMPOSES_ON, APPLIES_TO, qualifications, sanctions, jalons, Omnibus) | ⚠️ Bloqué (source) | Parseur `ai_act.py` prêt (Norms, ProhibitedUse, IMPOSES_ON, APPLIES_TO, Sanctions, Milestones, Omnibus) ; EUR-Lex retourne HTTP 202 (CloudFront anti-bot) → `not_loaded`, dépôt manuel requis (`docs/FICHIERS_A_DEPOSER.md`) |
| P6 | Correspondances (natives puis candidates) et embeddings/index | ✅ Terminé | 12 correspondances natives OWASP→ATLAS + 28 candidates lexicales TF-IDF validées (3269 arêtes) ; client LLM/Embeddings (`src/cartographe/llm/client.py`) avec repli lexical sans Ollama |
| P7 | Moteur d'analyse (§5) et score | ✅ Terminé | `nlu/{cues.yaml,situation.py,anchor.py}`, `retrieve/{score.py,traverse.py,assemble.py,pipeline.py}`, `config/thresholds.yaml`, `docs/SCORING.md` ; tests de propriétés + fumée verts |
| P8 | API puis interface | ✅ Terminé | API FastAPI complète (`/v1/{health,analyze,node,sources,glossary,stats}`), UI web (`index.html`, `app.js`, `graph.js`, `cytoscape.min.js`), onglets Sources & Glossaire, 9 tests de contrat verts (48 passed) |
| P9 | Tier 2 (si accessible), eval, documentation, RUNBOOK.md, make rebuild sur base vide | ✅ Terminé | `eval/run_eval.py` (63 entrées, p50=82.9ms, `eval/report.md`, `eval/grading_sheet.csv`), `Dockerfile`, `README.md`, `docs/RUNBOOK.md`, CLI `eval` & `rebuild` câblés |
| P10 | Vérification finale : make rebuild, verify, test, stats, eval | ✅ Terminé | `verify --strict`: 0 mismatch ; `pytest tests/`: 48 passed, 10 skipped (Docker absent) ; `docs/RAPPORT.md` généré |

## Décisions conservatoires (R12)

- Sans réseau : terminer code, schéma, concepts, UI, tests ; écrire `docs/FICHIERS_A_DEPOSER.md` et arrêter.
- LLM par défaut : Ollama local (JSON schema, T=0)
- Embeddings : Ollama `bge-m3` ou sentence-transformers multilingue, ou repli lexical
- Tests de parité Neo4j/MemoryRepo obligatoires