"""Crée le modèle Excel de l'ontologie (ontologie/ontologie.xlsx).

Le fichier est pré-rempli avec les exemples du dictionnaire des nœuds.
Refuse d'écraser un fichier existant (pour ne pas perdre tes données) sauf avec --forcer.

Format v2 (un onglet par famille). Usage : .venv/bin/python outils/creer_modele.py [--forcer]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classeur import EXCEL as SORTIE, RACINE, charger_schema, construire_classeur  # noqa: E402

# Exemples repris du dictionnaire des nœuds. Les référentiels arrivent ensuite par lots (outils/ajouter_lot.py).
NOEUDS = [
    ("SOC-002", "Socle", "ISO/IEC 42001 — annexe A", "Mesures de référence du système de management de l'IA.", "ISO/IEC 42001:2023, annexe A"),
    ("SOC-003", "Socle", "OWASP LLM01 — injection de prompt", "Premier risque du Top 10 OWASP pour les applications LLM.", "OWASP Top 10 for LLM Applications 2025"),
    ("SOC-004", "Socle", "OWASP LLM04 — empoisonnement des données et du modèle", "Manipulation des données d'entraînement ou du modèle.", "OWASP Top 10 for LLM Applications 2025"),
    ("EVR-001", "Événement redouté", "Empoisonnement des données", "Altération des données d'entraînement pour biaiser ou piéger le modèle.", ""),
    ("EVR-002", "Événement redouté", "Injection de prompt", "Instructions malveillantes qui détournent le comportement du modèle.", ""),
    ("EVR-003", "Événement redouté", "Extraction du modèle", "Copie ou reconstitution du modèle par interrogations répétées.", ""),
    ("MES-001", "Mesure", "Filtrage des entrées et sorties", "Contrôle technique qui bloque les prompts et les réponses à risque.", ""),
    ("MES-002", "Mesure", "Traçabilité des jeux de données", "Origine, versions et transformations des données documentées.", ""),
    ("MES-003", "Mesure", "Supervision humaine", "Une personne peut surveiller, corriger ou arrêter le système d'IA.", ""),
    ("MES-004", "Mesure", "Limitation du débit de l'API", "Quotas et détection des requêtes anormales sur l'API du modèle.", ""),
    ("ACT-001", "Acteur", "Fournisseur (AI Act)", "Développe le système d'IA et le met sur le marché.", "AI Act, art. 3"),
    ("ACT-002", "Acteur", "Déployeur (AI Act)", "Utilise le système d'IA sous sa propre autorité.", "AI Act, art. 3"),
    ("ACT-003", "Acteur", "RSSI", "Responsable de la sécurité des systèmes d'information.", ""),
    ("ACT-004", "Acteur", "DPO", "Délégué à la protection des données.", ""),
    ("ACT-005", "Acteur", "Équipe data", "Équipe qui prépare les données, entraîne et opère le modèle.", ""),
    ("ACF-001", "Actif", "Données d'entraînement", "Jeux de données utilisés pour entraîner ou ajuster le modèle.", ""),
    ("ACF-002", "Actif", "Modèle", "Modèle d'IA entraîné et ses poids.", ""),
    ("ACF-003", "Actif", "Pipeline RAG", "Chaîne de recherche documentaire qui alimente les réponses du modèle.", ""),
    ("ACF-004", "Actif", "API", "Interface par laquelle les utilisateurs interrogent le modèle.", ""),
    ("ACF-005", "Actif", "Infrastructure", "Serveurs, cloud et réseau qui hébergent le système d'IA.", ""),
    ("KPI-001", "Pilotage", "Taux de couverture des exigences", "Part des exigences du socle couvertes par au moins une mesure.", ""),
    ("KPI-002", "Pilotage", "Mesures en retard", "Nombre de mesures dont l'échéance de mise en œuvre est dépassée.", ""),
    ("KPI-003", "Pilotage", "Incidents IA", "Nombre d'incidents de sécurité liés à l'IA sur la période.", ""),
]

RELATIONS = [
    ("SOC-002", "prescrit", "MES-002"), ("SOC-002", "prescrit", "MES-003"),
    ("SOC-003", "prescrit", "MES-001"), ("SOC-004", "prescrit", "MES-002"),
    ("EVR-001", "menace", "ACF-001"), ("EVR-001", "menace", "ACF-002"),
    ("EVR-002", "menace", "ACF-003"), ("EVR-002", "menace", "ACF-002"),
    ("EVR-003", "menace", "ACF-002"), ("EVR-003", "menace", "ACF-004"),
    ("MES-001", "atténue", "EVR-002"), ("MES-002", "atténue", "EVR-001"),
    ("MES-003", "atténue", "EVR-001"), ("MES-003", "atténue", "EVR-002"), ("MES-004", "atténue", "EVR-003"),
    ("MES-001", "protège", "ACF-003"), ("MES-002", "protège", "ACF-001"), ("MES-003", "protège", "ACF-002"),
    ("MES-004", "protège", "ACF-004"), ("MES-004", "protège", "ACF-005"),
    ("ACT-001", "met en œuvre", "MES-002"), ("ACT-001", "met en œuvre", "MES-003"), ("ACT-002", "met en œuvre", "MES-003"),
    ("ACT-003", "met en œuvre", "MES-001"), ("ACT-003", "met en œuvre", "MES-004"),
    ("ACT-004", "met en œuvre", "MES-002"), ("ACT-005", "met en œuvre", "MES-002"),
    ("KPI-001", "évalue", "MES-001"), ("KPI-001", "évalue", "MES-002"), ("KPI-001", "évalue", "MES-003"), ("KPI-001", "évalue", "MES-004"),
    ("KPI-002", "évalue", "MES-001"), ("KPI-002", "évalue", "MES-002"),
    ("KPI-003", "évalue", "MES-003"), ("KPI-003", "évalue", "MES-004"),
]


def main():
    if SORTIE.exists() and "--forcer" not in sys.argv:
        sys.exit(f"{SORTIE.name} existe déjà : rien n'a été écrasé (ajoute --forcer pour repartir du modèle).")
    schema = charger_schema()
    cle = {f["label"]: f["cle"] for f in schema["familles"]}
    noeuds = [{"id": i, "famille": cle[f], "nom": n, "description": d, "source": s, "proprietes": {}}
              for i, f, n, d, s in NOEUDS]
    relations = [{"source": s, "relation": r, "cible": c, "proprietes": {}} for s, r, c in RELATIONS]
    SORTIE.parent.mkdir(exist_ok=True)
    construire_classeur(schema, noeuds, relations).save(SORTIE)
    print(f"Modèle créé : {SORTIE.relative_to(RACINE)} ({len(noeuds)} nœuds, {len(relations)} relations)")


if __name__ == "__main__":
    main()
