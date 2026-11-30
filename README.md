# Cartographe — Ontologie IA × Cyber

> **Aide à l'analyse, pas un avis juridique.**

Cartographe projette une description libre (question courte, architecture complète, cas précis, usage de l'IA en défense cyber ou cyber appliqué à l'IA) sur une ontologie de référentiels IA × Cyber (6 familles : `Element`, `Acteur`, `SystemeIA`, `VoletAttaque`, `VoletDefense`, `Pilotage`), puis restitue par référentiel les obligations, exigences, recommandations, risques, vulnérabilités, dommages, objectifs de contrôle, mesures et sanctions pertinents, chacun avec son chemin explicatif et son extrait source.

## Démarrage rapide

```bash
# Avec Docker (Neo4j + API sur :8000)
docker compose up -d
make bootstrap

# Sans Docker (mode MemoryRepo + API sur :8000)
.venv/bin/cartographe ingest --all
.venv/bin/cartographe load --all --memory
.venv/bin/cartographe verify --all --strict
.venv/bin/cartographe serve
```

## Documentation

- [docs/terminologie.md](docs/terminologie.md) — Spécification terminologique v4
- [docs/DECISIONS.md](docs/DECISIONS.md) — Décisions de modélisation et décisions conservatoires
- [docs/SOURCES.md](docs/SOURCES.md) — État des sources généré par `cartographe stats`
- [docs/FICHIERS_A_DEPOSER.md](docs/FICHIERS_A_DEPOSER.md) — Fichiers bloqués à déposer manuellement (AI Act EUR-Lex)
- [docs/SCORING.md](docs/SCORING.md) — Formule de score déterministe et seuils
- [docs/RUNBOOK.md](docs/RUNBOOK.md) — Guide d'exploitation et reconstruction reproductible
- [docs/RAPPORT.md](docs/RAPPORT.md) — Rapport final de construction et comptages
