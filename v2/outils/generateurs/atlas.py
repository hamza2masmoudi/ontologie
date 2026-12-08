"""Génère ontologie/lots/mitre_atlas.json depuis les données officielles MITRE ATLAS (ontologie/sources/ATLAS-*.yaml).

- Techniques principales des tactiques qui visent le système (hors Reconnaissance et Développement de ressources)
  → Événements redoutés EVR-AML-Txxxx
- Parades (mitigations) → Mesures MES-AML-Mxxxx
- Liens officiels parade → technique (relationship « mitigates ») → relations « atténue » (origine : Correspondance officielle)
- Rattachements aux actifs et aux mesures existantes → propositions à valider

Usage : .venv/bin/python outils/generateurs/atlas.py
"""
import json
import re
from collections import defaultdict
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[2]
SOURCE = sorted((RACINE / "ontologie" / "sources").glob("ATLAS-*.yaml"))[-1]

TACTIQUES = {"AML.TA0000": "Accès au modèle d'IA", "AML.TA0001": "Adaptation de l'attaque", "AML.TA0004": "Accès initial",
             "AML.TA0005": "Exécution", "AML.TA0006": "Persistance", "AML.TA0007": "Évasion des défenses",
             "AML.TA0008": "Découverte", "AML.TA0009": "Collecte", "AML.TA0010": "Exfiltration", "AML.TA0011": "Impact",
             "AML.TA0012": "Élévation de privilèges", "AML.TA0013": "Accès aux identifiants", "AML.TA0014": "Commande et contrôle",
             "AML.TA0015": "Mouvement latéral"}
EXCLUES = {"AML.TA0002", "AML.TA0003"}  # Reconnaissance, Développement de ressources

NOMS_T = {
    "T0005": "Réplication du comportement d'un modèle", "T0007": "Découverte d'artefacts d'IA", "T0010": "Compromission de la chaîne d'approvisionnement",
    "T0011": "Exécution par l'utilisateur", "T0012": "Comptes valides", "T0013": "Découverte de l'ontologie du modèle", "T0014": "Découverte de la famille du modèle",
    "T0015": "Évasion du modèle d'IA", "T0018": "Manipulation d'un artefact de modèle", "T0020": "Empoisonnement des données d'entraînement",
    "T0024": "Exfiltration via l'API d'inférence", "T0025": "Exfiltration par des moyens cyber", "T0029": "Déni de service IA", "T0031": "Érosion de l'intégrité du modèle",
    "T0034": "Détournement des coûts de calcul", "T0035": "Collecte d'artefacts d'IA", "T0036": "Données issues des référentiels d'information",
    "T0037": "Données du système local", "T0040": "Accès à l'API d'inférence du modèle", "T0041": "Accès à l'environnement physique",
    "T0042": "Vérification de l'attaque", "T0043": "Fabrication de données contradictoires", "T0044": "Accès complet au modèle",
    "T0046": "Saturation du système d'IA par des données parasites", "T0047": "Produit ou service intégrant l'IA", "T0048": "Préjudices externes",
    "T0049": "Exploitation d'une application exposée", "T0050": "Interpréteur de commandes et de scripts", "T0051": "Injection de prompt",
    "T0052": "Hameçonnage", "T0053": "Invocation d'outils d'agent IA", "T0054": "Jailbreak de LLM", "T0055": "Identifiants non sécurisés",
    "T0059": "Érosion de l'intégrité des jeux de données", "T0061": "Auto-réplication de prompt", "T0062": "Découverte des hallucinations du LLM",
    "T0063": "Découverte des sorties du modèle", "T0065": "Fabrication de prompts", "T0066": "Fabrication de contenus pour le RAG",
    "T0067": "Manipulation des composants de réponse du LLM", "T0068": "Obfuscation de prompt", "T0069": "Découverte des informations système du LLM",
    "T0070": "Empoisonnement du RAG", "T0071": "Injection de fausses entrées dans le RAG", "T0072": "Canal de communication cyber",
    "T0073": "Usurpation d'identité", "T0074": "Dissimulation (masquerading)", "T0075": "Découverte des ressources de l'entreprise",
    "T0076": "Corruption des fichiers de modèle pour gêner l'analyse", "T0077": "Rendu de réponse du LLM", "T0078": "Compromission par navigation (drive-by)",
    "T0080": "Empoisonnement du contexte d'un agent IA", "T0081": "Modification de la configuration d'un agent IA", "T0082": "Collecte d'identifiants via le RAG",
    "T0083": "Identifiants issus de la configuration d'un agent", "T0084": "Découverte de la configuration d'un agent IA", "T0085": "Données issues des services d'IA",
    "T0086": "Exfiltration via l'invocation d'outils d'agent", "T0088": "Génération d'hypertrucages", "T0089": "Découverte de l'environnement de l'entreprise",
    "T0090": "Extraction des identifiants du système", "T0091": "Matériel d'authentification alternatif", "T0092": "Manipulation de l'historique de conversation",
    "T0093": "Infiltration de prompt via une application exposée", "T0094": "Exécution différée d'instructions LLM", "T0096": "API de service d'IA",
    "T0097": "Contournement de virtualisation ou de bac à sable", "T0098": "Collecte d'identifiants des outils d'agent", "T0099": "Empoisonnement des données d'un outil d'agent",
    "T0100": "Appâts pour agents IA (clickbait)", "T0101": "Destruction de données via un outil d'agent", "T0102": "Génération de commandes malveillantes",
    "T0103": "Déploiement d'un agent IA", "T0105": "Évasion vers l'hôte", "T0106": "Exploitation pour l'accès aux identifiants",
    "T0107": "Exploitation pour l'évasion des défenses", "T0108": "Agent IA (commande et contrôle)", "T0109": "Retrait soudain dans la chaîne d'approvisionnement (rug pull)",
    "T0110": "Empoisonnement d'outils d'agent IA", "T0111": "Gonflement de réputation dans la chaîne d'approvisionnement", "T0112": "Compromission de machine",
    "T0113": "Vol de cookie de session web", "T0114": "Interface web de service d'IA", "T0117": "Adaptation autonome du chemin d'attaque",
    "T0118": "Communication autonome entre agents IA", "T0119": "Exploitation d'un pipeline de traitement automatique d'artefacts", "T0120": "Dépôt d'artefacts d'IA",
    "T0121": "Reconstruction de l'environnement d'un agent", "T0122": "Exploitation de services distants", "T0123": "Fichiers ou informations obfusqués",
    "T0124": "Orchestration autonome d'attaque", "T0125": "Création de compte", "T0126": "Collecte automatisée", "T0127": "Données préparées pour l'exfiltration",
    "T0129": "Déclencheurs dans des entrées multimodales", "T0130": "Biaisage des réponses d'un agent IA", "T0131": "Liens piégés vers un assistant IA",
    "T0132": "Services d'IA mal configurés ou exposés", "T0133": "Découverte des capacités d'exécution d'un agent", "T0134": "Dissimulation ciblée envers l'IA (cloaking)",
    "T0135": "Sorties de modèles d'IA", "T0136": "Exfiltration via l'interface utilisateur IA", "T0137": "Extraction d'informations d'entraînement depuis le modèle",
    "T0138": "Effacement des traces", "T0140": "Routage centralisé des requêtes de service d'IA", "T0141": "Nettoyage des métadonnées des requêtes IA",
    "T0142": "Exécution déclenchée par un événement", "T0143": "Propagation de prompt", "T0144": "Récupération des paramètres internes du modèle",
    "T0145": "Empoisonnement de l'environnement d'apprentissage d'un agent", "T0146": "Transformation d'un modèle pour préparer une attaque",
    "T0147": "Empoisonnement du modèle d'IA", "T0148": "Code malveillant dans des artefacts d'IA", "T0149": "Manipulation du modèle à l'exécution",
    "T0150": "Analyse de canaux auxiliaires", "T0151": "Induction de fautes matérielles", "T0152": "Activation d'un cheval de Troie matériel",
    "T0153": "Collecte de données dans la mémoire des accélérateurs",
}
NOMS_M = {
    "M0000": "Limiter la diffusion publique d'informations", "M0001": "Limiter la diffusion des artefacts de modèle", "M0002": "Obfuscation des sorties (IA prédictive)",
    "M0003": "Durcissement du modèle (IA prédictive)", "M0004": "Limiter le volume et la fréquence des requêtes", "M0005": "Contrôle d'accès aux modèles et données au repos",
    "M0006": "Ensembles de modèles (IA prédictive)", "M0007": "Assainissement des données d'entraînement", "M0008": "Validation du modèle d'IA",
    "M0009": "Fusion multi-capteurs (IA prédictive)", "M0010": "Restauration des entrées (IA prédictive)", "M0011": "Restreindre le chargement de bibliothèques",
    "M0012": "Chiffrement des informations sensibles", "M0013": "Signature de code", "M0014": "Vérification des artefacts d'IA",
    "M0015": "Détection des entrées contradictoires (IA prédictive)", "M0016": "Analyse de vulnérabilités", "M0017": "Méthodes de distribution des modèles",
    "M0018": "Formation des utilisateurs", "M0019": "Contrôle d'accès aux modèles et données en production", "M0020": "Garde-fous de l'IA générative",
    "M0021": "Lignes directrices de l'IA générative", "M0022": "Alignement du modèle génératif", "M0023": "Nomenclature d'IA (AI BOM)",
    "M0024": "Journalisation et surveillance de la télémétrie IA", "M0025": "Provenance des jeux de données", "M0026": "Gestion des accès de service des agents IA",
    "M0027": "Gestion des accès délégués aux agents IA", "M0028": "Contrôle d'accès aux outils des agents IA", "M0029": "Humain dans la boucle pour les actions d'agents",
    "M0030": "Restreindre l'invocation d'outils sur des données non fiables", "M0031": "Durcissement de la mémoire des agents", "M0032": "Segmentation des composants d'agents IA",
    "M0033": "Validation des entrées et sorties des composants d'agents", "M0034": "Détection des hypertrucages", "M0035": "Red team IA",
    "M0036": "Limiter la consommation de ressources des charges IA", "M0037": "Contrôles de l'extension d'autorité des agents", "M0038": "Détection de dérive de périmètre des agents",
    "M0039": "Leurres IA (honeypots)", "M0040": "Dégradation adaptative des réponses", "M0041": "Entraînement et inférence préservant la vie privée",
    "M0042": "Programme de renseignement sur les menaces", "M0043": "Cycle de vie des ressources externes des agents",
}
TECHNIQUE = {"T0020": "Empoisonnement des données", "T0059": "Empoisonnement des données", "T0070": "Empoisonnement des données", "T0071": "Empoisonnement des données",
             "T0018": "Empoisonnement du modèle", "T0147": "Empoisonnement du modèle", "T0148": "Empoisonnement du modèle", "T0149": "Empoisonnement du modèle",
             "T0015": "Évasion (exemples contradictoires)", "T0043": "Évasion (exemples contradictoires)", "T0129": "Évasion (exemples contradictoires)",
             "T0051": "Injection de prompt directe; Injection de prompt indirecte", "T0093": "Injection de prompt indirecte", "T0066": "Injection de prompt indirecte",
             "T0080": "Injection de prompt indirecte", "T0054": "Jailbreak", "T0005": "Extraction du modèle", "T0024": "Extraction du modèle",
             "T0144": "Extraction du modèle; Inversion de modèle", "T0137": "Inférence d'appartenance; Inversion de modèle",
             "T0010": "Compromission de la chaîne d'approvisionnement", "T0109": "Compromission de la chaîne d'approvisionnement",
             "T0111": "Compromission de la chaîne d'approvisionnement", "T0119": "Compromission de la chaîne d'approvisionnement",
             "T0029": "Épuisement des ressources", "T0034": "Épuisement des ressources", "T0046": "Épuisement des ressources"}
PROPRIETE_PAR_TACTIQUE = {"AML.TA0009": "Confidentialité", "AML.TA0010": "Confidentialité", "AML.TA0013": "Confidentialité"}

# Actifs menacés (proposition) — ACF-012 « Agent IA et outils » est créé par ce lot
AGENT = "ACF-012"
MENACE = {
    "ACF-001": "T0020 T0059 T0137", "ACF-002": "T0065 T0146 T0005 T0015 T0018 T0024 T0031 T0035 T0044 T0051 T0054 T0144 T0147 T0149",
    "ACF-003": "T0066 T0070 T0071 T0082", "ACF-004": "T0113 T0029 T0034 T0040 T0046 T0049 T0096 T0132", "ACF-005": "T0036 T0037 T0055 T0075 T0089 T0097 T0150 T0090 T0105 T0112 T0151 T0152 T0153",
    "ACF-007": "T0092 T0129", "ACF-009": "T0123 T0010 T0076 T0109 T0111 T0119 T0148", "ACF-011": "T0067 T0077 T0088 T0130 T0135",
    AGENT: "T0131 T0134 T0053 T0080 T0081 T0083 T0084 T0086 T0098 T0099 T0100 T0101 T0103 T0110 T0121 T0133 T0145",
}
# Mesures existantes qui atténuent aussi des techniques ATLAS (proposition)
EXISTANTES = {
    "MES-001": "T0051 T0054 T0068 T0093", "MES-002": "T0020 T0059", "MES-004": "T0024 T0029 T0034 T0046", "MES-007": "T0020 T0059",
    "MES-009": "T0138", "MES-012": "T0053 T0101", "MES-016": "T0015 T0051 T0054", "MES-017": "T0010 T0018 T0147 T0148",
    "MES-025": "T0025 T0035 T0044 T0144", "MES-003": "T0053 T0130",
}
DOMAINE_M = {"Agent": "IA agentique", "Generative": "Sécurité des applications LLM", "Predictive": "Sécurité des modèles"}
ETAPES = {"Business and Data Understanding": "Conception", "Data Preparation": "Données (collecte, préparation)",
          "AI Model Engineering": "Entraînement", "AI Model Evaluation": "Évaluation et validation", "Deployment": "Déploiement",
          "Monitoring and Maintenance": "Exploitation et surveillance"}


def resume(texte, limite=320):
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", texte or "")
    t = re.sub(r"\{\{[^}]*\}\}", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    phrases = re.split(r"(?<=[.!?])\s+", t)
    sortie = ""
    for p in phrases:
        if len(sortie) + len(p) > limite and sortie:
            break
        sortie = (sortie + " " + p).strip()
    return sortie[:limite + 80]


def main():
    d = yaml.safe_load(SOURCE.read_text(encoding="utf-8"))
    version = d["collection"]["version"]
    tech, mitig = d["techniques"], d["mitigations"]
    tactiques, mitige = defaultdict(set), defaultdict(set)
    for groupe in d["relationships"].values():
        for liste in groupe.values():
            for r in liste:
                if r["relationship-type"] == "achieves":
                    tactiques[r["source"]].add(r["target"])
                elif r["relationship-type"] == "mitigates":
                    cible = r["target"] if r["target"].count(".") == 1 else r["target"].rsplit(".", 1)[0]
                    mitige[r["source"]].add(cible)

    gardes = [k for k in tech if k.count(".") == 1 and not tactiques[k] <= EXCLUES]
    manquants = [k for k in gardes if k.split(".")[1] not in NOMS_T]
    if manquants:
        raise SystemExit(f"Nom français manquant pour : {manquants}")

    noeuds, relations = [], []
    for k in gardes:
        court = k.split(".")[1]
        tacs = [TACTIQUES[t] for t in sorted(tactiques[k]) if t in TACTIQUES]
        props = {"categorie": ["Attaque contre la sécurité"], "tactique_atlas": tacs}
        if court in TECHNIQUE:
            props["technique"] = TECHNIQUE[court].split("; ")
        prop_cid = sorted({PROPRIETE_PAR_TACTIQUE[t] for t in tactiques[k] if t in PROPRIETE_PAR_TACTIQUE})
        if prop_cid:
            props["propriete_atteinte"] = prop_cid
        noeuds.append({"id": f"EVR-AML-{court}", "famille": "evenement", "nom": NOMS_T[court],
                       "description": resume(tech[k].get("description")), "source": f"MITRE ATLAS {k} — {tech[k]['name']}",
                       "proprietes": props})

    for k, m in mitig.items():
        court = k.split(".")[1]
        nom_en = m["name"]
        domaine = next((v for cle, v in DOMAINE_M.items() if cle in nom_en), "Sécurité des modèles")
        cats = " ".join(m.get("categories", []))
        props = {"domaine": domaine, "type": "Organisationnelle" if "Policy" in cats else "Technique",
                 "finalite": ["Réduire un risque cyber"],
                 "etape": sorted({ETAPES[p] for p in m.get("lifecycle-phases", []) if p in ETAPES})}
        noeuds.append({"id": f"MES-AML-{court}", "famille": "mesure", "nom": NOMS_M[court],
                       "description": resume(m.get("description")), "source": f"MITRE ATLAS {k} — {nom_en}",
                       "proprietes": {kk: vv for kk, vv in props.items() if vv}})
        for t in sorted(mitige.get(k, ())):
            if t in gardes:
                relations.append([f"MES-AML-{court}", "atténue", f"EVR-AML-{t.split('.')[1]}", {"origine": "Correspondance officielle"}])

    noeuds.append({"id": AGENT, "famille": "actif", "nom": "Agent IA et outils",
                   "description": "Agent autonome, ses outils, sa mémoire et ses accès délégués.", "source": "MITRE ATLAS",
                   "proprietes": {"type": "Agent ou outil", "etape": ["Exploitation et surveillance"]}})
    for actif, liste in MENACE.items():
        for t in liste.split():
            relations.append([f"EVR-AML-{t}", "menace", actif])
    for mesure, liste in EXISTANTES.items():
        for t in liste.split():
            relations.append([mesure, "atténue", f"EVR-AML-{t}", {"origine": "Proposition à valider"}])

    lot = {"lot": f"MITRE ATLAS {version}",
           "perimetre": "Techniques principales des tactiques visant le système (hors Reconnaissance et Développement de ressources), parades et liens officiels parade → technique.",
           "avertissement": "Noms traduits en français ; descriptions officielles en anglais. Liens vers les actifs et les mesures existantes = propositions.",
           "noeuds": noeuds, "relations": relations}
    sortie = RACINE / "ontologie" / "lots" / "mitre_atlas.json"
    sortie.write_text(json.dumps(lot, ensure_ascii=False, indent=1), encoding="utf-8")
    nb = defaultdict(int)
    for n in noeuds:
        nb[n["famille"]] += 1
    officiels = sum(1 for r in relations if len(r) > 3 and r[3].get("origine") == "Correspondance officielle")
    print(f"{sortie.name} : {dict(nb)} · {len(relations)} relations dont {officiels} officielles")


if __name__ == "__main__":
    main()
