# RUNBOOK — Exploitation de Cartographe

## 1. Prérequis

- Python 3.12+ (environnement virtuel `.venv/` avec dépendances épinglées dans `requirements.lock`)
- Docker + Docker Compose (optionnel pour Neo4j 5.x ; en l'absence de Docker, l'application bascule automatiquement sur `MemoryRepo` chargé depuis `ontology/curated/`)
- Ollama (optionnel, profil `ollama` dans `docker-compose.yml` ; le moteur fonctionne intégralement sans Ollama par repli lexical)

## 2. Démarrage

### Avec Docker (production / Neo4j)
```bash
cp .env.example .env
docker compose up -d
make bootstrap
```
Interface accessible sur `http://localhost:8000` (Swagger API sur `/docs`).

### Sans Docker (local / CI)
```bash
.venv/bin/cartographe serve --host 127.0.0.1 --port 8000
```

## 3. Reconstruction reproductible (R10)

```bash
# Avec Neo4j :
make rebuild

# En mode mémoire (sans Docker) :
.venv/bin/cartographe rebuild --memory
```
La commande `rebuild` ré-ingère les fichiers bruts hachés de `data/raw/`, valide le graphe (`ontology/validate.py`), recharge la base et exécute la vérification indépendante (`cartographe verify --strict`).

## 4. Dépôt manuel de l'AI Act (EUR-Lex HTTP 202)

EUR-Lex applique une protection anti-bot CloudFront (HTTP 202) aux requêtes automatisées. Pour charger l'AI Act :
1. Consulter `docs/FICHIERS_A_DEPOSER.md` pour les URLs officielles exactes et les chemins cibles dans `data/raw/ai-act/`.
2. Déposer les fichiers HTML officiels (Règlement (UE) 2024/1689 + éventuel Omnibus).
3. Relancer :
```bash
.venv/bin/cartographe ingest ai-act
.venv/bin/cartographe load --all
.venv/bin/cartographe verify --all --strict
```

## 5. Vérification & Tests

```bash
make test                                       # Unitaires, propriétés, contrat API, parité
.venv/bin/cartographe verify --all --strict     # Recomptage indépendant raw vs repo (R5)
.venv/bin/cartographe stats --all --output docs/SOURCES.md
.venv/bin/cartographe eval                      # Évaluation corpus -> eval/report.md + eval/grading_sheet.csv
```

## 6. Confidentialité (R8)

Le texte saisi par l'utilisateur n'est jamais écrit sur disque ni dans les journaux applicatifs. Il ne quitte pas la machine sauf si `LLM_PROVIDER=openai` est explicitement configuré dans `.env`.
