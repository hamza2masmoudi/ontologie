"""Génère les lots ISO/IEC 42001, NIST AI RMF 1.0 et ISO/IEC 27090.

- ISO/IEC 42001:2023 annexe A : 38 mesures de référence → Socle (intitulés traduits, résumés rédigés : le texte ISO est protégé)
- NIST AI RMF 1.0 : 72 sous-catégories → Socle (énoncé officiel en anglais, domaine public ; titre français)
- Mesures de gouvernance communes créées par le lot ISO, réutilisées par le lot NIST
- ISO/IEC 27090 : nœud de référentiel seul, en attente du texte
Rattachements Socle → Mesure = propositions à valider.

Usage : .venv/bin/python outils/generateurs/iso_nist.py
"""
import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
LOTS = RACINE / "ontologie" / "lots"
P1, P2, P3 = "P1 Critique (avant mise en production)", "P2 Élevée (0 à 6 mois)", "P3 Moyenne (6 à 12 mois)"
G = "Gouvernance et conformité"
PROP = "Proposition à valider"

# ---------- Mesures et acteurs de gouvernance (créés par le lot ISO) ----------
MESURES = [
    ("MES-029", "Politique IA", "Politique d'entreprise sur le développement et l'usage de l'IA, alignée avec les autres politiques et revue régulièrement.", "Organisationnelle", "Prouver la conformité", "Conception", "Organisation", P1),
    ("MES-030", "Rôles et responsabilités IA", "Rôles, responsabilités et lignes de décision définis pour le cycle de vie des systèmes d'IA, avec l'engagement de la direction.", "Organisationnelle", "Prouver la conformité", "Conception", "Organisation", P1),
    ("MES-031", "Canal de signalement des préoccupations", "Dispositif permettant au personnel et aux tiers de signaler des préoccupations ou des effets négatifs liés à l'IA.", "Organisationnelle", "Prouver la conformité", "Exploitation et surveillance", "Organisation", P3),
    ("MES-032", "Inventaire des systèmes et ressources d'IA", "Inventaire tenu à jour des systèmes d'IA, de leurs données, outils, ressources de calcul et responsables.", "Documentaire", "Assurer la traçabilité", "Conception; Exploitation et surveillance", "Organisation", P1),
    ("MES-033", "Analyse d'impact des systèmes d'IA", "Évaluation documentée des impacts d'un système d'IA sur les personnes, les groupes et la société, y compris les bénéfices et les coûts.", "Organisationnelle", "Prouver la conformité", "Conception; Déploiement", "Système d'IA", P1),
    ("MES-034", "Exigences et spécification du système d'IA", "Exigences fonctionnelles, de performance, de sûreté et de sécurité définies et documentées avant le développement.", "Documentaire", "Prouver la conformité", "Conception", "Système d'IA", P2),
    ("MES-035", "Vérification et validation (TEVV)", "Tests, évaluation, vérification et validation documentés avant déploiement et après chaque modification significative.", "Technique", "Prouver la conformité; Réduire un risque cyber", "Évaluation et validation", "Système d'IA", P1),
    ("MES-036", "Mise en production maîtrisée", "Plan de déploiement avec critères d'acceptation, autorisations et retour arrière possible.", "Organisationnelle", "Réduire un risque cyber", "Déploiement", "Système d'IA", P2),
    ("MES-037", "Plan de réponse aux incidents IA", "Procédures pour détecter, traiter, communiquer et tirer les leçons des incidents et erreurs liés à l'IA.", "Organisationnelle", "Réduire un risque cyber; Prouver la conformité", "Exploitation et surveillance", "Organisation", P1),
    ("MES-038", "Définition de l'usage prévu et du contexte", "Usage prévu, contexte de déploiement, utilisateurs et usages interdits documentés.", "Documentaire", "Prouver la conformité; Assurer la transparence", "Conception", "Système d'IA", P1),
    ("MES-039", "Gestion des fournisseurs et tiers IA", "Évaluation, contractualisation et suivi des fournisseurs de modèles, données et services d'IA, avec plans de contingence.", "Juridique et contractuelle", "Réduire un risque cyber; Prouver la conformité", "Conception; Exploitation et surveillance", "Organisation", P2),
    ("MES-040", "Répartition des responsabilités avec tiers et clients", "Responsabilités partagées avec les partenaires, fournisseurs et clients définies par contrat.", "Juridique et contractuelle", "Prouver la conformité", "Conception", "Organisation", P3),
    ("MES-041", "Revue de direction et amélioration continue", "Revue périodique du dispositif de gestion des risques IA et de ses indicateurs, avec actions d'amélioration.", "Organisationnelle", "Prouver la conformité", "Exploitation et surveillance", "Organisation", P3),
    ("MES-042", "Décision de mise en service et risque résiduel", "Décision formelle de déployer, poursuivre ou arrêter un système d'IA au vu des risques résiduels documentés.", "Organisationnelle", "Prouver la conformité", "Déploiement", "Système d'IA", P1),
    ("MES-043", "Dialogue avec les parties prenantes", "Recueil et prise en compte des retours des utilisateurs, des personnes concernées et des parties intéressées.", "Organisationnelle", "Assurer la transparence", "Conception; Exploitation et surveillance", "Organisation", P3),
    ("MES-044", "Mise hors service des systèmes d'IA", "Retrait sûr d'un système d'IA : désactivation, archivage ou suppression des données et modèles, information des utilisateurs.", "Organisationnelle", "Réduire un risque cyber", "Retrait", "Système d'IA", P3),
    ("MES-045", "Explicabilité des sorties", "Méthodes pour expliquer le fonctionnement du modèle et interpréter ses sorties dans leur contexte.", "Technique", "Assurer la transparence; Garantir le contrôle humain", "Évaluation et validation; Exploitation et surveillance", "Modèle", P2),
]
ACTEURS = [
    ("ACT-011", "Direction générale", "Instance dirigeante qui fixe la politique IA, arbitre les risques et décide des mises en service.", {"role_interne": "Direction", "position": "Interne"}),
    ("ACT-012", "Juridique et conformité", "Équipe qui suit les obligations réglementaires, les contrats et les analyses d'impact.", {"role_interne": "Juridique et conformité", "position": "Interne"}),
]
MET_EN_OEUVRE = {
    "ACT-011": "MES-029 MES-030 MES-041 MES-042", "ACT-012": "MES-031 MES-033 MES-039 MES-040", "ACT-003": "MES-032 MES-037 MES-039",
    "ACT-005": "MES-034 MES-035 MES-036 MES-044 MES-045", "ACT-001": "MES-033 MES-035 MES-038", "ACT-002": "MES-038 MES-043",
}
ATTENUE = {"MES-033": "EVR-008 EVR-013", "MES-035": "EVR-007 EVR-010", "MES-037": "EVR-010", "MES-038": "EVR-013",
           "MES-039": "EVR-004 EVR-AML-T0010", "MES-042": "EVR-010", "MES-044": "EVR-010", "MES-045": "EVR-011 EVR-012"}
FONCTION = {"MES-033": "Préventive", "MES-035": "Détective", "MES-037": "Corrective", "MES-038": "Préventive",
            "MES-039": "Préventive", "MES-042": "Préventive", "MES-044": "Corrective", "MES-045": "Préventive; Détective"}

# ---------- ISO/IEC 42001:2023 — annexe A ----------
SECTIONS_ISO = {"A.2": "A.2 Politiques relatives à l'IA", "A.3": "A.3 Organisation interne", "A.4": "A.4 Ressources des systèmes d'IA",
                "A.5": "A.5 Évaluation des impacts des systèmes d'IA", "A.6": "A.6 Cycle de vie des systèmes d'IA",
                "A.7": "A.7 Données des systèmes d'IA", "A.8": "A.8 Information des parties intéressées",
                "A.9": "A.9 Utilisation des systèmes d'IA", "A.10": "A.10 Relations avec les tiers et les clients"}
ISO = [  # (clause, intitulé, résumé, objet, mesures)
    ("A.2.2", "Politique IA", "Disposer d'une politique documentée pour le développement ou l'utilisation des systèmes d'IA.", "Gestion des risques", "MES-029"),
    ("A.2.3", "Alignement avec les autres politiques", "Articuler la politique IA avec les autres politiques de l'organisation (sécurité, qualité, vie privée).", "Gestion des risques", "MES-029"),
    ("A.2.4", "Revue de la politique IA", "Revoir la politique IA à intervalles planifiés pour s'assurer qu'elle reste adaptée.", "Gestion de la qualité", "MES-029 MES-041"),
    ("A.3.2", "Rôles et responsabilités IA", "Définir et attribuer les rôles et responsabilités liés à l'IA.", "Gestion des risques", "MES-030"),
    ("A.3.3", "Signalement des préoccupations", "Permettre de signaler des préoccupations sur le rôle de l'organisation vis-à-vis d'un système d'IA.", "Transparence", "MES-031"),
    ("A.4.2", "Documentation des ressources", "Identifier et documenter les ressources nécessaires à chaque étape du cycle de vie.", "Documentation", "MES-032"),
    ("A.4.3", "Ressources en données", "Documenter les données utilisées par le système d'IA.", "Gouvernance des données", "MES-032 MES-002"),
    ("A.4.4", "Ressources d'outillage", "Documenter les outils utilisés pour le système d'IA.", "Documentation", "MES-032"),
    ("A.4.5", "Ressources système et de calcul", "Documenter les ressources système et de calcul du système d'IA.", "Documentation", "MES-032 MES-025"),
    ("A.4.6", "Ressources humaines", "Documenter les compétences humaines nécessaires.", "Maîtrise de l'IA", "MES-013"),
    ("A.5.2", "Processus d'évaluation d'impact", "Établir un processus pour évaluer les conséquences potentielles des systèmes d'IA.", "Gestion des risques", "MES-033"),
    ("A.5.3", "Documentation des évaluations d'impact", "Documenter et conserver les résultats des évaluations d'impact.", "Documentation", "MES-033"),
    ("A.5.4", "Impact sur les individus et les groupes", "Évaluer l'impact potentiel sur les personnes ou groupes de personnes.", "Gestion des risques", "MES-033 MES-024"),
    ("A.5.5", "Impacts sociétaux", "Évaluer les impacts potentiels sur la société.", "Gestion des risques", "MES-033"),
    ("A.6.1.2", "Objectifs de développement responsable", "Définir des objectifs pour un développement responsable des systèmes d'IA.", "Gestion des risques", "MES-029 MES-034"),
    ("A.6.1.3", "Processus de conception et de développement responsables", "Définir les processus de conception et de développement responsables.", "Gestion de la qualité", "MES-034 MES-005"),
    ("A.6.2.2", "Exigences et spécification", "Spécifier et documenter les exigences des nouveaux systèmes d'IA ou de leurs évolutions.", "Documentation", "MES-034"),
    ("A.6.2.3", "Documentation de conception et de développement", "Documenter la conception et le développement du système d'IA.", "Documentation", "MES-008"),
    ("A.6.2.4", "Vérification et validation", "Définir et documenter les mesures de vérification et de validation.", "Exactitude; Robustesse", "MES-035 MES-016"),
    ("A.6.2.5", "Déploiement", "Documenter un plan de déploiement et vérifier les exigences avant la mise en service.", "Gestion de la qualité", "MES-036"),
    ("A.6.2.6", "Exploitation et surveillance", "Définir les éléments nécessaires à l'exploitation et à la surveillance continue du système.", "Surveillance après commercialisation", "MES-021 MES-019 MES-003"),
    ("A.6.2.7", "Documentation technique", "Fournir la documentation technique aux parties concernées.", "Documentation", "MES-008 MES-011"),
    ("A.6.2.8", "Journaux d'événements", "Déterminer à quelles étapes enregistrer des journaux d'événements et les activer.", "Journalisation", "MES-009 MES-010"),
    ("A.7.2", "Données pour le développement", "Définir et documenter la gestion des données pour le développement et l'amélioration.", "Gouvernance des données", "MES-007"),
    ("A.7.3", "Acquisition des données", "Documenter l'acquisition et la sélection des données.", "Gouvernance des données", "MES-002 MES-007"),
    ("A.7.4", "Qualité des données", "Définir et vérifier les exigences de qualité des données.", "Gouvernance des données", "MES-007 MES-006"),
    ("A.7.5", "Provenance des données", "Enregistrer la provenance des données sur tout le cycle de vie.", "Gouvernance des données", "MES-002 MES-AML-M0025"),
    ("A.7.6", "Préparation des données", "Définir et documenter les critères et méthodes de préparation des données.", "Gouvernance des données", "MES-007"),
    ("A.8.2", "Documentation et information des utilisateurs", "Fournir aux utilisateurs les informations nécessaires sur le système d'IA.", "Transparence", "MES-011 MES-022"),
    ("A.8.3", "Signalement externe", "Permettre aux parties intéressées de signaler des effets négatifs du système.", "Transparence; Incidents", "MES-031 MES-043"),
    ("A.8.4", "Communication des incidents", "Définir comment communiquer les incidents aux utilisateurs du système.", "Incidents", "MES-037 MES-020"),
    ("A.8.5", "Information des parties intéressées", "Déterminer et documenter les informations à communiquer aux parties intéressées.", "Transparence", "MES-043 MES-022"),
    ("A.9.2", "Processus d'utilisation responsable", "Définir les processus pour une utilisation responsable des systèmes d'IA.", "Contrôle humain", "MES-029 MES-003"),
    ("A.9.3", "Objectifs d'utilisation responsable", "Identifier et documenter les objectifs qui guident l'utilisation responsable.", "Gestion des risques", "MES-029"),
    ("A.9.4", "Usage prévu", "S'assurer que le système est utilisé conformément à son usage prévu et à sa documentation.", "Contrôle humain", "MES-038"),
    ("A.10.2", "Répartition des responsabilités", "Répartir les responsabilités entre l'organisation, ses partenaires, fournisseurs et clients.", "Gestion des risques", "MES-040"),
    ("A.10.3", "Fournisseurs", "S'assurer que les services, produits et matériels des fournisseurs sont conformes à l'approche responsable.", "Gestion des risques; Cybersécurité", "MES-039 MES-017"),
    ("A.10.4", "Clients", "Tenir compte des attentes et besoins des clients dans l'approche responsable.", "Transparence", "MES-040 MES-011"),
]

# ---------- NIST AI RMF 1.0 ----------
ABR = {"GOVERN": "GV", "MAP": "MP", "MEASURE": "MS", "MANAGE": "MG"}
CATEGORIES_FR = {
    "GOVERN 1": "Politiques et processus", "GOVERN 2": "Responsabilités", "GOVERN 3": "Diversité et inclusion", "GOVERN 4": "Culture du risque",
    "GOVERN 5": "Parties prenantes", "GOVERN 6": "Tiers et chaîne d'approvisionnement", "MAP 1": "Contexte", "MAP 2": "Catégorisation du système",
    "MAP 3": "Capacités, bénéfices et coûts", "MAP 4": "Risques des composants tiers", "MAP 5": "Impacts", "MEASURE 1": "Méthodes et métriques",
    "MEASURE 2": "Caractéristiques de confiance", "MEASURE 3": "Suivi des risques", "MEASURE 4": "Efficacité de la mesure", "MANAGE 1": "Priorisation et réponse",
    "MANAGE 2": "Maximiser les bénéfices", "MANAGE 3": "Risques des tiers", "MANAGE 4": "Traitement et communication",
}
NIST = {  # sous-catégorie : (titre français, objet, mesures)
    "GOVERN 1.1": ("Exigences légales et réglementaires comprises", "Gestion des risques", "MES-005 MES-029"),
    "GOVERN 1.2": ("IA de confiance intégrée aux politiques", "Gestion des risques", "MES-029"),
    "GOVERN 1.3": ("Niveau de gestion des risques adapté à la tolérance au risque", "Gestion des risques", "MES-005"),
    "GOVERN 1.4": ("Processus de gestion des risques transparent", "Gestion des risques; Gestion de la qualité", "MES-005 MES-018"),
    "GOVERN 1.5": ("Surveillance et revue périodique de la gestion des risques", "Gestion des risques", "MES-041 MES-019"),
    "GOVERN 1.6": ("Inventaire des systèmes d'IA", "Documentation", "MES-032"),
    "GOVERN 1.7": ("Mise hors service sûre des systèmes d'IA", "Gestion des risques", "MES-044"),
    "GOVERN 2.1": ("Rôles, responsabilités et lignes de communication", "Gestion des risques", "MES-030"),
    "GOVERN 2.2": ("Formation à la gestion des risques IA", "Maîtrise de l'IA", "MES-013"),
    "GOVERN 2.3": ("Responsabilité de la direction", "Gestion des risques", "MES-030 MES-042"),
    "GOVERN 3.1": ("Diversité des équipes de décision", "Gestion des risques", "MES-030"),
    "GOVERN 3.2": ("Rôles de la supervision humaine définis", "Contrôle humain", "MES-027 MES-003"),
    "GOVERN 4.1": ("Culture de la pensée critique et de la sûreté", "Maîtrise de l'IA", "MES-013"),
    "GOVERN 4.2": ("Documentation et communication des risques et impacts", "Documentation", "MES-033 MES-008"),
    "GOVERN 4.3": ("Tests, détection des incidents et partage d'informations", "Incidents; Robustesse", "MES-016 MES-037"),
    "GOVERN 5.1": ("Recueil des retours externes", "Transparence", "MES-043"),
    "GOVERN 5.2": ("Intégration des retours des parties prenantes", "Transparence", "MES-043"),
    "GOVERN 6.1": ("Politiques sur les risques des tiers", "Gestion des risques; Cybersécurité", "MES-039"),
    "GOVERN 6.2": ("Plans de contingence pour les défaillances des tiers", "Robustesse", "MES-039 MES-015"),
    "MAP 1.1": ("Usage prévu et contexte documentés", "Gestion des risques", "MES-038"),
    "MAP 1.2": ("Équipes interdisciplinaires", "Gestion des risques", "MES-030"),
    "MAP 1.3": ("Mission et objectifs de l'organisation", "Gestion des risques", "MES-029"),
    "MAP 1.4": ("Valeur métier et contexte d'usage définis", "Gestion des risques", "MES-038"),
    "MAP 1.5": ("Tolérance au risque déterminée", "Gestion des risques", "MES-005"),
    "MAP 1.6": ("Exigences du système recueillies", "Documentation", "MES-034"),
    "MAP 2.1": ("Tâches et méthodes du système définies", "Documentation", "MES-034"),
    "MAP 2.2": ("Limites de connaissance et supervision humaine documentées", "Transparence; Contrôle humain", "MES-011 MES-003"),
    "MAP 2.3": ("Intégrité scientifique et TEVV", "Exactitude; Gouvernance des données", "MES-035 MES-007"),
    "MAP 3.1": ("Bénéfices potentiels examinés", "Gestion des risques", "MES-033"),
    "MAP 3.2": ("Coûts potentiels, y compris des erreurs, examinés", "Gestion des risques", "MES-033"),
    "MAP 3.3": ("Périmètre d'application défini", "Gestion des risques", "MES-038"),
    "MAP 3.4": ("Compétences des opérateurs définies", "Maîtrise de l'IA; Contrôle humain", "MES-013 MES-027"),
    "MAP 3.5": ("Processus de supervision humaine définis", "Contrôle humain", "MES-003"),
    "MAP 4.1": ("Risques juridiques et de propriété intellectuelle des composants tiers", "Gestion des risques", "MES-039 MES-017"),
    "MAP 4.2": ("Contrôles internes des composants tiers", "Cybersécurité", "MES-017 MES-AML-M0023"),
    "MAP 5.1": ("Probabilité et ampleur des impacts", "Gestion des risques", "MES-033 MES-005"),
    "MAP 5.2": ("Dialogue régulier avec les acteurs concernés", "Transparence", "MES-043"),
    "MEASURE 1.1": ("Méthodes et métriques de mesure des risques", "Gestion des risques; Exactitude", "MES-005 MES-014"),
    "MEASURE 1.2": ("Pertinence des métriques réévaluée", "Gestion de la qualité", "MES-041"),
    "MEASURE 1.3": ("Évaluations internes ou indépendantes", "Exactitude; Robustesse", "MES-035 MES-016"),
    "MEASURE 2.1": ("Tests et métriques TEVV documentés", "Documentation", "MES-035 MES-008"),
    "MEASURE 2.2": ("Évaluations impliquant des personnes", "Exactitude", "MES-035"),
    "MEASURE 2.3": ("Performance démontrée en conditions représentatives", "Exactitude", "MES-035 MES-014"),
    "MEASURE 2.4": ("Fonctionnement surveillé en production", "Surveillance après commercialisation", "MES-021 MES-019"),
    "MEASURE 2.5": ("Validité et fiabilité démontrées", "Exactitude; Robustesse", "MES-035"),
    "MEASURE 2.6": ("Sûreté évaluée régulièrement", "Robustesse", "MES-016 MES-015"),
    "MEASURE 2.7": ("Sécurité et résilience évaluées", "Cybersécurité; Robustesse", "MES-016 MES-025 MES-AML-M0035"),
    "MEASURE 2.8": ("Transparence et redevabilité examinées", "Transparence", "MES-011 MES-008"),
    "MEASURE 2.9": ("Modèle expliqué et sorties interprétées", "Transparence", "MES-045"),
    "MEASURE 2.10": ("Risques pour la vie privée examinés", "Gouvernance des données", "MES-AML-M0041 MES-024"),
    "MEASURE 2.11": ("Équité et biais évalués", "Gouvernance des données", "MES-006"),
    "MEASURE 2.12": ("Impact environnemental et durabilité évalués", "Gestion des risques", "MES-033"),
    "MEASURE 2.13": ("Efficacité des métriques TEVV évaluée", "Gestion de la qualité", "MES-041"),
    "MEASURE 3.1": ("Suivi des risques émergents", "Surveillance après commercialisation", "MES-019 MES-AML-M0042"),
    "MEASURE 3.2": ("Suivi des risques difficiles à mesurer", "Surveillance après commercialisation", "MES-019"),
    "MEASURE 3.3": ("Retours des utilisateurs finaux", "Transparence; Incidents", "MES-043 MES-031"),
    "MEASURE 4.1": ("Mesure adaptée au contexte de déploiement", "Gestion des risques", "MES-005"),
    "MEASURE 4.2": ("Résultats validés par des experts du domaine", "Exactitude", "MES-035"),
    "MEASURE 4.3": ("Gains et pertes de performance suivis", "Surveillance après commercialisation", "MES-021"),
    "MANAGE 1.1": ("Décision : le système atteint-il ses objectifs", "Gestion des risques", "MES-042"),
    "MANAGE 1.2": ("Traitement des risques priorisé", "Gestion des risques", "MES-005"),
    "MANAGE 1.3": ("Réponses aux risques élevés planifiées", "Gestion des risques", "MES-005 MES-042"),
    "MANAGE 1.4": ("Risques résiduels documentés", "Gestion des risques; Documentation", "MES-042"),
    "MANAGE 2.1": ("Ressources et alternatives non IA prises en compte", "Gestion des risques", "MES-042"),
    "MANAGE 2.2": ("Valeur des systèmes déployés maintenue", "Surveillance après commercialisation", "MES-021"),
    "MANAGE 2.3": ("Réponse aux risques inconnus", "Incidents", "MES-037"),
    "MANAGE 2.4": ("Désactivation ou remplacement possibles", "Contrôle humain; Robustesse", "MES-012 MES-044"),
    "MANAGE 3.1": ("Risques des ressources tierces surveillés", "Gestion des risques", "MES-039"),
    "MANAGE 3.2": ("Modèles pré-entraînés surveillés", "Cybersécurité", "MES-017 MES-021"),
    "MANAGE 4.1": ("Plans de surveillance après déploiement", "Surveillance après commercialisation", "MES-019"),
    "MANAGE 4.2": ("Amélioration continue intégrée", "Gestion de la qualité", "MES-041"),
    "MANAGE 4.3": ("Incidents et erreurs communiqués", "Incidents", "MES-037 MES-020"),
}


def L(s):
    return [x.strip() for x in s.split(";")]


def ecrire(nom, lot):
    (LOTS / nom).write_text(json.dumps(lot, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{nom} : {len(lot.get('noeuds', []))} nœuds, {len(lot.get('relations', []))} relations")


def main():
    # Lot ISO 42001 (+ mesures et acteurs de gouvernance)
    noeuds, relations = [], []
    for id_, nom, desc, type_, fin, etape, echelle, prio in MESURES:
        noeuds.append({"id": id_, "famille": "mesure", "nom": nom, "description": desc, "source": "ISO/IEC 42001 · NIST AI RMF",
                       "proprietes": {"domaine": G, "type": type_, "finalite": L(fin), "etape": L(etape), "echelle": echelle, "priorite": prio}})
    for id_, nom, desc, props in ACTEURS:
        noeuds.append({"id": id_, "famille": "acteur", "nom": nom, "description": desc, "source": "", "proprietes": props})
    for act, liste in MET_EN_OEUVRE.items():
        relations += [[act, "met en œuvre", m, {"role": "Responsable"}] for m in liste.split()]
    for m, liste in ATTENUE.items():
        relations += [[m, "atténue", e, {"fonction": L(FONCTION[m]), "origine": PROP}] for e in liste.split()]
    for clause, titre, resume, objet, mesures in ISO:
        sid = f"SOC-ISO42001-{clause}"
        section = SECTIONS_ISO[".".join(clause.split(".")[:2])]
        noeuds.append({"id": sid, "famille": "socle", "nom": f"ISO/IEC 42001 {clause} — {titre}", "description": resume,
                       "source": f"ISO/IEC 42001:2023, annexe A, {clause}",
                       "proprietes": {"referentiel": "ISO/IEC 42001", "section": section, "type": "Exigence", "objet": L(objet), "portee": "Certifiable"}})
        relations += [[sid, "prescrit", m, {"force": "Recommandée", "origine": PROP}] for m in mesures.split()]
    ecrire("iso_42001.json", {
        "lot": "ISO/IEC 42001:2023 — annexe A", "supprimer": ["SOC-002"],
        "perimetre": "38 mesures de référence de l'annexe A, mesures de gouvernance communes ISO 42001 / NIST AI RMF, acteurs Direction et Juridique.",
        "avertissement": "Intitulés traduits et résumés rédigés pour l'ontologie (texte ISO protégé). Rattachements aux mesures = propositions.",
        "noeuds": noeuds, "relations": relations})

    # Lot NIST AI RMF
    src = json.loads((RACINE / "ontologie" / "sources" / "nist_ai_rmf_1.0_sous_categories.json").read_text(encoding="utf-8"))
    officiel = src["sous_categories"]
    manquants = set(officiel) ^ set(NIST)
    if manquants:
        raise SystemExit(f"Sous-catégories non alignées : {sorted(manquants)}")
    noeuds, relations = [], []
    for k, (titre, objet, mesures) in NIST.items():
        fonction, num = k.split()
        sid = f"SOC-NIST-{ABR[fonction]}-{num}"
        cat = f"{fonction} {num.split('.')[0]}"
        texte = re.sub(r"(\w)- (\w)", r"\1\2", officiel[k])
        noeuds.append({"id": sid, "famille": "socle", "nom": f"NIST AI RMF {k} — {titre}", "description": texte,
                       "source": f"NIST AI 100-1 (AI RMF 1.0), {k}",
                       "proprietes": {"referentiel": "NIST AI RMF", "section": f"{cat} — {CATEGORIES_FR[cat]}", "type": "Recommandation",
                                      "objet": L(objet), "portee": "Volontaire"}})
        relations += [[sid, "prescrit", m, {"force": "Recommandée", "origine": PROP}] for m in mesures.split()]
    ecrire("nist_ai_rmf.json", {
        "lot": "NIST AI RMF 1.0 (NIST AI 100-1)",
        "perimetre": "72 sous-catégories des fonctions GOVERN, MAP, MEASURE et MANAGE.",
        "avertissement": "Énoncés officiels en anglais (domaine public), titres traduits. Rattachements aux mesures = propositions.",
        "noeuds": noeuds, "relations": relations})

    # Lot ISO/IEC 27090 (en attente du texte)
    ecrire("iso_27090.json", {
        "lot": "ISO/IEC 27090 — en attente du texte",
        "avertissement": "Nœud de référentiel seul : clauses, menaces et mesures à intégrer quand le texte de la norme sera disponible.",
        "noeuds": [{"id": "SOC-ISO27090", "famille": "socle", "nom": "ISO/IEC 27090 — Menaces et défaillances de sécurité des systèmes d'IA",
                    "description": "Lignes directrices pour traiter les menaces de sécurité et les défaillances propres aux systèmes d'IA. Contenu détaillé à intégrer.",
                    "source": "ISO/IEC 27090", "proprietes": {"referentiel": "ISO/IEC 27090", "type": "Recommandation", "objet": ["Cybersécurité"], "portee": "Volontaire"}}],
        "relations": []})


if __name__ == "__main__":
    main()
