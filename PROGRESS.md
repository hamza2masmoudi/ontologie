# PROGRESS

## Phase / Statut / Notes

| Phase | Description | Statut | Notes |
|-------|-------------|--------|-------|
| P0 | Découverte : réseau, Docker, Ollama, versions ; arborescence | ✅ Terminé | Réseau OK, Python 3.12 OK, Ollama installé, Docker absent sur cette machine (MemoryRepo utilisé pour CI/tests, Docker Compose prêt) |
| P1 | Schéma (kinds, edges), validateur, GraphRepo (Neo4j + mémoire) et parité | ✅ Terminé | `ontology/validate.py`, `MemoryRepo`/`Neo4jRepo`, tests unitaires et parité MemoryRepo verts |
| P2 | Concepts depuis le document joint | ✅ Terminé | 6 fichiers YAML dans `ontology/concepts/`, validés par `ontology/validate.py` |
| P3 | Manifest, fetchers, couche brute hachée | ✅ Terminé | 7/8 sources Tier 1 téléchargées et hachées (sha256) ; `ai-act` bloqué HTTP 202 CloudFront -> `not_loaded` + `docs/FICHIERS_A_DEPOSER.md` ; `cytoscape.min.js` vendoré |
| P4 | Tables de mapping puis loaders Tier 1, validateur de preuves, verify indépendant | ⏳ En cours | Parseurs, loaders, validateur de preuves et `cartographe verify` |
| P5 | Couche normative AI Act (Norms, IMPOSES_ON, APPLIES_TO, qualifications, sanctions, jalons, Omnibus) | ⬜ À faire | |
| P6 | Correspondances (natives puis candidates) et embeddings/index | ⬜ À faire | |
| P7 | Moteur d'analyse (§5) et score | ⬜ À faire | |
| P8 | API puis interface | ⬜ À faire | |
| P9 | Tier 2 (si accessible), eval, documentation, RUNBOOK.md, make rebuild sur base vide | ⬜ À faire | |
| P10 | Vérification finale : make rebuild, verify, test, stats, eval | ⬜ À faire | |

## Décisions conservatoires (R12)

- Sans réseau : terminer code, schéma, concepts, UI, tests ; écrire `docs/FICHIERS_A_DEPOSER.md` et arrêter.
- LLM par défaut : Ollama local (JSON schema, T=0)
- Embeddings : Ollama `bge-m3` ou sentence-transformers multilingue, ou repli lexical
- Tests de parité Neo4j/MemoryRepo obligatoires