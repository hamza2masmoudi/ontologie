"""Génère ontologie/lots/proprietes_existants.json : propriétés des 97 nœuds déjà présents."""
import json
import sys
from pathlib import Path

RACINE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
L = lambda s: [x.strip() for x in s.split(";")]

HR, FO, DE, GP = "Haut risque", "Fournisseur", "Déployeur", "Fournisseur de modèle GPAI"
D25, D25b, D26 = "2 févr. 2025", "2 août 2025", "2 août 2026"


def aia(section, objet, niveau, operateur, application):
    return {"referentiel": "AI Act", "section": section, "type": "Obligation", "objet": L(objet), "portee": "Contraignante",
            "niveau_risque": L(niveau) if niveau else [], "operateur": L(operateur), "application": application}


SOCLE = {
    "SOC-002": {"referentiel": "ISO/IEC 42001", "section": "Annexe A", "type": "Exigence", "objet": L("Gestion des risques; Gestion de la qualité"), "portee": "Certifiable"},
    "SOC-003": {"referentiel": "OWASP LLM Top 10", "section": "LLM01:2025", "type": "Bonne pratique", "objet": ["Cybersécurité"], "portee": "Volontaire"},
    "SOC-004": {"referentiel": "OWASP LLM Top 10", "section": "LLM04:2025", "type": "Bonne pratique", "objet": L("Cybersécurité; Gouvernance des données"), "portee": "Volontaire"},
    "SOC-AIA-4": aia("Chapitre I — Dispositions générales", "Maîtrise de l'IA", "", f"{FO}; {DE}", D25),
    "SOC-AIA-9": aia("Chapitre III, section 2", "Gestion des risques", HR, FO, D26),
    "SOC-AIA-10.2": aia("Chapitre III, section 2", "Gouvernance des données", HR, FO, D26),
    "SOC-AIA-10.3": aia("Chapitre III, section 2", "Gouvernance des données", HR, FO, D26),
    "SOC-AIA-11": aia("Chapitre III, section 2", "Documentation", HR, FO, D26),
    "SOC-AIA-12": aia("Chapitre III, section 2", "Journalisation", HR, FO, D26),
    "SOC-AIA-13": aia("Chapitre III, section 2", "Transparence", HR, FO, D26),
    "SOC-AIA-14": aia("Chapitre III, section 2", "Contrôle humain", HR, FO, D26),
    "SOC-AIA-15.1": aia("Chapitre III, section 2", "Exactitude; Robustesse; Cybersécurité", HR, FO, D26),
    "SOC-AIA-15.3": aia("Chapitre III, section 2", "Exactitude; Transparence", HR, FO, D26),
    "SOC-AIA-15.4": aia("Chapitre III, section 2", "Robustesse", HR, FO, D26),
    "SOC-AIA-15.5": aia("Chapitre III, section 2", "Cybersécurité", HR, FO, D26),
    "SOC-AIA-17": aia("Chapitre III, section 3", "Gestion de la qualité", HR, FO, D26),
    "SOC-AIA-26.2": aia("Chapitre III, section 3", "Contrôle humain", HR, DE, D26),
    "SOC-AIA-26.4": aia("Chapitre III, section 3", "Gouvernance des données", HR, DE, D26),
    "SOC-AIA-26.5": aia("Chapitre III, section 3", "Incidents; Surveillance après commercialisation", HR, DE, D26),
    "SOC-AIA-26.6": aia("Chapitre III, section 3", "Journalisation", HR, DE, D26),
    "SOC-AIA-27": aia("Chapitre III, section 3", "Gestion des risques", HR, DE, D26),
    "SOC-AIA-50.1": aia("Chapitre IV — Transparence", "Transparence", "Transparence", FO, D26),
    "SOC-AIA-50.2": aia("Chapitre IV — Transparence", "Transparence", "Transparence", FO, D26),
    "SOC-AIA-50.4": aia("Chapitre IV — Transparence", "Transparence", "Transparence", DE, D26),
    "SOC-AIA-55.1a": aia("Chapitre V — Modèles GPAI", "Gestion des risques; Cybersécurité", "GPAI à risque systémique", GP, D25b),
    "SOC-AIA-55.1c": aia("Chapitre V — Modèles GPAI", "Incidents", "GPAI à risque systémique", GP, D25b),
    "SOC-AIA-55.1d": aia("Chapitre V — Modèles GPAI", "Cybersécurité", "GPAI à risque systémique", GP, D25b),
    "SOC-AIA-72": aia("Chapitre IX — Surveillance", "Surveillance après commercialisation", HR, FO, D26),
    "SOC-AIA-73": aia("Chapitre IX — Surveillance", "Incidents", HR, FO, D26),
}

AT = "Attaque contre la sécurité"
EVR = {
    "EVR-001": {"categorie": [AT], "technique": ["Empoisonnement des données"], "tactique_atlas": ["Persistance"], "phase": ["Entraînement"], "vecteur": ["Données d'entraînement"], "vulnerabilite": ["Données"], "propriete_atteinte": ["Intégrité"], "resultat": ["Sorties manipulées"]},
    "EVR-002": {"categorie": [AT], "technique": L("Injection de prompt directe; Injection de prompt indirecte"), "tactique_atlas": ["Exécution"], "phase": ["Déploiement / inférence"], "vecteur": L("Prompt utilisateur; Contenu externe (RAG, web, fichiers)"), "connaissance": ["Boîte noire"], "vulnerabilite": ["Conception"], "propriete_atteinte": L("Intégrité; Détournement d'usage"), "resultat": L("Contournement des garde-fous; Fuite de données")},
    "EVR-003": {"categorie": [AT], "technique": ["Extraction du modèle"], "tactique_atlas": ["Exfiltration"], "phase": ["Déploiement / inférence"], "vecteur": ["API"], "connaissance": ["Boîte noire"], "propriete_atteinte": ["Confidentialité"], "resultat": ["Vol du modèle"]},
    "EVR-004": {"categorie": [AT], "technique": L("Empoisonnement du modèle; Compromission de la chaîne d'approvisionnement"), "tactique_atlas": ["Persistance"], "phase": ["Entraînement"], "vecteur": ["Composant tiers"], "propriete_atteinte": ["Intégrité"], "resultat": ["Sorties manipulées"]},
    "EVR-005": {"categorie": [AT], "technique": ["Évasion (exemples contradictoires)"], "tactique_atlas": ["Évasion des défenses"], "phase": ["Déploiement / inférence"], "vecteur": ["Prompt utilisateur"], "propriete_atteinte": ["Intégrité"], "resultat": L("Sorties manipulées; Contournement des garde-fous")},
    "EVR-006": {"categorie": [AT], "technique": L("Inférence d'appartenance; Inversion de modèle"), "tactique_atlas": ["Collecte"], "phase": ["Déploiement / inférence"], "vecteur": ["API"], "propriete_atteinte": ["Confidentialité"], "resultat": ["Fuite de données"]},
    "EVR-007": {"categorie": L("Attaque contre la sécurité; Défaut d'exactitude ou de robustesse"), "vulnerabilite": L("Conception; Implémentation"), "propriete_atteinte": ["Intégrité"], "resultat": ["Sorties manipulées"]},
    "EVR-008": {"categorie": L("Discrimination; Atteinte aux droits fondamentaux"), "phase": ["Entraînement"], "vulnerabilite": ["Données"]},
    "EVR-009": {"categorie": L("Discrimination; Défaut d'exactitude ou de robustesse"), "phase": ["Déploiement / inférence"], "vulnerabilite": ["Conception"]},
    "EVR-010": {"categorie": L("Défaut d'exactitude ou de robustesse; Atteinte à la santé ou à la sécurité"), "vulnerabilite": L("Implémentation; Configuration"), "propriete_atteinte": L("Disponibilité; Intégrité"), "resultat": ["Déni de service"]},
    "EVR-011": {"categorie": L("Atteinte à la santé ou à la sécurité; Atteinte aux droits fondamentaux"), "vulnerabilite": ["Conception"]},
    "EVR-012": {"categorie": ["Défaut de transparence"], "resultat": ["Désinformation"]},
    "EVR-013": {"categorie": ["Atteinte aux droits fondamentaux"]},
}

P1, P2, P3 = "P1 Critique (avant mise en production)", "P2 Élevée (0 à 6 mois)", "P3 Moyenne (6 à 12 mois)"
def mes(domaine, type_, finalite, etape, echelle, priorite):
    return {"domaine": domaine, "type": type_, "finalite": L(finalite), "etape": L(etape), "echelle": echelle, "priorite": priorite}
G, SM, SD, LLM, CA, OBS, RES, SA, IA_ = ("Gouvernance et conformité", "Sécurité des modèles", "Sécurité des données",
    "Sécurité des applications LLM", "Chaîne d'approvisionnement", "Observabilité et détection", "Résilience et arrêt d'urgence",
    "Sûreté et alignement", "Identité et accès")
EX, DEP, EVAL, DON, ENT, CONC = ("Exploitation et surveillance", "Déploiement", "Évaluation et validation", "Données (collecte, préparation)", "Entraînement", "Conception")
MES = {
    "MES-001": mes(LLM, "Technique", "Réduire un risque cyber", f"{DEP}; {EX}", "Système d'IA", P1),
    "MES-002": mes(SD, "Documentaire", "Assurer la traçabilité; Prouver la conformité", DON, "Modèle", P1),
    "MES-003": mes(SA, "Organisationnelle", "Garantir le contrôle humain", EX, "Système d'IA", P1),
    "MES-004": mes(SM, "Technique", "Réduire un risque cyber", DEP, "Composant", P2),
    "MES-005": mes(G, "Organisationnelle", "Prouver la conformité; Réduire un risque cyber", f"{CONC}; {EX}", "Organisation", P1),
    "MES-006": mes(SA, "Technique", "Prouver la conformité", f"{DON}; {EVAL}", "Modèle", P2),
    "MES-007": mes(SD, "Technique", "Prouver la conformité", DON, "Modèle", P2),
    "MES-008": mes(G, "Documentaire", "Prouver la conformité; Assurer la transparence", CONC, "Système d'IA", P2),
    "MES-009": mes(OBS, "Technique", "Assurer la traçabilité", EX, "Système d'IA", P1),
    "MES-010": mes(OBS, "Organisationnelle", "Assurer la traçabilité; Prouver la conformité", EX, "Système d'IA", P2),
    "MES-011": mes(G, "Documentaire", "Assurer la transparence", DEP, "Système d'IA", P2),
    "MES-012": mes(RES, "Technique", "Garantir le contrôle humain", f"{CONC}; {EX}", "Système d'IA", P1),
    "MES-013": mes(G, "Organisationnelle", "Prouver la conformité; Garantir le contrôle humain", DEP, "Organisation", P2),
    "MES-014": mes(SM, "Documentaire", "Assurer la transparence", EVAL, "Modèle", P2),
    "MES-015": mes(RES, "Technique", "Réduire un risque cyber", CONC, "Système d'IA", P2),
    "MES-016": mes(SM, "Technique", "Réduire un risque cyber", f"{EVAL}; {EX}", "Modèle", P1),
    "MES-017": mes(CA, "Technique", "Réduire un risque cyber", f"{CONC}; {ENT}", "Composant", P1),
    "MES-018": mes(G, "Organisationnelle", "Prouver la conformité", CONC, "Organisation", P3),
    "MES-019": mes(OBS, "Organisationnelle", "Prouver la conformité", EX, "Système d'IA", P2),
    "MES-020": mes(G, "Organisationnelle", "Prouver la conformité", EX, "Organisation", P1),
    "MES-021": mes(OBS, "Organisationnelle", "Réduire un risque cyber", EX, "Système d'IA", P2),
    "MES-022": mes(G, "Organisationnelle", "Assurer la transparence", DEP, "Système d'IA", P2),
    "MES-023": mes(LLM, "Technique", "Assurer la transparence", EX, "Système d'IA", P2),
    "MES-024": mes(G, "Juridique et contractuelle", "Prouver la conformité", DEP, "Système d'IA", P2),
    "MES-025": mes(SM, "Technique", "Réduire un risque cyber; Protéger les données", f"{DEP}; {EX}", "Système d'IA", P1),
    "MES-026": mes(SD, "Technique", "Prouver la conformité", EX, "Système d'IA", P2),
    "MES-027": mes(G, "Organisationnelle", "Garantir le contrôle humain", DEP, "Organisation", P2),
    "MES-028": mes(SA, "Technique", "Prouver la conformité", f"{ENT}; {EX}", "Modèle", P3),
}

ACT = {
    "ACT-001": {"type_ai_act": "Fournisseur", "responsabilites": "Conformité du système avant mise sur le marché, documentation, gestion des risques, surveillance après commercialisation."},
    "ACT-002": {"type_ai_act": "Déployeur", "responsabilites": "Utilisation conforme à la notice, contrôle humain, surveillance en exploitation, conservation des journaux."},
    "ACT-003": {"role_interne": "RSSI et équipe sécurité", "position": "Interne"},
    "ACT-004": {"role_interne": "DPO", "position": "Interne"},
    "ACT-005": {"role_interne": "Équipe data / ML", "position": "Interne"},
    "ACT-009": {"type_ai_act": "Fournisseur de modèle GPAI", "position": "Externe"},
    "ACT-010": {"role_interne": "Superviseur humain", "position": "Interne"},
}

ACF = {
    "ACF-001": {"type": "Données d'entraînement", "etape": L(f"{DON}; {ENT}"), "sensibilite": L("Confidentiel; Données personnelles"), "proprietaire": "ACT-005"},
    "ACF-002": {"type": "Modèle", "etape": L(f"{ENT}; {DEP}"), "sensibilite": ["Propriété intellectuelle"], "proprietaire": "ACT-005"},
    "ACF-003": {"type": "Pipeline RAG", "etape": [EX], "sensibilite": ["Confidentiel"]},
    "ACF-004": {"type": "API", "etape": L(f"{DEP}; {EX}")},
    "ACF-005": {"type": "Infrastructure", "etape": L(f"{DEP}; {EX}"), "proprietaire": "ACT-003"},
    "ACF-006": {"type": "Données de validation et de test", "etape": [EVAL], "sensibilite": ["Confidentiel"]},
    "ACF-007": {"type": "Données d'entrée", "etape": [EX], "sensibilite": ["Données personnelles"]},
    "ACF-008": {"type": "Journaux", "etape": [EX], "sensibilite": L("Données personnelles; Confidentiel"), "proprietaire": "ACT-003"},
    "ACF-009": {"type": "Composant pré-entraîné", "etape": L(f"{CONC}; {ENT}")},
    "ACF-010": {"type": "Modèle GPAI", "etape": L(f"{ENT}; {DEP}"), "sensibilite": ["Propriété intellectuelle"]},
    "ACF-011": {"type": "Sorties générées", "etape": [EX]},
}

KPI = {
    "KPI-001": {"composante": "Couverture des exigences", "evaluation": "Score", "unite": "%", "cible": "100 %", "frequence": "Trimestrielle", "sens": "À la hausse"},
    "KPI-002": {"composante": "Gestion des risques", "evaluation": "Suivi", "unite": "Nombre", "cible": "0", "frequence": "Mensuelle", "sens": "À la baisse"},
    "KPI-003": {"composante": "Incidents", "evaluation": "Suivi", "unite": "Nombre", "frequence": "Mensuelle", "sens": "À la baisse"},
    "KPI-004": {"composante": "Incidents", "evaluation": "Palier", "unite": "Jours", "cible": "≤ 15 jours (AI Act art. 73)", "frequence": "Continue", "sens": "À la baisse"},
    "KPI-005": {"composante": "Couverture des exigences", "evaluation": "Palier", "unite": "Jours", "cible": "≥ 6 mois (AI Act art. 26§6)", "frequence": "Trimestrielle", "sens": "À la hausse"},
    "KPI-006": {"composante": "Maîtrise de l'IA", "evaluation": "Suivi", "unite": "%", "cible": "100 %", "frequence": "Trimestrielle", "sens": "À la hausse"},
    "KPI-007": {"composante": "Tests adverses", "evaluation": "Score", "unite": "%", "frequence": "Trimestrielle", "sens": "À la hausse"},
    "KPI-008": {"composante": "Contrôle humain", "evaluation": "Suivi", "unite": "%", "frequence": "Mensuelle", "sens": "À la hausse"},
    "KPI-009": {"composante": "Gestion des risques", "evaluation": "Palier", "unite": "%", "frequence": "Mensuelle", "sens": "À la baisse"},
}

completer = {**SOCLE, **EVR, **MES, **ACT, **ACF, **KPI}
completer = {k: {kk: vv for kk, vv in v.items() if vv} for k, v in completer.items()}

# Relations : prescrit hérite de l'opérateur et de l'échéance du socle ; atténue = fonction de la mesure
rel = []
for sid, p in SOCLE.items():
    force = "Obligatoire" if p.get("referentiel") == "AI Act" else "Recommandée"
    props = {"force": force, "origine": "Proposition à valider"}
    if p.get("operateur"):
        props["operateur"] = p["operateur"]
    if p.get("application"):
        props["echeance"] = p["application"]
    rel.append({"relation": "prescrit", "source": sid, "proprietes": props})
FONCTION = {"MES-001": "Préventive", "MES-002": "Préventive", "MES-003": "Détective; Corrective", "MES-004": "Préventive",
            "MES-005": "Préventive", "MES-006": "Détective; Corrective", "MES-007": "Préventive", "MES-009": "Détective",
            "MES-011": "Préventive", "MES-012": "Corrective", "MES-013": "Préventive", "MES-014": "Préventive",
            "MES-015": "Corrective", "MES-016": "Détective", "MES-017": "Préventive", "MES-018": "Préventive",
            "MES-019": "Détective", "MES-021": "Détective; Corrective", "MES-022": "Préventive", "MES-023": "Préventive",
            "MES-024": "Préventive", "MES-025": "Préventive", "MES-026": "Préventive", "MES-027": "Préventive", "MES-028": "Préventive"}
for mid, f in FONCTION.items():
    rel.append({"relation": "atténue", "source": mid, "proprietes": {"fonction": L(f), "origine": "Proposition à valider"}})
PROTEGE = {"MES-001": "Intégrité; Confidentialité", "MES-002": "Intégrité", "MES-003": "Intégrité", "MES-004": "Disponibilité; Confidentialité",
           "MES-007": "Intégrité", "MES-008": "Intégrité", "MES-010": "Intégrité; Disponibilité", "MES-016": "Intégrité",
           "MES-017": "Intégrité", "MES-023": "Intégrité", "MES-025": "Confidentialité; Intégrité; Disponibilité", "MES-026": "Intégrité"}
for mid, pr in PROTEGE.items():
    rel.append({"relation": "protège", "source": mid, "proprietes": {"propriete": L(pr)}})
for eid, p in EVR.items():
    cid = [x for x in p.get("propriete_atteinte", []) if x in ("Confidentialité", "Intégrité", "Disponibilité")]
    if cid:
        rel.append({"relation": "menace", "source": eid, "proprietes": {"propriete_atteinte": cid}})
rel.append({"relation": "met en œuvre", "proprietes": {"role": "Responsable"}})  # défaut, après les exceptions ci-dessous
rel.insert(0, {"relation": "met en œuvre", "source": "ACT-004", "proprietes": {"role": "Consulté"}})
for kid, p in KPI.items():
    rel.append({"relation": "évalue", "source": kid, "proprietes": {"mode": p["evaluation"], "frequence": p["frequence"]}})

lot = {"lot": "Propriétés des nœuds existants (v2)",
       "avertissement": "Valeurs proposées à partir des descriptions : à relire, notamment priorités, rôles et fonctions.",
       "completer": completer, "relations_completer": rel}
sortie = RACINE / "ontologie" / "lots" / "proprietes_existants.json"
sortie.write_text(json.dumps(lot, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{sortie.name} : {len(completer)} nœuds, {len(rel)} règles de relations")
