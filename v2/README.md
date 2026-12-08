# Cartographe v2 — Ontologie sécurité de l'IA

Maquette d'un assistant qui interroge une ontologie de sécurité de l'IA (lexique AI Act) :
un chat qui répond en une phrase, un graphe de connaissances généré en artefact pour chaque réponse,
et une vue « Traitement » qui montre comment la question a été analysée.

## L'ontologie

6 familles de nœuds et 9 relations, définies dans [`ontologie/schema.json`](ontologie/schema.json) :

| Relation | De → Vers |
|---|---|
| prescrit | Socle → Mesure |
| menace | Événement redouté → Actif |
| atténue | Mesure → Événement redouté |
| met en œuvre | Acteur → Mesure |
| protège | Mesure → Actif |
| évalue | Pilotage → Mesure |
| définit · signale · enfreint | Socle → Acteur · Acteur → Événement · Événement → Socle |

Chaque nœud et chaque relation porte des propriétés à valeurs fermées (schéma conceptuel : [`docs/ontologie-conceptuelle.html`](docs/ontologie-conceptuelle.html)).

Contenu actuel (`ontologie/ontologie.xlsx`) : **420 nœuds, 858 relations** — AI Act, ISO/IEC 42001 (annexe A),
NIST AI RMF 1.0, MITRE ATLAS 2026.11, RGPD, OWASP LLM Top 10 2025. ISO/IEC 27090 : nœud en attente du texte.
Les liens marqués `origine = Proposition à valider` restent à relire ; les liens ATLAS parade → technique sont officiels.

## Démarrer

```bash
python3 -m venv .venv && .venv/bin/pip install openpyxl pyyaml
python3 maquette/serveur.py        # http://127.0.0.1:5180
```

Couche LLM facultative pour la normalisation des questions : copier `.env.exemple` en `.env`.
Par défaut le serveur détecte un LLM local compatible OpenAI (Ollama sur 11434, LM Studio sur 1234) ;
OpenAI ou Anthropic sont aussi possibles avec une clé. Sans LLM, la normalisation se fait par règles.

## Faire évoluer l'ontologie

| Action | Commande |
|---|---|
| Vérifier l'Excel et mettre à jour la maquette | `.venv/bin/python outils/importer.py` |
| Ajouter un référentiel (lot JSON) | `.venv/bin/python outils/ajouter_lot.py ontologie/lots/<lot>.json [--essai]` |
| Régénérer le lot MITRE ATLAS depuis la source officielle | `.venv/bin/python outils/generateurs/atlas.py` |
| Régénérer les lots ISO 42001 / NIST AI RMF / ISO 27090 | `.venv/bin/python outils/generateurs/iso_nist.py` |
| Repartir d'un modèle vierge pré-rempli | `.venv/bin/python outils/creer_modele.py --forcer` |

L'import refuse un fichier incohérent (id en double, relation interdite, valeur hors liste) et indique la ligne.
`ajouter_lot.py` sauvegarde l'Excel avant modification (`ontologie/sauvegardes/`, non versionné) et le restaure si l'import échoue.

## Moteur de réponse (`maquette/moteur.js`)

Déterministe et traçable : découpage → normalisation (exact, synonymes FR/EN, famille de mots, orthographe, LLM)
→ correspondance pondérée par la rareté → parcours du graphe (≤ 2 sauts) → réponse.
Questions complexes : découpage en contexte et sous-questions enchaînées, questions déduites d'une simple description,
lacunes et existant détectés, regroupement par référentiel, référentiels absents signalés.
