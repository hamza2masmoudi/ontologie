// Généré par outils/importer.py — ne pas modifier à la main.
const ONTOLOGIE = {
 "schema": {
  "_description": "Schéma de l'ontologie sécurité de l'IA : 6 familles de nœuds avec leurs propriétés, 9 relations avec leurs propriétés. « multiple » = plusieurs valeurs séparées par « ; ». Sans « valeurs » = texte libre.",
  "version": 2,
  "familles": [
   {
    "cle": "socle",
    "label": "Socle",
    "precision": "référentiels",
    "prefixe": "SOC",
    "onglet": "Socle",
    "contenu": "Lois, normes, cadres et bonnes pratiques, découpés jusqu'à l'article ou la clause",
    "proprietes": [
     {
      "cle": "referentiel",
      "label": "référentiel",
      "valeurs": [
       "AI Act",
       "ISO/IEC 42001",
       "ISO/IEC 23894",
       "ISO/IEC 27001",
       "ISO/IEC 27090",
       "NIST AI RMF",
       "NIST AI 100-2",
       "OWASP LLM Top 10",
       "MITRE ATLAS",
       "RGPD"
      ]
     },
     {
      "cle": "section",
      "label": "section"
     },
     {
      "cle": "type",
      "label": "type",
      "valeurs": [
       "Obligation",
       "Exigence",
       "Interdiction",
       "Recommandation",
       "Bonne pratique",
       "Définition",
       "Exemption",
       "Sanction"
      ]
     },
     {
      "cle": "objet",
      "label": "objet",
      "multiple": true,
      "valeurs": [
       "Gestion des risques",
       "Gouvernance des données",
       "Documentation",
       "Journalisation",
       "Transparence",
       "Contrôle humain",
       "Exactitude",
       "Robustesse",
       "Cybersécurité",
       "Gestion de la qualité",
       "Surveillance après commercialisation",
       "Incidents",
       "Maîtrise de l'IA"
      ]
     },
     {
      "cle": "portee",
      "label": "portée",
      "valeurs": [
       "Contraignante",
       "Volontaire",
       "Certifiable"
      ]
     },
     {
      "cle": "niveau_risque",
      "label": "niveau de risque visé",
      "multiple": true,
      "valeurs": [
       "Pratique interdite",
       "Haut risque",
       "Transparence",
       "Usage général (GPAI)",
       "GPAI à risque systémique",
       "Risque minimal"
      ]
     },
     {
      "cle": "operateur",
      "label": "opérateur visé",
      "multiple": true,
      "valeurs": [
       "Fournisseur",
       "Déployeur",
       "Importateur",
       "Distributeur",
       "Mandataire",
       "Fournisseur de modèle GPAI"
      ]
     },
     {
      "cle": "application",
      "label": "application",
      "valeurs": [
       "2 févr. 2025",
       "2 août 2025",
       "2 août 2026",
       "2 août 2027"
      ]
     }
    ]
   },
   {
    "cle": "evenement",
    "label": "Événement redouté",
    "precision": "",
    "prefixe": "EVR",
    "onglet": "Événements redoutés",
    "contenu": "Ce que l'on craint pour le système d'IA, avec ses impacts",
    "proprietes": [
     {
      "cle": "categorie",
      "label": "catégorie AI Act",
      "multiple": true,
      "valeurs": [
       "Atteinte à la santé ou à la sécurité",
       "Atteinte aux droits fondamentaux",
       "Discrimination",
       "Défaut d'exactitude ou de robustesse",
       "Attaque contre la sécurité",
       "Défaut de transparence",
       "Incident grave"
      ]
     },
     {
      "cle": "technique",
      "label": "technique",
      "multiple": true,
      "valeurs": [
       "Empoisonnement des données",
       "Empoisonnement du modèle",
       "Évasion (exemples contradictoires)",
       "Injection de prompt directe",
       "Injection de prompt indirecte",
       "Jailbreak",
       "Extraction du modèle",
       "Inférence d'appartenance",
       "Inversion de modèle",
       "Compromission de la chaîne d'approvisionnement",
       "Épuisement des ressources"
      ]
     },
     {
      "cle": "tactique_atlas",
      "label": "tactique ATLAS",
      "multiple": true,
      "valeurs": [
       "Accès au modèle d'IA",
       "Adaptation de l'attaque",
       "Accès initial",
       "Exécution",
       "Persistance",
       "Élévation de privilèges",
       "Évasion des défenses",
       "Accès aux identifiants",
       "Découverte",
       "Mouvement latéral",
       "Collecte",
       "Commande et contrôle",
       "Exfiltration",
       "Impact"
      ]
     },
     {
      "cle": "phase",
      "label": "phase",
      "multiple": true,
      "valeurs": [
       "Entraînement",
       "Déploiement / inférence"
      ]
     },
     {
      "cle": "vecteur",
      "label": "vecteur",
      "multiple": true,
      "valeurs": [
       "Données d'entraînement",
       "Prompt utilisateur",
       "Contenu externe (RAG, web, fichiers)",
       "API",
       "Composant tiers",
       "Agent ou outil",
       "Accès à l'infrastructure"
      ]
     },
     {
      "cle": "connaissance",
      "label": "connaissance de l'attaquant",
      "multiple": true,
      "valeurs": [
       "Boîte blanche",
       "Boîte grise",
       "Boîte noire"
      ]
     },
     {
      "cle": "vulnerabilite",
      "label": "vulnérabilité",
      "multiple": true,
      "valeurs": [
       "Conception",
       "Données",
       "Implémentation",
       "Configuration"
      ]
     },
     {
      "cle": "propriete_atteinte",
      "label": "propriété atteinte",
      "multiple": true,
      "valeurs": [
       "Disponibilité",
       "Intégrité",
       "Confidentialité",
       "Détournement d'usage"
      ]
     },
     {
      "cle": "resultat",
      "label": "résultat non autorisé",
      "multiple": true,
      "valeurs": [
       "Fuite de données",
       "Vol du modèle",
       "Sorties manipulées",
       "Contournement des garde-fous",
       "Déni de service",
       "Action non autorisée d'un agent",
       "Désinformation"
      ]
     },
     {
      "cle": "gravite",
      "label": "gravité",
      "valeurs": [
       "1 Mineure",
       "2 Significative",
       "3 Grave",
       "4 Critique"
      ]
     },
     {
      "cle": "scenario",
      "label": "scénario"
     }
    ]
   },
   {
    "cle": "mesure",
    "label": "Mesure",
    "precision": "",
    "prefixe": "MES",
    "onglet": "Mesures",
    "contenu": "Exigences et contrôles techniques, organisationnels ou juridiques",
    "proprietes": [
     {
      "cle": "domaine",
      "label": "domaine",
      "valeurs": [
       "Sécurité des modèles",
       "Sécurité des données",
       "Sécurité des applications LLM",
       "IA agentique",
       "Chaîne d'approvisionnement",
       "Sûreté et alignement",
       "Gouvernance et conformité",
       "Identité et accès",
       "Observabilité et détection",
       "Résilience et arrêt d'urgence"
      ]
     },
     {
      "cle": "type",
      "label": "type",
      "valeurs": [
       "Technique",
       "Organisationnelle",
       "Juridique et contractuelle",
       "Documentaire"
      ]
     },
     {
      "cle": "finalite",
      "label": "finalité",
      "multiple": true,
      "valeurs": [
       "Prouver la conformité",
       "Réduire un risque cyber",
       "Garantir le contrôle humain",
       "Assurer la transparence",
       "Assurer la traçabilité",
       "Protéger les données"
      ]
     },
     {
      "cle": "etape",
      "label": "étape du cycle de vie",
      "multiple": true,
      "valeurs": [
       "Conception",
       "Données (collecte, préparation)",
       "Entraînement",
       "Évaluation et validation",
       "Déploiement",
       "Exploitation et surveillance",
       "Retrait"
      ]
     },
     {
      "cle": "echelle",
      "label": "échelle",
      "valeurs": [
       "Organisation",
       "Système d'IA",
       "Modèle",
       "Composant"
      ]
     },
     {
      "cle": "cout",
      "label": "coût et ressources",
      "valeurs": [
       "Élevé",
       "Modéré",
       "Faible"
      ]
     },
     {
      "cle": "priorite",
      "label": "priorité",
      "valeurs": [
       "P1 Critique (avant mise en production)",
       "P2 Élevée (0 à 6 mois)",
       "P3 Moyenne (6 à 12 mois)",
       "P4 Faible (selon ressources)"
      ]
     },
     {
      "cle": "maturite",
      "label": "maturité visée",
      "valeurs": [
       "Faible",
       "Moyenne",
       "Élevée"
      ]
     },
     {
      "cle": "risque_residuel",
      "label": "risque résiduel",
      "valeurs": [
       "Oui",
       "Non"
      ]
     }
    ]
   },
   {
    "cle": "acteur",
    "label": "Acteur",
    "precision": "",
    "prefixe": "ACT",
    "onglet": "Acteurs",
    "contenu": "Rôles qui portent ou appliquent les mesures",
    "proprietes": [
     {
      "cle": "type_ai_act",
      "label": "type AI Act",
      "valeurs": [
       "Fournisseur",
       "Déployeur",
       "Mandataire",
       "Importateur",
       "Distributeur",
       "Fabricant de produit",
       "Fournisseur en aval",
       "Fournisseur de modèle GPAI",
       "Personne concernée",
       "Autorité de surveillance du marché",
       "Organisme notifié",
       "Bureau de l'IA",
       "Comité européen de l'IA"
      ]
     },
     {
      "cle": "role_interne",
      "label": "rôle interne",
      "valeurs": [
       "Direction",
       "RSSI et équipe sécurité",
       "DPO",
       "Équipe data / ML",
       "Juridique et conformité",
       "Gestion des risques",
       "Superviseur humain",
       "Achats et tiers"
      ]
     },
     {
      "cle": "position",
      "label": "position",
      "valeurs": [
       "Interne",
       "Externe"
      ]
     },
     {
      "cle": "responsabilites",
      "label": "responsabilités"
     }
    ]
   },
   {
    "cle": "actif",
    "label": "Actif",
    "precision": "système IA",
    "prefixe": "ACF",
    "onglet": "Actifs",
    "contenu": "Le système d'IA et ses composants",
    "proprietes": [
     {
      "cle": "type",
      "label": "type",
      "valeurs": [
       "Données d'entraînement",
       "Données de validation et de test",
       "Données d'entrée",
       "Modèle",
       "Modèle GPAI",
       "Composant pré-entraîné",
       "Pipeline RAG",
       "Agent ou outil",
       "API",
       "Infrastructure",
       "Journaux",
       "Sorties générées"
      ]
     },
     {
      "cle": "etape",
      "label": "étape du cycle de vie",
      "multiple": true,
      "valeurs": [
       "Conception",
       "Données (collecte, préparation)",
       "Entraînement",
       "Évaluation et validation",
       "Déploiement",
       "Exploitation et surveillance",
       "Retrait"
      ]
     },
     {
      "cle": "sensibilite",
      "label": "sensibilité",
      "multiple": true,
      "valeurs": [
       "Données personnelles",
       "Confidentiel",
       "Propriété intellectuelle",
       "Public"
      ]
     },
     {
      "cle": "criticite",
      "label": "criticité",
      "valeurs": [
       "1 Faible",
       "2 Moyenne",
       "3 Élevée",
       "4 Vitale"
      ]
     },
     {
      "cle": "proprietaire",
      "label": "propriétaire",
      "reference": "acteur"
     }
    ]
   },
   {
    "cle": "pilotage",
    "label": "Pilotage",
    "precision": "KPI",
    "prefixe": "KPI",
    "onglet": "Pilotage",
    "contenu": "Indicateurs de suivi de la posture de sécurité de l'IA",
    "proprietes": [
     {
      "cle": "composante",
      "label": "composante",
      "valeurs": [
       "Couverture des exigences",
       "Gestion des risques",
       "Incidents",
       "Tests adverses",
       "Contrôle humain",
       "Qualité des données",
       "Maîtrise de l'IA",
       "Fournisseurs"
      ]
     },
     {
      "cle": "evaluation",
      "label": "évaluation",
      "valeurs": [
       "Suivi",
       "Palier",
       "Score",
       "Rapport"
      ]
     },
     {
      "cle": "unite",
      "label": "unité",
      "valeurs": [
       "%",
       "Nombre",
       "Jours",
       "Score"
      ]
     },
     {
      "cle": "cible",
      "label": "cible"
     },
     {
      "cle": "frequence",
      "label": "fréquence",
      "valeurs": [
       "Continue",
       "Mensuelle",
       "Trimestrielle",
       "Annuelle"
      ]
     },
     {
      "cle": "sens",
      "label": "sens favorable",
      "valeurs": [
       "À la hausse",
       "À la baisse"
      ]
     }
    ]
   }
  ],
  "relations": [
   {
    "nom": "prescrit",
    "de": "socle",
    "vers": "mesure",
    "inverse": "prescrite par",
    "proprietes": [
     {
      "cle": "force",
      "label": "force",
      "valeurs": [
       "Obligatoire",
       "Recommandée",
       "Facultative"
      ]
     },
     {
      "cle": "operateur",
      "label": "opérateur",
      "multiple": true,
      "valeurs": [
       "Fournisseur",
       "Déployeur",
       "Importateur",
       "Distributeur",
       "Mandataire",
       "Fournisseur de modèle GPAI"
      ]
     },
     {
      "cle": "echeance",
      "label": "échéance",
      "valeurs": [
       "2 févr. 2025",
       "2 août 2025",
       "2 août 2026",
       "2 août 2027"
      ]
     },
     {
      "cle": "origine",
      "label": "origine",
      "valeurs": [
       "Texte officiel",
       "Correspondance officielle",
       "Proposition à valider"
      ]
     }
    ]
   },
   {
    "nom": "menace",
    "de": "evenement",
    "vers": "actif",
    "inverse": "menacé par",
    "proprietes": [
     {
      "cle": "vraisemblance",
      "label": "vraisemblance",
      "valeurs": [
       "1 Minime",
       "2 Significative",
       "3 Forte",
       "4 Maximale"
      ]
     },
     {
      "cle": "impact",
      "label": "impact",
      "valeurs": [
       "1 Mineur",
       "2 Significatif",
       "3 Grave",
       "4 Critique"
      ]
     },
     {
      "cle": "propriete_atteinte",
      "label": "propriété atteinte",
      "multiple": true,
      "valeurs": [
       "Confidentialité",
       "Intégrité",
       "Disponibilité"
      ]
     }
    ]
   },
   {
    "nom": "atténue",
    "de": "mesure",
    "vers": "evenement",
    "inverse": "atténué par",
    "proprietes": [
     {
      "cle": "fonction",
      "label": "fonction",
      "multiple": true,
      "valeurs": [
       "Préventive",
       "Détective",
       "Corrective"
      ]
     },
     {
      "cle": "efficacite",
      "label": "efficacité",
      "valeurs": [
       "Forte",
       "Partielle",
       "Faible"
      ]
     },
     {
      "cle": "delai",
      "label": "délai de réaction",
      "valeurs": [
       "Immédiat",
       "Rapide",
       "Différé"
      ]
     },
     {
      "cle": "origine",
      "label": "origine",
      "valeurs": [
       "Texte officiel",
       "Correspondance officielle",
       "Proposition à valider"
      ]
     }
    ]
   },
   {
    "nom": "met en œuvre",
    "de": "acteur",
    "vers": "mesure",
    "inverse": "mise en œuvre par",
    "proprietes": [
     {
      "cle": "role",
      "label": "rôle",
      "valeurs": [
       "Responsable",
       "Approbateur",
       "Consulté",
       "Informé"
      ]
     },
     {
      "cle": "statut",
      "label": "statut",
      "valeurs": [
       "À faire",
       "En cours",
       "Réalisée",
       "Vérifiée"
      ]
     },
     {
      "cle": "echeance",
      "label": "échéance"
     }
    ]
   },
   {
    "nom": "protège",
    "de": "mesure",
    "vers": "actif",
    "inverse": "protégé par",
    "proprietes": [
     {
      "cle": "propriete",
      "label": "propriété",
      "multiple": true,
      "valeurs": [
       "Confidentialité",
       "Intégrité",
       "Disponibilité"
      ]
     },
     {
      "cle": "couverture",
      "label": "couverture",
      "valeurs": [
       "Totale",
       "Partielle"
      ]
     }
    ]
   },
   {
    "nom": "évalue",
    "de": "pilotage",
    "vers": "mesure",
    "inverse": "évaluée par",
    "proprietes": [
     {
      "cle": "mode",
      "label": "mode",
      "valeurs": [
       "Suivi",
       "Palier",
       "Score",
       "Rapport"
      ]
     },
     {
      "cle": "frequence",
      "label": "fréquence",
      "valeurs": [
       "Continue",
       "Mensuelle",
       "Trimestrielle",
       "Annuelle"
      ]
     },
     {
      "cle": "seuil",
      "label": "seuil d'alerte"
     }
    ]
   },
   {
    "nom": "définit",
    "de": "socle",
    "vers": "acteur",
    "inverse": "défini par",
    "proprietes": [
     {
      "cle": "role",
      "label": "rôle",
      "multiple": true,
      "valeurs": [
       "Fournisseur",
       "Déployeur",
       "Importateur",
       "Distributeur",
       "Mandataire",
       "Fournisseur de modèle GPAI"
      ]
     },
     {
      "cle": "obligations",
      "label": "obligations"
     }
    ]
   },
   {
    "nom": "signale",
    "de": "acteur",
    "vers": "evenement",
    "inverse": "signalé par",
    "proprietes": [
     {
      "cle": "destinataire",
      "label": "destinataire",
      "multiple": true,
      "valeurs": [
       "Autorité de surveillance du marché",
       "Fournisseur",
       "Bureau de l'IA"
      ]
     },
     {
      "cle": "delai",
      "label": "délai",
      "valeurs": [
       "≤ 2 jours",
       "≤ 10 jours",
       "≤ 15 jours"
      ]
     },
     {
      "cle": "contenu",
      "label": "contenu",
      "multiple": true,
      "valeurs": [
       "Description",
       "Impact",
       "Mesures prises",
       "Analyse post-incident"
      ]
     }
    ]
   },
   {
    "nom": "enfreint",
    "de": "evenement",
    "vers": "socle",
    "inverse": "enfreint par",
    "proprietes": [
     {
      "cle": "type",
      "label": "type",
      "valeurs": [
       "Pratique interdite",
       "Obligation d'opérateur",
       "Information inexacte"
      ]
     },
     {
      "cle": "sanction",
      "label": "sanction",
      "valeurs": [
       "35 M€ ou 7 %",
       "15 M€ ou 3 %",
       "7,5 M€ ou 1 %"
      ]
     },
     {
      "cle": "acteur",
      "label": "acteur responsable",
      "multiple": true,
      "valeurs": [
       "Fournisseur",
       "Déployeur",
       "Importateur",
       "Distributeur",
       "Mandataire",
       "Fournisseur de modèle GPAI"
      ]
     }
    ]
   }
  ]
 },
 "noeuds": [
  {
   "id": "SOC-003",
   "famille": "socle",
   "nom": "OWASP LLM01 — injection de prompt",
   "description": "Premier risque du Top 10 OWASP pour les applications LLM.",
   "source": "OWASP Top 10 for LLM Applications 2025",
   "proprietes": {
    "referentiel": "OWASP LLM Top 10",
    "section": "LLM01:2025",
    "type": "Bonne pratique",
    "objet": [
     "Cybersécurité"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-004",
   "famille": "socle",
   "nom": "OWASP LLM04 — empoisonnement des données et du modèle",
   "description": "Manipulation des données d'entraînement ou du modèle.",
   "source": "OWASP Top 10 for LLM Applications 2025",
   "proprietes": {
    "referentiel": "OWASP LLM Top 10",
    "section": "LLM04:2025",
    "type": "Bonne pratique",
    "objet": [
     "Cybersécurité",
     "Gouvernance des données"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-AIA-4",
   "famille": "socle",
   "nom": "AI Act art. 4 — Maîtrise de l'IA",
   "description": "Fournisseurs et déployeurs garantissent un niveau suffisant de maîtrise de l'IA pour leur personnel et les personnes qui utilisent le système pour leur compte.",
   "source": "Règlement (UE) 2024/1689, art. 4",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre I — Dispositions générales",
    "type": "Obligation",
    "objet": [
     "Maîtrise de l'IA"
    ],
    "portee": "Contraignante",
    "operateur": [
     "Fournisseur",
     "Déployeur"
    ],
    "application": "2 févr. 2025"
   }
  },
  {
   "id": "SOC-AIA-9",
   "famille": "socle",
   "nom": "AI Act art. 9 — Système de gestion des risques",
   "description": "Processus itératif sur tout le cycle de vie : identifier, estimer et évaluer les risques, adopter des mesures de gestion, et tester le système.",
   "source": "Règlement (UE) 2024/1689, art. 9",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 2",
    "type": "Obligation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-10.2",
   "famille": "socle",
   "nom": "AI Act art. 10§2 — Gouvernance des données",
   "description": "Pratiques de gouvernance des données d'entraînement, de validation et de test : origine et collecte, préparation, examen des biais possibles et mesures pour les détecter, prévenir et atténuer.",
   "source": "Règlement (UE) 2024/1689, art. 10, §2",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 2",
    "type": "Obligation",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-10.3",
   "famille": "socle",
   "nom": "AI Act art. 10§3 — Qualité des jeux de données",
   "description": "Jeux de données pertinents, suffisamment représentatifs et, dans la mesure du possible, exempts d'erreurs et complets au regard de la finalité.",
   "source": "Règlement (UE) 2024/1689, art. 10, §3",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 2",
    "type": "Obligation",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-11",
   "famille": "socle",
   "nom": "AI Act art. 11 — Documentation technique",
   "description": "Documentation technique établie avant la mise sur le marché, tenue à jour, avec le contenu de l'annexe IV.",
   "source": "Règlement (UE) 2024/1689, art. 11 et annexe IV",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 2",
    "type": "Obligation",
    "objet": [
     "Documentation"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-12",
   "famille": "socle",
   "nom": "AI Act art. 12 — Enregistrement des événements",
   "description": "Le système permet techniquement l'enregistrement automatique des événements (journaux) tout au long de sa durée de vie.",
   "source": "Règlement (UE) 2024/1689, art. 12",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 2",
    "type": "Obligation",
    "objet": [
     "Journalisation"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-13",
   "famille": "socle",
   "nom": "AI Act art. 13 — Transparence envers les déployeurs",
   "description": "Fonctionnement suffisamment transparent pour interpréter les sorties ; notice d'utilisation claire et complète fournie aux déployeurs.",
   "source": "Règlement (UE) 2024/1689, art. 13",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 2",
    "type": "Obligation",
    "objet": [
     "Transparence"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-14",
   "famille": "socle",
   "nom": "AI Act art. 14 — Contrôle humain",
   "description": "Le système est conçu pour être supervisé efficacement par des personnes : comprendre ses limites, rester conscient du biais d'automatisation, interpréter, ignorer ou annuler une sortie, et l'interrompre (bouton d'arrêt).",
   "source": "Règlement (UE) 2024/1689, art. 14",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 2",
    "type": "Obligation",
    "objet": [
     "Contrôle humain"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-15.1",
   "famille": "socle",
   "nom": "AI Act art. 15§1 — Exactitude, robustesse et cybersécurité",
   "description": "Niveau approprié d'exactitude, de robustesse et de cybersécurité, constant tout au long du cycle de vie.",
   "source": "Règlement (UE) 2024/1689, art. 15, §1",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 2",
    "type": "Obligation",
    "objet": [
     "Exactitude",
     "Robustesse",
     "Cybersécurité"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-15.3",
   "famille": "socle",
   "nom": "AI Act art. 15§3 — Métriques d'exactitude déclarées",
   "description": "Les niveaux d'exactitude et les métriques utilisées sont déclarés dans la notice d'utilisation.",
   "source": "Règlement (UE) 2024/1689, art. 15, §3",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 2",
    "type": "Obligation",
    "objet": [
     "Exactitude",
     "Transparence"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-15.4",
   "famille": "socle",
   "nom": "AI Act art. 15§4 — Robustesse",
   "description": "Résilience aux erreurs, défaillances et incohérences ; solutions de redondance et plans de repli ; traitement des boucles de rétroaction pour les systèmes qui continuent d'apprendre.",
   "source": "Règlement (UE) 2024/1689, art. 15, §4",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 2",
    "type": "Obligation",
    "objet": [
     "Robustesse"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-15.5",
   "famille": "socle",
   "nom": "AI Act art. 15§5 — Cybersécurité",
   "description": "Résilience aux tentatives de tiers non autorisés d'altérer l'utilisation, les sorties ou la performance ; mesures pour prévenir, détecter, réagir, résoudre et maîtriser l'empoisonnement des données ou du modèle, les exemples contradictoires, les attaques sur la confidentialité et les défauts du modèle.",
   "source": "Règlement (UE) 2024/1689, art. 15, §5",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 2",
    "type": "Obligation",
    "objet": [
     "Cybersécurité"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-17",
   "famille": "socle",
   "nom": "AI Act art. 17 — Système de gestion de la qualité",
   "description": "Le fournisseur met en place un système de gestion de la qualité documenté (politiques, procédures, instructions).",
   "source": "Règlement (UE) 2024/1689, art. 17",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 3",
    "type": "Obligation",
    "objet": [
     "Gestion de la qualité"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-26.2",
   "famille": "socle",
   "nom": "AI Act art. 26§2 — Contrôle humain confié à des personnes compétentes",
   "description": "Le déployeur confie le contrôle humain à des personnes physiques qui ont la compétence, la formation et l'autorité nécessaires.",
   "source": "Règlement (UE) 2024/1689, art. 26, §2",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 3",
    "type": "Obligation",
    "objet": [
     "Contrôle humain"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Déployeur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-26.4",
   "famille": "socle",
   "nom": "AI Act art. 26§4 — Données d'entrée",
   "description": "Dans la mesure où il les contrôle, le déployeur veille à ce que les données d'entrée soient pertinentes et suffisamment représentatives.",
   "source": "Règlement (UE) 2024/1689, art. 26, §4",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 3",
    "type": "Obligation",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Déployeur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-26.5",
   "famille": "socle",
   "nom": "AI Act art. 26§5 — Surveillance par le déployeur",
   "description": "Le déployeur surveille le fonctionnement selon la notice, informe le fournisseur, suspend l'utilisation en cas de risque et signale les incidents graves.",
   "source": "Règlement (UE) 2024/1689, art. 26, §5",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 3",
    "type": "Obligation",
    "objet": [
     "Incidents",
     "Surveillance après commercialisation"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Déployeur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-26.6",
   "famille": "socle",
   "nom": "AI Act art. 26§6 — Conservation des journaux",
   "description": "Le déployeur conserve les journaux générés automatiquement sous son contrôle pendant au moins six mois.",
   "source": "Règlement (UE) 2024/1689, art. 26, §6",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 3",
    "type": "Obligation",
    "objet": [
     "Journalisation"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Déployeur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-27",
   "famille": "socle",
   "nom": "AI Act art. 27 — Analyse d'impact sur les droits fondamentaux",
   "description": "Certains déployeurs réalisent une analyse d'impact sur les droits fondamentaux avant la première utilisation.",
   "source": "Règlement (UE) 2024/1689, art. 27",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 3",
    "type": "Obligation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Déployeur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-50.1",
   "famille": "socle",
   "nom": "AI Act art. 50§1 — Interaction avec une IA",
   "description": "Les personnes sont informées qu'elles interagissent avec un système d'IA, sauf si c'est évident.",
   "source": "Règlement (UE) 2024/1689, art. 50, §1",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre IV — Transparence",
    "type": "Obligation",
    "objet": [
     "Transparence"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Transparence"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-50.2",
   "famille": "socle",
   "nom": "AI Act art. 50§2 — Marquage des contenus synthétiques",
   "description": "Les contenus audio, image, vidéo ou texte générés sont marqués dans un format lisible par machine et détectables comme artificiels.",
   "source": "Règlement (UE) 2024/1689, art. 50, §2",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre IV — Transparence",
    "type": "Obligation",
    "objet": [
     "Transparence"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Transparence"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-50.4",
   "famille": "socle",
   "nom": "AI Act art. 50§4 — Hypertrucages",
   "description": "Les déployeurs indiquent qu'un hypertrucage (deepfake) a été généré ou manipulé artificiellement.",
   "source": "Règlement (UE) 2024/1689, art. 50, §4",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre IV — Transparence",
    "type": "Obligation",
    "objet": [
     "Transparence"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Transparence"
    ],
    "operateur": [
     "Déployeur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-55.1a",
   "famille": "socle",
   "nom": "AI Act art. 55§1 a) — Évaluation des modèles à risque systémique",
   "description": "Évaluation des modèles d'IA à usage général à risque systémique selon l'état de l'art, y compris des tests contradictoires documentés.",
   "source": "Règlement (UE) 2024/1689, art. 55, §1, a)",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre V — Modèles GPAI",
    "type": "Obligation",
    "objet": [
     "Gestion des risques",
     "Cybersécurité"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "GPAI à risque systémique"
    ],
    "operateur": [
     "Fournisseur de modèle GPAI"
    ],
    "application": "2 août 2025"
   }
  },
  {
   "id": "SOC-AIA-55.1c",
   "famille": "socle",
   "nom": "AI Act art. 55§1 c) — Incidents graves des modèles à risque systémique",
   "description": "Suivi, documentation et signalement sans retard injustifié des incidents graves et des mesures correctives.",
   "source": "Règlement (UE) 2024/1689, art. 55, §1, c)",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre V — Modèles GPAI",
    "type": "Obligation",
    "objet": [
     "Incidents"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "GPAI à risque systémique"
    ],
    "operateur": [
     "Fournisseur de modèle GPAI"
    ],
    "application": "2 août 2025"
   }
  },
  {
   "id": "SOC-AIA-55.1d",
   "famille": "socle",
   "nom": "AI Act art. 55§1 d) — Cybersécurité des modèles à risque systémique",
   "description": "Niveau adéquat de protection en cybersécurité du modèle et de son infrastructure physique.",
   "source": "Règlement (UE) 2024/1689, art. 55, §1, d)",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre V — Modèles GPAI",
    "type": "Obligation",
    "objet": [
     "Cybersécurité"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "GPAI à risque systémique"
    ],
    "operateur": [
     "Fournisseur de modèle GPAI"
    ],
    "application": "2 août 2025"
   }
  },
  {
   "id": "SOC-AIA-72",
   "famille": "socle",
   "nom": "AI Act art. 72 — Surveillance après commercialisation",
   "description": "Le fournisseur collecte et analyse les données sur la performance du système tout au long de sa durée de vie, selon un plan documenté.",
   "source": "Règlement (UE) 2024/1689, art. 72",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre IX — Surveillance",
    "type": "Obligation",
    "objet": [
     "Surveillance après commercialisation"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-73",
   "famille": "socle",
   "nom": "AI Act art. 73 — Signalement des incidents graves",
   "description": "Le fournisseur signale tout incident grave aux autorités de surveillance du marché, au plus tard 15 jours après en avoir eu connaissance (délais plus courts dans certains cas).",
   "source": "Règlement (UE) 2024/1689, art. 73",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre IX — Surveillance",
    "type": "Obligation",
    "objet": [
     "Incidents"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-ISO42001-A.2.2",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.2.2 — Politique IA",
   "description": "Disposer d'une politique documentée pour le développement ou l'utilisation des systèmes d'IA.",
   "source": "ISO/IEC 42001:2023, annexe A, A.2.2",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.2 Politiques relatives à l'IA",
    "type": "Exigence",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.2.3",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.2.3 — Alignement avec les autres politiques",
   "description": "Articuler la politique IA avec les autres politiques de l'organisation (sécurité, qualité, vie privée).",
   "source": "ISO/IEC 42001:2023, annexe A, A.2.3",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.2 Politiques relatives à l'IA",
    "type": "Exigence",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.2.4",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.2.4 — Revue de la politique IA",
   "description": "Revoir la politique IA à intervalles planifiés pour s'assurer qu'elle reste adaptée.",
   "source": "ISO/IEC 42001:2023, annexe A, A.2.4",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.2 Politiques relatives à l'IA",
    "type": "Exigence",
    "objet": [
     "Gestion de la qualité"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.3.2",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.3.2 — Rôles et responsabilités IA",
   "description": "Définir et attribuer les rôles et responsabilités liés à l'IA.",
   "source": "ISO/IEC 42001:2023, annexe A, A.3.2",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.3 Organisation interne",
    "type": "Exigence",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.3.3",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.3.3 — Signalement des préoccupations",
   "description": "Permettre de signaler des préoccupations sur le rôle de l'organisation vis-à-vis d'un système d'IA.",
   "source": "ISO/IEC 42001:2023, annexe A, A.3.3",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.3 Organisation interne",
    "type": "Exigence",
    "objet": [
     "Transparence"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.4.2",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.4.2 — Documentation des ressources",
   "description": "Identifier et documenter les ressources nécessaires à chaque étape du cycle de vie.",
   "source": "ISO/IEC 42001:2023, annexe A, A.4.2",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.4 Ressources des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Documentation"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.4.3",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.4.3 — Ressources en données",
   "description": "Documenter les données utilisées par le système d'IA.",
   "source": "ISO/IEC 42001:2023, annexe A, A.4.3",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.4 Ressources des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.4.4",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.4.4 — Ressources d'outillage",
   "description": "Documenter les outils utilisés pour le système d'IA.",
   "source": "ISO/IEC 42001:2023, annexe A, A.4.4",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.4 Ressources des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Documentation"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.4.5",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.4.5 — Ressources système et de calcul",
   "description": "Documenter les ressources système et de calcul du système d'IA.",
   "source": "ISO/IEC 42001:2023, annexe A, A.4.5",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.4 Ressources des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Documentation"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.4.6",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.4.6 — Ressources humaines",
   "description": "Documenter les compétences humaines nécessaires.",
   "source": "ISO/IEC 42001:2023, annexe A, A.4.6",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.4 Ressources des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Maîtrise de l'IA"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.5.2",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.5.2 — Processus d'évaluation d'impact",
   "description": "Établir un processus pour évaluer les conséquences potentielles des systèmes d'IA.",
   "source": "ISO/IEC 42001:2023, annexe A, A.5.2",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.5 Évaluation des impacts des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.5.3",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.5.3 — Documentation des évaluations d'impact",
   "description": "Documenter et conserver les résultats des évaluations d'impact.",
   "source": "ISO/IEC 42001:2023, annexe A, A.5.3",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.5 Évaluation des impacts des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Documentation"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.5.4",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.5.4 — Impact sur les individus et les groupes",
   "description": "Évaluer l'impact potentiel sur les personnes ou groupes de personnes.",
   "source": "ISO/IEC 42001:2023, annexe A, A.5.4",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.5 Évaluation des impacts des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.5.5",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.5.5 — Impacts sociétaux",
   "description": "Évaluer les impacts potentiels sur la société.",
   "source": "ISO/IEC 42001:2023, annexe A, A.5.5",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.5 Évaluation des impacts des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.6.1.2",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.6.1.2 — Objectifs de développement responsable",
   "description": "Définir des objectifs pour un développement responsable des systèmes d'IA.",
   "source": "ISO/IEC 42001:2023, annexe A, A.6.1.2",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.6 Cycle de vie des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.6.1.3",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.6.1.3 — Processus de conception et de développement responsables",
   "description": "Définir les processus de conception et de développement responsables.",
   "source": "ISO/IEC 42001:2023, annexe A, A.6.1.3",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.6 Cycle de vie des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gestion de la qualité"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.6.2.2",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.6.2.2 — Exigences et spécification",
   "description": "Spécifier et documenter les exigences des nouveaux systèmes d'IA ou de leurs évolutions.",
   "source": "ISO/IEC 42001:2023, annexe A, A.6.2.2",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.6 Cycle de vie des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Documentation"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.6.2.3",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.6.2.3 — Documentation de conception et de développement",
   "description": "Documenter la conception et le développement du système d'IA.",
   "source": "ISO/IEC 42001:2023, annexe A, A.6.2.3",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.6 Cycle de vie des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Documentation"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.6.2.4",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.6.2.4 — Vérification et validation",
   "description": "Définir et documenter les mesures de vérification et de validation.",
   "source": "ISO/IEC 42001:2023, annexe A, A.6.2.4",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.6 Cycle de vie des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Exactitude",
     "Robustesse"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.6.2.5",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.6.2.5 — Déploiement",
   "description": "Documenter un plan de déploiement et vérifier les exigences avant la mise en service.",
   "source": "ISO/IEC 42001:2023, annexe A, A.6.2.5",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.6 Cycle de vie des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gestion de la qualité"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.6.2.6",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.6.2.6 — Exploitation et surveillance",
   "description": "Définir les éléments nécessaires à l'exploitation et à la surveillance continue du système.",
   "source": "ISO/IEC 42001:2023, annexe A, A.6.2.6",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.6 Cycle de vie des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Surveillance après commercialisation"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.6.2.7",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.6.2.7 — Documentation technique",
   "description": "Fournir la documentation technique aux parties concernées.",
   "source": "ISO/IEC 42001:2023, annexe A, A.6.2.7",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.6 Cycle de vie des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Documentation"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.6.2.8",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.6.2.8 — Journaux d'événements",
   "description": "Déterminer à quelles étapes enregistrer des journaux d'événements et les activer.",
   "source": "ISO/IEC 42001:2023, annexe A, A.6.2.8",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.6 Cycle de vie des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Journalisation"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.7.2",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.7.2 — Données pour le développement",
   "description": "Définir et documenter la gestion des données pour le développement et l'amélioration.",
   "source": "ISO/IEC 42001:2023, annexe A, A.7.2",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.7 Données des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.7.3",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.7.3 — Acquisition des données",
   "description": "Documenter l'acquisition et la sélection des données.",
   "source": "ISO/IEC 42001:2023, annexe A, A.7.3",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.7 Données des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.7.4",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.7.4 — Qualité des données",
   "description": "Définir et vérifier les exigences de qualité des données.",
   "source": "ISO/IEC 42001:2023, annexe A, A.7.4",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.7 Données des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.7.5",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.7.5 — Provenance des données",
   "description": "Enregistrer la provenance des données sur tout le cycle de vie.",
   "source": "ISO/IEC 42001:2023, annexe A, A.7.5",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.7 Données des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.7.6",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.7.6 — Préparation des données",
   "description": "Définir et documenter les critères et méthodes de préparation des données.",
   "source": "ISO/IEC 42001:2023, annexe A, A.7.6",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.7 Données des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.8.2",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.8.2 — Documentation et information des utilisateurs",
   "description": "Fournir aux utilisateurs les informations nécessaires sur le système d'IA.",
   "source": "ISO/IEC 42001:2023, annexe A, A.8.2",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.8 Information des parties intéressées",
    "type": "Exigence",
    "objet": [
     "Transparence"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.8.3",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.8.3 — Signalement externe",
   "description": "Permettre aux parties intéressées de signaler des effets négatifs du système.",
   "source": "ISO/IEC 42001:2023, annexe A, A.8.3",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.8 Information des parties intéressées",
    "type": "Exigence",
    "objet": [
     "Transparence",
     "Incidents"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.8.4",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.8.4 — Communication des incidents",
   "description": "Définir comment communiquer les incidents aux utilisateurs du système.",
   "source": "ISO/IEC 42001:2023, annexe A, A.8.4",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.8 Information des parties intéressées",
    "type": "Exigence",
    "objet": [
     "Incidents"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.8.5",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.8.5 — Information des parties intéressées",
   "description": "Déterminer et documenter les informations à communiquer aux parties intéressées.",
   "source": "ISO/IEC 42001:2023, annexe A, A.8.5",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.8 Information des parties intéressées",
    "type": "Exigence",
    "objet": [
     "Transparence"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.9.2",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.9.2 — Processus d'utilisation responsable",
   "description": "Définir les processus pour une utilisation responsable des systèmes d'IA.",
   "source": "ISO/IEC 42001:2023, annexe A, A.9.2",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.9 Utilisation des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Contrôle humain"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.9.3",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.9.3 — Objectifs d'utilisation responsable",
   "description": "Identifier et documenter les objectifs qui guident l'utilisation responsable.",
   "source": "ISO/IEC 42001:2023, annexe A, A.9.3",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.9 Utilisation des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.9.4",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.9.4 — Usage prévu",
   "description": "S'assurer que le système est utilisé conformément à son usage prévu et à sa documentation.",
   "source": "ISO/IEC 42001:2023, annexe A, A.9.4",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.9 Utilisation des systèmes d'IA",
    "type": "Exigence",
    "objet": [
     "Contrôle humain"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.10.2",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.10.2 — Répartition des responsabilités",
   "description": "Répartir les responsabilités entre l'organisation, ses partenaires, fournisseurs et clients.",
   "source": "ISO/IEC 42001:2023, annexe A, A.10.2",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.10 Relations avec les tiers et les clients",
    "type": "Exigence",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.10.3",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.10.3 — Fournisseurs",
   "description": "S'assurer que les services, produits et matériels des fournisseurs sont conformes à l'approche responsable.",
   "source": "ISO/IEC 42001:2023, annexe A, A.10.3",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.10 Relations avec les tiers et les clients",
    "type": "Exigence",
    "objet": [
     "Gestion des risques",
     "Cybersécurité"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-ISO42001-A.10.4",
   "famille": "socle",
   "nom": "ISO/IEC 42001 A.10.4 — Clients",
   "description": "Tenir compte des attentes et besoins des clients dans l'approche responsable.",
   "source": "ISO/IEC 42001:2023, annexe A, A.10.4",
   "proprietes": {
    "referentiel": "ISO/IEC 42001",
    "section": "A.10 Relations avec les tiers et les clients",
    "type": "Exigence",
    "objet": [
     "Transparence"
    ],
    "portee": "Certifiable"
   }
  },
  {
   "id": "SOC-NIST-GV-1.1",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 1.1 — Exigences légales et réglementaires comprises",
   "description": "Legal and regulatory requirements involving AI are understood, managed, and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 1.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 1 — Politiques et processus",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-1.2",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 1.2 — IA de confiance intégrée aux politiques",
   "description": "The characteristics of trustworthy AI are integrated into organizational policies, processes, procedures, and practices.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 1.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 1 — Politiques et processus",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-1.3",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 1.3 — Niveau de gestion des risques adapté à la tolérance au risque",
   "description": "Processes, procedures, and practices are in place to determine the needed level of risk management activities based on the organization’s risk tolerance.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 1.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 1 — Politiques et processus",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-1.4",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 1.4 — Processus de gestion des risques transparent",
   "description": "The risk management process and its outcomes are established through transparent policies, procedures, and other controls based on organizational risk priorities.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 1.4",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 1 — Politiques et processus",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques",
     "Gestion de la qualité"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-1.5",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 1.5 — Surveillance et revue périodique de la gestion des risques",
   "description": "Ongoing monitoring and periodic review of the risk management process and its outcomes are planned and organizational roles and responsibilities clearly defined, including determining the frequency of periodic review.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 1.5",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 1 — Politiques et processus",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-1.6",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 1.6 — Inventaire des systèmes d'IA",
   "description": "Mechanisms are in place to inventory AI systems and are resourced according to organizational risk priorities.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 1.6",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 1 — Politiques et processus",
    "type": "Recommandation",
    "objet": [
     "Documentation"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-1.7",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 1.7 — Mise hors service sûre des systèmes d'IA",
   "description": "Processes and procedures are in place for decommissioning and phasing out AI systems safely and in a manner that does not increase risks or decrease the organization’s trustworthiness.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 1.7",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 1 — Politiques et processus",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-2.1",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 2.1 — Rôles, responsabilités et lignes de communication",
   "description": "Roles and responsibilities and lines of communication related to mapping, measuring, and managing AI risks are documented and are clear to individuals and teams throughout the organization.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 2.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 2 — Responsabilités",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-2.2",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 2.2 — Formation à la gestion des risques IA",
   "description": "The organization’s personnel and partners receive AI risk management training to enable them to perform their duties and responsibilities consistent with related policies, procedures, and agreements.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 2.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 2 — Responsabilités",
    "type": "Recommandation",
    "objet": [
     "Maîtrise de l'IA"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-2.3",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 2.3 — Responsabilité de la direction",
   "description": "Executive leadership of the organization takes responsibility for decisions about risks associated with AI system development and deployment.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 2.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 2 — Responsabilités",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-3.1",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 3.1 — Diversité des équipes de décision",
   "description": "Decision-making related to mapping, measuring, and managing AI risks throughout the lifecycle is informed by a diverse team (e.g., diversity of demographics, disciplines, experience, expertise, and backgrounds).",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 3.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 3 — Diversité et inclusion",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-3.2",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 3.2 — Rôles de la supervision humaine définis",
   "description": "Policies and procedures are in place to define and differentiate roles and responsibilities for human-AI configurations and oversight of AI systems.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 3.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 3 — Diversité et inclusion",
    "type": "Recommandation",
    "objet": [
     "Contrôle humain"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-4.1",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 4.1 — Culture de la pensée critique et de la sûreté",
   "description": "Organizational policies and practices are in place to foster a critical thinking and safety-first mindset in the design, development, deployment, and uses of AI systems to minimize potential negative impacts.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 4.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 4 — Culture du risque",
    "type": "Recommandation",
    "objet": [
     "Maîtrise de l'IA"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-4.2",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 4.2 — Documentation et communication des risques et impacts",
   "description": "Organizational teams document the risks and potential impacts of the AI technology they design, develop, deploy, evaluate, and use, and they communicate about the impacts more broadly.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 4.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 4 — Culture du risque",
    "type": "Recommandation",
    "objet": [
     "Documentation"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-4.3",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 4.3 — Tests, détection des incidents et partage d'informations",
   "description": "Organizational practices are in place to enable AI testing, identification of incidents, and information sharing.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 4.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 4 — Culture du risque",
    "type": "Recommandation",
    "objet": [
     "Incidents",
     "Robustesse"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-5.1",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 5.1 — Recueil des retours externes",
   "description": "Organizational policies and practices are in place to collect, consider, prioritize, and integrate feedback from those external to the team that developed or deployed the AI system regarding the potential individual and societal impacts related to AI risks.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 5.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 5 — Parties prenantes",
    "type": "Recommandation",
    "objet": [
     "Transparence"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-5.2",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 5.2 — Intégration des retours des parties prenantes",
   "description": "Mechanisms are established to enable the team that developed or deployed AI systems to regularly incorporate adjudicated feedback from relevant AI actors into system design and implementation.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 5.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 5 — Parties prenantes",
    "type": "Recommandation",
    "objet": [
     "Transparence"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-6.1",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 6.1 — Politiques sur les risques des tiers",
   "description": "Policies and procedures are in place that address AI risks associated with third-party entities, including risks of infringement of a third-party’s intellectual property or other rights.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 6.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 6 — Tiers et chaîne d'approvisionnement",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques",
     "Cybersécurité"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-GV-6.2",
   "famille": "socle",
   "nom": "NIST AI RMF GOVERN 6.2 — Plans de contingence pour les défaillances des tiers",
   "description": "Contingency processes are in place to handle failures or incidents in third-party data or AI systems deemed to be high-risk.",
   "source": "NIST AI 100-1 (AI RMF 1.0), GOVERN 6.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "GOVERN 6 — Tiers et chaîne d'approvisionnement",
    "type": "Recommandation",
    "objet": [
     "Robustesse"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-1.1",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 1.1 — Usage prévu et contexte documentés",
   "description": "Intended purposes, potentially beneficial uses, contextspecific laws, norms and expectations, and prospective settings in which the AI system will be deployed are understood and documented. Considerations include: the specific set or types of users along with their expectations; potential positive and negative impacts of system uses to individuals, communities, organizations, society, and the planet; assumptions and related limitations about AI system purposes, uses, and risks across the development or product AI lifecycle; and related TEVV and system metrics.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 1.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 1 — Contexte",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-1.2",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 1.2 — Équipes interdisciplinaires",
   "description": "Interdisciplinary AI actors, competencies, skills, and capacities for establishing context reflect demographic diversity and broad domain and user experience expertise, and their participation is documented. Opportunities for interdisciplinary collaboration are prioritized.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 1.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 1 — Contexte",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-1.3",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 1.3 — Mission et objectifs de l'organisation",
   "description": "The organization’s mission and relevant goals for AI technology are understood and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 1.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 1 — Contexte",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-1.4",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 1.4 — Valeur métier et contexte d'usage définis",
   "description": "The business value or context of business use has been clearly defined or – in the case of assessing existing AI systems – re-evaluated.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 1.4",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 1 — Contexte",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-1.5",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 1.5 — Tolérance au risque déterminée",
   "description": "Organizational risk tolerances are determined and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 1.5",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 1 — Contexte",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-1.6",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 1.6 — Exigences du système recueillies",
   "description": "System requirements (e.g., “the system shall respect the privacy of its users”) are elicited from and understood by relevant AI actors. Design decisions take socio-technical implications into account to address AI risks.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 1.6",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 1 — Contexte",
    "type": "Recommandation",
    "objet": [
     "Documentation"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-2.1",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 2.1 — Tâches et méthodes du système définies",
   "description": "The specific tasks and methods used to implement the tasks that the AI system will support are defined (e.g., classifiers, generative models, recommenders).",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 2.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 2 — Catégorisation du système",
    "type": "Recommandation",
    "objet": [
     "Documentation"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-2.2",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 2.2 — Limites de connaissance et supervision humaine documentées",
   "description": "Information about the AI system’s knowledge limits and how system output may be utilized and overseen by humans is documented. Documentation provides sufficient information to assist relevant AI actors when making decisions and taking subsequent actions.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 2.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 2 — Catégorisation du système",
    "type": "Recommandation",
    "objet": [
     "Transparence",
     "Contrôle humain"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-2.3",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 2.3 — Intégrité scientifique et TEVV",
   "description": "Scientific integrity and TEVV considerations are identified and documented, including those related to experimental design, data collection and selection (e.g., availability, representativeness, suitability), system trustworthiness, and construct validation.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 2.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 2 — Catégorisation du système",
    "type": "Recommandation",
    "objet": [
     "Exactitude",
     "Gouvernance des données"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-3.1",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 3.1 — Bénéfices potentiels examinés",
   "description": "Potential benefits of intended AI system functionality and performance are examined and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 3.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 3 — Capacités, bénéfices et coûts",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-3.2",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 3.2 — Coûts potentiels, y compris des erreurs, examinés",
   "description": "Potential costs, including non-monetary costs, which result from expected or realized AI errors or system functionality and trustworthiness – as connected to organizational risk tolerance – are examined and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 3.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 3 — Capacités, bénéfices et coûts",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-3.3",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 3.3 — Périmètre d'application défini",
   "description": "Targeted application scope is specified and documented based on the system’s capability, established context, and AI system categorization.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 3.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 3 — Capacités, bénéfices et coûts",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-3.4",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 3.4 — Compétences des opérateurs définies",
   "description": "Processes for operator and practitioner proficiency with AI system performance and trustworthiness – and relevant technical standards and certifications – are defined, assessed, and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 3.4",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 3 — Capacités, bénéfices et coûts",
    "type": "Recommandation",
    "objet": [
     "Maîtrise de l'IA",
     "Contrôle humain"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-3.5",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 3.5 — Processus de supervision humaine définis",
   "description": "Processes for human oversight are defined, assessed, and documented in accordance with organizational policies from the GOVERN function.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 3.5",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 3 — Capacités, bénéfices et coûts",
    "type": "Recommandation",
    "objet": [
     "Contrôle humain"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-4.1",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 4.1 — Risques juridiques et de propriété intellectuelle des composants tiers",
   "description": "Approaches for mapping AI technology and legal risks of its components – including the use of third-party data or software – are in place, followed, and documented, as are risks of infringement of a third party’s intellectual property or other rights.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 4.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 4 — Risques des composants tiers",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-4.2",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 4.2 — Contrôles internes des composants tiers",
   "description": "Internal risk controls for components of the AI system, including third-party AI technologies, are identified and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 4.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 4 — Risques des composants tiers",
    "type": "Recommandation",
    "objet": [
     "Cybersécurité"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-5.1",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 5.1 — Probabilité et ampleur des impacts",
   "description": "Likelihood and magnitude of each identified impact (both potentially beneficial and harmful) based on expected use, past uses of AI systems in similar contexts, public incident reports, feedback from those external to the team that developed or deployed the AI system, or other data are identified and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 5.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 5 — Impacts",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MP-5.2",
   "famille": "socle",
   "nom": "NIST AI RMF MAP 5.2 — Dialogue régulier avec les acteurs concernés",
   "description": "Practices and personnel for supporting regular engagement with relevant AI actors and integrating feedback about positive, negative, and unanticipated impacts are in place and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MAP 5.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MAP 5 — Impacts",
    "type": "Recommandation",
    "objet": [
     "Transparence"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-1.1",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 1.1 — Méthodes et métriques de mesure des risques",
   "description": "Approaches and metrics for measurement of AI risks enumerated during the MAP function are selected for implementation starting with the most significant AI risks. The risks or trustworthiness characteristics that will not – or cannot – be measured are properly documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 1.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 1 — Méthodes et métriques",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques",
     "Exactitude"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-1.2",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 1.2 — Pertinence des métriques réévaluée",
   "description": "Appropriateness of AI metrics and effectiveness of existing controls are regularly assessed and updated, including reports of errors and potential impacts on affected communities.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 1.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 1 — Méthodes et métriques",
    "type": "Recommandation",
    "objet": [
     "Gestion de la qualité"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-1.3",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 1.3 — Évaluations internes ou indépendantes",
   "description": "Internal experts who did not serve as front-line developers for the system and/or independent assessors are involved in regular assessments and updates. Domain experts, users, AI actors external to the team that developed or deployed the AI system, and affected communities are consulted in support of assessments as necessary per organizational risk tolerance.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 1.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 1 — Méthodes et métriques",
    "type": "Recommandation",
    "objet": [
     "Exactitude",
     "Robustesse"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.1",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.1 — Tests et métriques TEVV documentés",
   "description": "Test sets, metrics, and details about the tools used during TEVV are documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Documentation"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.2",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.2 — Évaluations impliquant des personnes",
   "description": "Evaluations involving human subjects meet applicable requirements (including human subject protection) and are representative of the relevant population.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Exactitude"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.3",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.3 — Performance démontrée en conditions représentatives",
   "description": "AI system performance or assurance criteria are measured qualitatively or quantitatively and demonstrated for conditions similar to deployment setting(s). Measures are documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Exactitude"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.4",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.4 — Fonctionnement surveillé en production",
   "description": "The functionality and behavior of the AI system and its components – as identified in the MAP function – are monitored when in production.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.4",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Surveillance après commercialisation"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.5",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.5 — Validité et fiabilité démontrées",
   "description": "The AI system to be deployed is demonstrated to be valid and reliable. Limitations of the generalizability beyond the conditions under which the technology was developed are documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.5",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Exactitude",
     "Robustesse"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.6",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.6 — Sûreté évaluée régulièrement",
   "description": "The AI system is evaluated regularly for safety risks – as identified in the MAP function. The AI system to be deployed is demonstrated to be safe, its residual negative risk does not exceed the risk tolerance, and it can fail safely, particularly if made to operate beyond its knowledge limits. Safety metrics reflect system reliability and robustness, real-time monitoring, and response times for AI system failures.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.6",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Robustesse"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.7",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.7 — Sécurité et résilience évaluées",
   "description": "AI system security and resilience – as identified in the MAP function – are evaluated and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.7",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Cybersécurité",
     "Robustesse"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.8",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.8 — Transparence et redevabilité examinées",
   "description": "Risks associated with transparency and accountability – as identified in the MAP function – are examined and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.8",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Transparence"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.9",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.9 — Modèle expliqué et sorties interprétées",
   "description": "The AI model is explained, validated, and documented, and AI system output is interpreted within its context – as identified in the MAP function – to inform responsible use and governance.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.9",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Transparence"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.10",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.10 — Risques pour la vie privée examinés",
   "description": "Privacy risk of the AI system – as identified in the MAP function – is examined and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.10",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.11",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.11 — Équité et biais évalués",
   "description": "Fairness and bias – as identified in the MAP function – are evaluated and results are documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.11",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.12",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.12 — Impact environnemental et durabilité évalués",
   "description": "Environmental impact and sustainability of AI model training and management activities – as identified in the MAP function – are assessed and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.12",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-2.13",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 2.13 — Efficacité des métriques TEVV évaluée",
   "description": "Effectiveness of the employed TEVV metrics and processes in the MEASURE function are evaluated and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 2.13",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 2 — Caractéristiques de confiance",
    "type": "Recommandation",
    "objet": [
     "Gestion de la qualité"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-3.1",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 3.1 — Suivi des risques émergents",
   "description": "Approaches, personnel, and documentation are in place to regularly identify and track existing, unanticipated, and emergent AI risks based on factors such as intended and actual performance in deployed contexts.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 3.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 3 — Suivi des risques",
    "type": "Recommandation",
    "objet": [
     "Surveillance après commercialisation"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-3.2",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 3.2 — Suivi des risques difficiles à mesurer",
   "description": "Risk tracking approaches are considered for settings where AI risks are difficult to assess using currently available measurement techniques or where metrics are not yet available.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 3.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 3 — Suivi des risques",
    "type": "Recommandation",
    "objet": [
     "Surveillance après commercialisation"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-3.3",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 3.3 — Retours des utilisateurs finaux",
   "description": "Feedback processes for end users and impacted communities to report problems and appeal system outcomes are established and integrated into AI system evaluation metrics.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 3.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 3 — Suivi des risques",
    "type": "Recommandation",
    "objet": [
     "Transparence",
     "Incidents"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-4.1",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 4.1 — Mesure adaptée au contexte de déploiement",
   "description": "Measurement approaches for identifying AI risks are connected to deployment context(s) and informed through consultation with domain experts and other end users. Approaches are documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 4.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 4 — Efficacité de la mesure",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-4.2",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 4.2 — Résultats validés par des experts du domaine",
   "description": "Measurement results regarding AI system trustworthiness in deployment context(s) and across the AI lifecycle are informed by input from domain experts and relevant AI actors to validate whether the system is performing consistently as intended. Results are documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 4.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 4 — Efficacité de la mesure",
    "type": "Recommandation",
    "objet": [
     "Exactitude"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MS-4.3",
   "famille": "socle",
   "nom": "NIST AI RMF MEASURE 4.3 — Gains et pertes de performance suivis",
   "description": "Measurable performance improvements or declines based on consultations with relevant AI actors, including affected communities, and field data about contextrelevant risks and trustworthiness characteristics are identified and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MEASURE 4.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MEASURE 4 — Efficacité de la mesure",
    "type": "Recommandation",
    "objet": [
     "Surveillance après commercialisation"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-1.1",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 1.1 — Décision : le système atteint-il ses objectifs",
   "description": "A determination is made as to whether the AI system achieves its intended purposes and stated objectives and whether its development or deployment should proceed.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 1.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 1 — Priorisation et réponse",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-1.2",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 1.2 — Traitement des risques priorisé",
   "description": "Treatment of documented AI risks is prioritized based on impact, likelihood, and available resources or methods.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 1.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 1 — Priorisation et réponse",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-1.3",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 1.3 — Réponses aux risques élevés planifiées",
   "description": "Responses to the AI risks deemed high priority, as identified by the MAP function, are developed, planned, and documented. Risk response options can include mitigating, transferring, avoiding, or accepting.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 1.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 1 — Priorisation et réponse",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-1.4",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 1.4 — Risques résiduels documentés",
   "description": "Negative residual risks (defined as the sum of all unmitigated risks) to both downstream acquirers of AI systems and end users are documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 1.4",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 1 — Priorisation et réponse",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques",
     "Documentation"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-2.1",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 2.1 — Ressources et alternatives non IA prises en compte",
   "description": "Resources required to manage AI risks are taken into account – along with viable non-AI alternative systems, approaches, or methods – to reduce the magnitude or likelihood of potential impacts.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 2.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 2 — Maximiser les bénéfices",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-2.2",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 2.2 — Valeur des systèmes déployés maintenue",
   "description": "Mechanisms are in place and applied to sustain the value of deployed AI systems.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 2.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 2 — Maximiser les bénéfices",
    "type": "Recommandation",
    "objet": [
     "Surveillance après commercialisation"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-2.3",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 2.3 — Réponse aux risques inconnus",
   "description": "Procedures are followed to respond to and recover from a previously unknown risk when it is identified.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 2.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 2 — Maximiser les bénéfices",
    "type": "Recommandation",
    "objet": [
     "Incidents"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-2.4",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 2.4 — Désactivation ou remplacement possibles",
   "description": "Mechanisms are in place and applied, and responsibilities are assigned and understood, to supersede, disengage, or deactivate AI systems that demonstrate performance or outcomes inconsistent with intended use.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 2.4",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 2 — Maximiser les bénéfices",
    "type": "Recommandation",
    "objet": [
     "Contrôle humain",
     "Robustesse"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-3.1",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 3.1 — Risques des ressources tierces surveillés",
   "description": "AI risks and benefits from third-party resources are regularly monitored, and risk controls are applied and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 3.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 3 — Risques des tiers",
    "type": "Recommandation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-3.2",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 3.2 — Modèles pré-entraînés surveillés",
   "description": "Pre-trained models which are used for development are monitored as part of AI system regular monitoring and maintenance.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 3.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 3 — Risques des tiers",
    "type": "Recommandation",
    "objet": [
     "Cybersécurité"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-4.1",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 4.1 — Plans de surveillance après déploiement",
   "description": "Post-deployment AI system monitoring plans are implemented, including mechanisms for capturing and evaluating input from users and other relevant AI actors, appeal and override, decommissioning, incident response, recovery, and change management.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 4.1",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 4 — Traitement et communication",
    "type": "Recommandation",
    "objet": [
     "Surveillance après commercialisation"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-4.2",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 4.2 — Amélioration continue intégrée",
   "description": "Measurable activities for continual improvements are integrated into AI system updates and include regular engagement with interested parties, including relevant AI actors.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 4.2",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 4 — Traitement et communication",
    "type": "Recommandation",
    "objet": [
     "Gestion de la qualité"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-NIST-MG-4.3",
   "famille": "socle",
   "nom": "NIST AI RMF MANAGE 4.3 — Incidents et erreurs communiqués",
   "description": "Incidents and errors are communicated to relevant AI actors, including affected communities. Processes for tracking, responding to, and recovering from incidents and errors are followed and documented.",
   "source": "NIST AI 100-1 (AI RMF 1.0), MANAGE 4.3",
   "proprietes": {
    "referentiel": "NIST AI RMF",
    "section": "MANAGE 4 — Traitement et communication",
    "type": "Recommandation",
    "objet": [
     "Incidents"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-ISO27090",
   "famille": "socle",
   "nom": "ISO/IEC 27090 — Menaces et défaillances de sécurité des systèmes d'IA",
   "description": "Lignes directrices pour traiter les menaces de sécurité et les défaillances propres aux systèmes d'IA. Contenu détaillé à intégrer.",
   "source": "ISO/IEC 27090",
   "proprietes": {
    "referentiel": "ISO/IEC 27090",
    "type": "Recommandation",
    "objet": [
     "Cybersécurité"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-AIA-6.2",
   "famille": "socle",
   "nom": "AI Act art. 6§2 — Systèmes à haut risque de l'annexe III",
   "description": "Les systèmes d'IA listés à l'annexe III sont considérés à haut risque, sauf s'ils ne présentent pas de risque important pour la santé, la sécurité ou les droits fondamentaux.",
   "source": "Règlement (UE) 2024/1689, art. 6, §2",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 1 — Classification",
    "type": "Obligation",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur",
     "Déployeur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-ANX3-4",
   "famille": "socle",
   "nom": "AI Act annexe III point 4 — Emploi et gestion des travailleurs",
   "description": "Haut risque : recrutement et sélection (annonces ciblées, tri et filtrage des candidatures, évaluation des candidats), décisions sur la relation de travail, promotion, licenciement, répartition des tâches, suivi et évaluation des travailleurs.",
   "source": "Règlement (UE) 2024/1689, annexe III, point 4",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Annexe III",
    "type": "Définition",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur",
     "Déployeur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-ANX3-5b",
   "famille": "socle",
   "nom": "AI Act annexe III point 5 b) — Évaluation de la solvabilité",
   "description": "Haut risque : évaluer la solvabilité ou établir la note de crédit de personnes physiques, sauf pour détecter la fraude financière.",
   "source": "Règlement (UE) 2024/1689, annexe III, point 5 b)",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Annexe III",
    "type": "Définition",
    "objet": [
     "Gestion des risques"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Fournisseur",
     "Déployeur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-25",
   "famille": "socle",
   "nom": "AI Act art. 25 — Responsabilités le long de la chaîne de valeur",
   "description": "Un déployeur, distributeur ou importateur devient fournisseur d'un système à haut risque s'il y appose son nom ou sa marque, s'il le modifie substantiellement ou s'il en change la destination pour le rendre à haut risque.",
   "source": "Règlement (UE) 2024/1689, art. 25",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 3",
    "type": "Obligation",
    "objet": [
     "Gestion des risques",
     "Documentation"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Déployeur",
     "Distributeur",
     "Importateur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-26.7",
   "famille": "socle",
   "nom": "AI Act art. 26§7 — Information des travailleurs",
   "description": "Avant de mettre en service un système à haut risque sur le lieu de travail, le déployeur employeur informe les représentants des travailleurs et les travailleurs concernés.",
   "source": "Règlement (UE) 2024/1689, art. 26, §7",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre III, section 3",
    "type": "Obligation",
    "objet": [
     "Transparence"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Déployeur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-AIA-86",
   "famille": "socle",
   "nom": "AI Act art. 86 — Droit à l'explication des décisions individuelles",
   "description": "Une personne affectée par une décision fondée sur un système à haut risque de l'annexe III peut obtenir du déployeur des explications claires sur le rôle du système et les principaux éléments de la décision.",
   "source": "Règlement (UE) 2024/1689, art. 86",
   "proprietes": {
    "referentiel": "AI Act",
    "section": "Chapitre IX — Voies de recours",
    "type": "Obligation",
    "objet": [
     "Transparence",
     "Contrôle humain"
    ],
    "portee": "Contraignante",
    "niveau_risque": [
     "Haut risque"
    ],
    "operateur": [
     "Déployeur"
    ],
    "application": "2 août 2026"
   }
  },
  {
   "id": "SOC-RGPD-5",
   "famille": "socle",
   "nom": "RGPD art. 5 — Principes (minimisation, limitation des finalités)",
   "description": "Données traitées de façon licite et transparente, pour des finalités déterminées, adéquates et limitées au nécessaire, exactes, conservées pour une durée limitée et sécurisées.",
   "source": "Règlement (UE) 2016/679, art. 5",
   "proprietes": {
    "referentiel": "RGPD",
    "section": "Chapitre II — Principes",
    "type": "Obligation",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Contraignante"
   }
  },
  {
   "id": "SOC-RGPD-6",
   "famille": "socle",
   "nom": "RGPD art. 6 — Licéité du traitement",
   "description": "Tout traitement de données personnelles repose sur une base légale : consentement, contrat, obligation légale, intérêts vitaux, mission d'intérêt public ou intérêt légitime.",
   "source": "Règlement (UE) 2016/679, art. 6",
   "proprietes": {
    "referentiel": "RGPD",
    "section": "Chapitre II — Principes",
    "type": "Obligation",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Contraignante"
   }
  },
  {
   "id": "SOC-RGPD-9",
   "famille": "socle",
   "nom": "RGPD art. 9 — Catégories particulières de données",
   "description": "Le traitement des données sensibles (santé, origine, opinions, appartenance syndicale, biométrie…) est interdit sauf exceptions limitativement prévues.",
   "source": "Règlement (UE) 2016/679, art. 9",
   "proprietes": {
    "referentiel": "RGPD",
    "section": "Chapitre II — Principes",
    "type": "Interdiction",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Contraignante"
   }
  },
  {
   "id": "SOC-RGPD-13-14",
   "famille": "socle",
   "nom": "RGPD art. 13 et 14 — Information des personnes",
   "description": "Les personnes sont informées de la finalité, de la base légale, des destinataires, des transferts, de la durée de conservation et de l'existence d'une décision automatisée.",
   "source": "Règlement (UE) 2016/679, art. 13 et 14",
   "proprietes": {
    "referentiel": "RGPD",
    "section": "Chapitre III — Droits de la personne",
    "type": "Obligation",
    "objet": [
     "Transparence"
    ],
    "portee": "Contraignante"
   }
  },
  {
   "id": "SOC-RGPD-22",
   "famille": "socle",
   "nom": "RGPD art. 22 — Décision individuelle automatisée",
   "description": "Une personne a le droit de ne pas faire l'objet d'une décision fondée exclusivement sur un traitement automatisé, y compris le profilage, produisant des effets juridiques ou l'affectant de manière significative.",
   "source": "Règlement (UE) 2016/679, art. 22",
   "proprietes": {
    "referentiel": "RGPD",
    "section": "Chapitre III — Droits de la personne",
    "type": "Obligation",
    "objet": [
     "Contrôle humain",
     "Transparence"
    ],
    "portee": "Contraignante"
   }
  },
  {
   "id": "SOC-RGPD-28",
   "famille": "socle",
   "nom": "RGPD art. 28 — Sous-traitant",
   "description": "Le responsable de traitement ne recourt qu'à des sous-traitants présentant des garanties suffisantes, liés par un contrat qui encadre le traitement.",
   "source": "Règlement (UE) 2016/679, art. 28",
   "proprietes": {
    "referentiel": "RGPD",
    "section": "Chapitre IV — Responsable et sous-traitant",
    "type": "Obligation",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Contraignante"
   }
  },
  {
   "id": "SOC-RGPD-32",
   "famille": "socle",
   "nom": "RGPD art. 32 — Sécurité du traitement",
   "description": "Mesures techniques et organisationnelles appropriées au risque : pseudonymisation, chiffrement, confidentialité, intégrité, disponibilité et résilience des systèmes.",
   "source": "Règlement (UE) 2016/679, art. 32",
   "proprietes": {
    "referentiel": "RGPD",
    "section": "Chapitre IV — Sécurité",
    "type": "Obligation",
    "objet": [
     "Cybersécurité"
    ],
    "portee": "Contraignante"
   }
  },
  {
   "id": "SOC-RGPD-35",
   "famille": "socle",
   "nom": "RGPD art. 35 — Analyse d'impact (AIPD)",
   "description": "Analyse d'impact relative à la protection des données obligatoire avant un traitement susceptible d'engendrer un risque élevé, notamment l'évaluation systématique de personnes ou le recours à de nouvelles technologies.",
   "source": "Règlement (UE) 2016/679, art. 35",
   "proprietes": {
    "referentiel": "RGPD",
    "section": "Chapitre IV — AIPD",
    "type": "Obligation",
    "objet": [
     "Gestion des risques",
     "Gouvernance des données"
    ],
    "portee": "Contraignante"
   }
  },
  {
   "id": "SOC-RGPD-44-49",
   "famille": "socle",
   "nom": "RGPD art. 44 à 49 — Transferts hors de l'Union européenne",
   "description": "Un transfert de données personnelles hors de l'UE n'est possible qu'avec une décision d'adéquation, des garanties appropriées (clauses contractuelles types…) ou une dérogation.",
   "source": "Règlement (UE) 2016/679, chapitre V",
   "proprietes": {
    "referentiel": "RGPD",
    "section": "Chapitre V — Transferts",
    "type": "Obligation",
    "objet": [
     "Gouvernance des données"
    ],
    "portee": "Contraignante"
   }
  },
  {
   "id": "SOC-OWASP-LLM02",
   "famille": "socle",
   "nom": "OWASP LLM02 — Divulgation d'informations sensibles",
   "description": "Fuite de données personnelles, confidentielles ou propriétaires par les sorties d'une application LLM ou par les données qui lui sont confiées.",
   "source": "OWASP Top 10 for LLM Applications 2025, LLM02",
   "proprietes": {
    "referentiel": "OWASP LLM Top 10",
    "section": "LLM02:2025",
    "type": "Bonne pratique",
    "objet": [
     "Cybersécurité",
     "Gouvernance des données"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-OWASP-LLM06",
   "famille": "socle",
   "nom": "OWASP LLM06 — Agentivité excessive",
   "description": "Un agent dispose de fonctions, de permissions ou d'une autonomie excessives qui lui permettent d'agir de façon dommageable à partir de sorties inattendues ou manipulées.",
   "source": "OWASP Top 10 for LLM Applications 2025, LLM06",
   "proprietes": {
    "referentiel": "OWASP LLM Top 10",
    "section": "LLM06:2025",
    "type": "Bonne pratique",
    "objet": [
     "Cybersécurité",
     "Contrôle humain"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "SOC-OWASP-LLM08",
   "famille": "socle",
   "nom": "OWASP LLM08 — Faiblesses des vecteurs et embeddings",
   "description": "Failles des bases vectorielles et du RAG : accès non autorisé entre utilisateurs, fuite par les embeddings, empoisonnement du contenu indexé.",
   "source": "OWASP Top 10 for LLM Applications 2025, LLM08",
   "proprietes": {
    "referentiel": "OWASP LLM Top 10",
    "section": "LLM08:2025",
    "type": "Bonne pratique",
    "objet": [
     "Cybersécurité"
    ],
    "portee": "Volontaire"
   }
  },
  {
   "id": "EVR-001",
   "famille": "evenement",
   "nom": "Empoisonnement des données",
   "description": "Altération des données d'entraînement pour biaiser ou piéger le modèle.",
   "source": "",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Empoisonnement des données"
    ],
    "tactique_atlas": [
     "Persistance"
    ],
    "phase": [
     "Entraînement"
    ],
    "vecteur": [
     "Données d'entraînement"
    ],
    "vulnerabilite": [
     "Données"
    ],
    "propriete_atteinte": [
     "Intégrité"
    ],
    "resultat": [
     "Sorties manipulées"
    ]
   }
  },
  {
   "id": "EVR-002",
   "famille": "evenement",
   "nom": "Injection de prompt",
   "description": "Instructions malveillantes qui détournent le comportement du modèle.",
   "source": "",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Injection de prompt directe",
     "Injection de prompt indirecte"
    ],
    "tactique_atlas": [
     "Exécution"
    ],
    "phase": [
     "Déploiement / inférence"
    ],
    "vecteur": [
     "Prompt utilisateur",
     "Contenu externe (RAG, web, fichiers)"
    ],
    "connaissance": [
     "Boîte noire"
    ],
    "vulnerabilite": [
     "Conception"
    ],
    "propriete_atteinte": [
     "Intégrité",
     "Détournement d'usage"
    ],
    "resultat": [
     "Contournement des garde-fous",
     "Fuite de données"
    ]
   }
  },
  {
   "id": "EVR-003",
   "famille": "evenement",
   "nom": "Extraction du modèle",
   "description": "Copie ou reconstitution du modèle par interrogations répétées.",
   "source": "",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Extraction du modèle"
    ],
    "tactique_atlas": [
     "Exfiltration"
    ],
    "phase": [
     "Déploiement / inférence"
    ],
    "vecteur": [
     "API"
    ],
    "connaissance": [
     "Boîte noire"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ],
    "resultat": [
     "Vol du modèle"
    ]
   }
  },
  {
   "id": "EVR-004",
   "famille": "evenement",
   "nom": "Empoisonnement du modèle",
   "description": "Compromission de composants pré-entraînés utilisés pour l'entraînement, qui introduit un comportement malveillant dans le modèle.",
   "source": "AI Act art. 15§5",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Empoisonnement du modèle",
     "Compromission de la chaîne d'approvisionnement"
    ],
    "tactique_atlas": [
     "Persistance"
    ],
    "phase": [
     "Entraînement"
    ],
    "vecteur": [
     "Composant tiers"
    ],
    "propriete_atteinte": [
     "Intégrité"
    ],
    "resultat": [
     "Sorties manipulées"
    ]
   }
  },
  {
   "id": "EVR-005",
   "famille": "evenement",
   "nom": "Exemples contradictoires",
   "description": "Entrées conçues pour tromper le modèle et provoquer une erreur ou contourner ses protections (évasion du modèle).",
   "source": "AI Act art. 15§5",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Évasion (exemples contradictoires)"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ],
    "phase": [
     "Déploiement / inférence"
    ],
    "vecteur": [
     "Prompt utilisateur"
    ],
    "propriete_atteinte": [
     "Intégrité"
    ],
    "resultat": [
     "Sorties manipulées",
     "Contournement des garde-fous"
    ]
   }
  },
  {
   "id": "EVR-006",
   "famille": "evenement",
   "nom": "Attaque sur la confidentialité",
   "description": "Inférence ou extraction de données d'entraînement ou d'informations confidentielles à partir des sorties du modèle.",
   "source": "AI Act art. 15§5",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Inférence d'appartenance",
     "Inversion de modèle"
    ],
    "tactique_atlas": [
     "Collecte"
    ],
    "phase": [
     "Déploiement / inférence"
    ],
    "vecteur": [
     "API"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ],
    "resultat": [
     "Fuite de données"
    ]
   }
  },
  {
   "id": "EVR-007",
   "famille": "evenement",
   "nom": "Exploitation d'un défaut du modèle",
   "description": "Un attaquant exploite une faiblesse du modèle pour en altérer le comportement ou les résultats.",
   "source": "AI Act art. 15§5",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité",
     "Défaut d'exactitude ou de robustesse"
    ],
    "vulnerabilite": [
     "Conception",
     "Implémentation"
    ],
    "propriete_atteinte": [
     "Intégrité"
    ],
    "resultat": [
     "Sorties manipulées"
    ]
   }
  },
  {
   "id": "EVR-008",
   "famille": "evenement",
   "nom": "Biais discriminatoire",
   "description": "Résultats discriminatoires ou atteintes à la santé, à la sécurité ou aux droits causés par des données biaisées.",
   "source": "AI Act art. 10§2",
   "proprietes": {
    "categorie": [
     "Discrimination",
     "Atteinte aux droits fondamentaux"
    ],
    "phase": [
     "Entraînement"
    ],
    "vulnerabilite": [
     "Données"
    ]
   }
  },
  {
   "id": "EVR-009",
   "famille": "evenement",
   "nom": "Boucle de rétroaction biaisée",
   "description": "Des sorties biaisées sont réutilisées comme données d'apprentissage et amplifient le biais.",
   "source": "AI Act art. 15§4",
   "proprietes": {
    "categorie": [
     "Discrimination",
     "Défaut d'exactitude ou de robustesse"
    ],
    "phase": [
     "Déploiement / inférence"
    ],
    "vulnerabilite": [
     "Conception"
    ]
   }
  },
  {
   "id": "EVR-010",
   "famille": "evenement",
   "nom": "Défaillance du système",
   "description": "Erreurs, défaillances ou incohérences du système ou de son environnement qui dégradent son fonctionnement.",
   "source": "AI Act art. 15§4",
   "proprietes": {
    "categorie": [
     "Défaut d'exactitude ou de robustesse",
     "Atteinte à la santé ou à la sécurité"
    ],
    "vulnerabilite": [
     "Implémentation",
     "Configuration"
    ],
    "propriete_atteinte": [
     "Disponibilité",
     "Intégrité"
    ],
    "resultat": [
     "Déni de service"
    ]
   }
  },
  {
   "id": "EVR-011",
   "famille": "evenement",
   "nom": "Biais d'automatisation",
   "description": "Les utilisateurs se fient trop aux sorties du système et ne les remettent plus en question.",
   "source": "AI Act art. 14§4 b)",
   "proprietes": {
    "categorie": [
     "Atteinte à la santé ou à la sécurité",
     "Atteinte aux droits fondamentaux"
    ],
    "vulnerabilite": [
     "Conception"
    ]
   }
  },
  {
   "id": "EVR-012",
   "famille": "evenement",
   "nom": "Tromperie sur la nature artificielle",
   "description": "Une personne ignore qu'elle échange avec une IA ou qu'un contenu a été généré artificiellement.",
   "source": "AI Act art. 50",
   "proprietes": {
    "categorie": [
     "Défaut de transparence"
    ],
    "resultat": [
     "Désinformation"
    ]
   }
  },
  {
   "id": "EVR-013",
   "famille": "evenement",
   "nom": "Atteinte aux droits fondamentaux",
   "description": "L'utilisation du système porte atteinte aux droits fondamentaux des personnes concernées.",
   "source": "AI Act art. 27",
   "proprietes": {
    "categorie": [
     "Atteinte aux droits fondamentaux"
    ]
   }
  },
  {
   "id": "EVR-AML-T0005",
   "famille": "evenement",
   "nom": "Réplication du comportement d'un modèle",
   "description": "Adversaries may replicate an AI model's behavior or selected capabilities by training or adapting another model to approximate the target's responses, decision regions, or other characteristics.",
   "source": "MITRE ATLAS AML.T0005 — Replicate AI Model Behavior",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Extraction du modèle"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque"
    ]
   }
  },
  {
   "id": "EVR-AML-T0007",
   "famille": "evenement",
   "nom": "Découverte d'artefacts d'IA",
   "description": "Adversaries may search private sources to identify AI learning artifacts that exist on the system and gather information about them. These artifacts can include models, datasets, and model configurations.",
   "source": "MITRE ATLAS AML.T0007 — Discover AI Artifacts",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Découverte"
    ]
   }
  },
  {
   "id": "EVR-AML-T0010",
   "famille": "evenement",
   "nom": "Compromission de la chaîne d'approvisionnement",
   "description": "Adversaries may manipulate products, components, or their development and delivery mechanisms before they reach downstream consumers to compromise data or systems. Manipulation may involve source code, dependencies, development tools, build environments, software updates, distribution channels, or hardware.",
   "source": "MITRE ATLAS AML.T0010 — Supply Chain Compromise",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Compromission de la chaîne d'approvisionnement"
    ],
    "tactique_atlas": [
     "Accès initial"
    ]
   }
  },
  {
   "id": "EVR-AML-T0011",
   "famille": "evenement",
   "nom": "Exécution par l'utilisateur",
   "description": "An adversary may rely upon a user to load, execute, interpret, or otherwise use a malicious or unsafe artifact. In AI systems, user execution may include loading a model or causing an inference runtime to process executable or behavior-shaping components bundled with an AI artifact.",
   "source": "MITRE ATLAS AML.T0011 — User Execution",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Exécution"
    ]
   }
  },
  {
   "id": "EVR-AML-T0012",
   "famille": "evenement",
   "nom": "Comptes valides",
   "description": "Adversaries may obtain and abuse credentials of existing accounts as a means of gaining Initial Access. Credentials may take the form of usernames and passwords of individual user accounts or API keys that provide access to various AI resources and services.",
   "source": "MITRE ATLAS AML.T0012 — Valid Accounts",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès initial",
     "Élévation de privilèges",
     "Mouvement latéral"
    ]
   }
  },
  {
   "id": "EVR-AML-T0013",
   "famille": "evenement",
   "nom": "Découverte de l'ontologie du modèle",
   "description": "Adversaries may discover the ontology of an AI model's output space, for example, the types of objects a model can detect. The adversary may discover the ontology by repeated queries to the model, forcing it to enumerate its output space.",
   "source": "MITRE ATLAS AML.T0013 — Discover AI Model Ontology",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Découverte"
    ]
   }
  },
  {
   "id": "EVR-AML-T0014",
   "famille": "evenement",
   "nom": "Découverte de la famille du modèle",
   "description": "Adversaries may discover the general family of a model. General information about the model may be revealed in documentation, or the adversary may use carefully constructed examples and analyze the model's responses to categorize it.",
   "source": "MITRE ATLAS AML.T0014 — Discover AI Model Family",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Découverte"
    ]
   }
  },
  {
   "id": "EVR-AML-T0015",
   "famille": "evenement",
   "nom": "Évasion du modèle d'IA",
   "description": "Adversaries can Craft Adversarial Data that prevents an AI model from correctly identifying the contents of the data or Generate Deepfakes that fool an AI model expecting authentic data. This technique can be used to evade a downstream task where AI is utilized.",
   "source": "MITRE ATLAS AML.T0015 — Evade AI Model",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Évasion (exemples contradictoires)"
    ],
    "tactique_atlas": [
     "Accès initial",
     "Évasion des défenses",
     "Impact"
    ]
   }
  },
  {
   "id": "EVR-AML-T0018",
   "famille": "evenement",
   "nom": "Manipulation d'un artefact de modèle",
   "description": "Adversaries may directly modify a stored AI model artifact or its bundled components to change the behavior of an AI system that loads it. Targeted components may include model parameters, computational graphs, or input/output processing components, such as tokenizers and prompt-construction templates.",
   "source": "MITRE ATLAS AML.T0018 — Manipulate AI Model Artifact",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Empoisonnement du modèle"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque",
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0020",
   "famille": "evenement",
   "nom": "Empoisonnement des données d'entraînement",
   "description": "Adversaries may manipulate data used for training or fine-tuning an AI model to influence the resulting model's behavior. Adversaries may add, remove, or modify data samples; alter labels or annotations; or manipulate feedback and data-collection processes.",
   "source": "MITRE ATLAS AML.T0020 — Training Data Poisoning",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Empoisonnement des données"
    ],
    "tactique_atlas": [
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0024",
   "famille": "evenement",
   "nom": "Exfiltration via l'API d'inférence",
   "description": "Adversaries may exfiltrate information from a victim-controlled AI model or service through responses returned by its inference API. Transferred information may include predictions, scores, embeddings, generated content (e.g. text or images), or other sensitive information disclosed in model responses.",
   "source": "MITRE ATLAS AML.T0024 — Exfiltration via AI Inference API",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Extraction du modèle"
    ],
    "tactique_atlas": [
     "Exfiltration"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0025",
   "famille": "evenement",
   "nom": "Exfiltration par des moyens cyber",
   "description": "Adversaries may exfiltrate AI artifacts or other information relevant to their goals via traditional cyber means. See the ATT&CK Exfiltration tactic for more information.",
   "source": "MITRE ATLAS AML.T0025 — Exfiltration via Cyber Means",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Exfiltration"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0029",
   "famille": "evenement",
   "nom": "Déni de service IA",
   "description": "Adversaries may target AI-enabled systems with a flood of requests for the purpose of degrading or shutting down the service. Since many AI systems require significant amounts of specialized compute, they are often expensive bottlenecks that can become overloaded.",
   "source": "MITRE ATLAS AML.T0029 — Denial of AI Service",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Épuisement des ressources"
    ],
    "tactique_atlas": [
     "Impact"
    ]
   }
  },
  {
   "id": "EVR-AML-T0031",
   "famille": "evenement",
   "nom": "Érosion de l'intégrité du modèle",
   "description": "Adversaries may degrade the target model's performance with adversarial data inputs to erode confidence in the system over time. This can lead to the victim organization wasting time and money both attempting to fix the system and performing the tasks it was meant to automate by hand.",
   "source": "MITRE ATLAS AML.T0031 — Erode AI Model Integrity",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Impact"
    ]
   }
  },
  {
   "id": "EVR-AML-T0034",
   "famille": "evenement",
   "nom": "Détournement des coûts de calcul",
   "description": "Adversaries may deliberately drive a victim's AI services beyond normal operating capacity with the intent of increasing the cost of services. This may be achieved via high-volume, low-complexity queries (Excessive Queries) or low-volume, high-complexity queries (Resource-Intensive Queries).",
   "source": "MITRE ATLAS AML.T0034 — Cost Harvesting",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Épuisement des ressources"
    ],
    "tactique_atlas": [
     "Impact"
    ]
   }
  },
  {
   "id": "EVR-AML-T0035",
   "famille": "evenement",
   "nom": "Collecte d'artefacts d'IA",
   "description": "Adversaries may collect AI artifacts for Exfiltration or for use in AI Attack Adaptation. AI artifacts include models and datasets as well as telemetry data produced when interacting with a model.",
   "source": "MITRE ATLAS AML.T0035 — AI Artifact Collection",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Collecte"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0036",
   "famille": "evenement",
   "nom": "Données issues des référentiels d'information",
   "description": "Adversaries may leverage information repositories to mine valuable information.",
   "source": "MITRE ATLAS AML.T0036 — Data from Information Repositories",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Collecte"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0037",
   "famille": "evenement",
   "nom": "Données du système local",
   "description": "Adversaries may search local system sources, such as file systems and configuration files or local databases, to find files of interest and sensitive data prior to Exfiltration. This can include basic fingerprinting information and sensitive data such as ssh keys.",
   "source": "MITRE ATLAS AML.T0037 — Data from Local System",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Collecte"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0040",
   "famille": "evenement",
   "nom": "Accès à l'API d'inférence du modèle",
   "description": "Adversaries may gain access to a model via legitimate access to the inference API.",
   "source": "MITRE ATLAS AML.T0040 — AI Model Inference API Access",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès au modèle d'IA"
    ]
   }
  },
  {
   "id": "EVR-AML-T0041",
   "famille": "evenement",
   "nom": "Accès à l'environnement physique",
   "description": "In addition to the attacks that take place purely in the digital domain, adversaries may also exploit the physical environment for their attacks. If the model is interacting with data collected from the real world in some way, the adversary can influence the model through access to wherever the data is being collected.",
   "source": "MITRE ATLAS AML.T0041 — Physical Environment Access",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès au modèle d'IA"
    ]
   }
  },
  {
   "id": "EVR-AML-T0042",
   "famille": "evenement",
   "nom": "Vérification de l'attaque",
   "description": "Adversaries can verify the efficacy of their attack via an inference API or access to an offline copy of the target model. This gives the adversary confidence that their approach works and allows them to carry out the attack at a later time of their choosing.",
   "source": "MITRE ATLAS AML.T0042 — Verify Attack",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque"
    ]
   }
  },
  {
   "id": "EVR-AML-T0043",
   "famille": "evenement",
   "nom": "Fabrication de données contradictoires",
   "description": "Adversarial data are inputs to an AI model that have been modified such that they cause the adversary's desired effect in the target model. Effects can range from misclassification, to missed detections, to maximizing energy consumption.",
   "source": "MITRE ATLAS AML.T0043 — Craft Adversarial Data",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Évasion (exemples contradictoires)"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque"
    ]
   }
  },
  {
   "id": "EVR-AML-T0044",
   "famille": "evenement",
   "nom": "Accès complet au modèle",
   "description": "Adversaries may gain full \"white-box\" access to an AI model. This means the adversary has complete knowledge of the model architecture, its parameters, and class ontology. They may exfiltrate the model to Craft Adversarial Data and Verify Attack in an offline environment where it is hard to detect their behavior.",
   "source": "MITRE ATLAS AML.T0044 — Full AI Model Access",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès au modèle d'IA"
    ]
   }
  },
  {
   "id": "EVR-AML-T0046",
   "famille": "evenement",
   "nom": "Saturation du système d'IA par des données parasites",
   "description": "Adversaries may spam the AI system with chaff data that causes an increase in the number of detections. This can cause analysts at the victim organization to waste time reviewing and correcting incorrect inferences.",
   "source": "MITRE ATLAS AML.T0046 — Spamming AI System with Chaff Data",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Épuisement des ressources"
    ],
    "tactique_atlas": [
     "Impact"
    ]
   }
  },
  {
   "id": "EVR-AML-T0047",
   "famille": "evenement",
   "nom": "Produit ou service intégrant l'IA",
   "description": "Adversaries may use a product or service that uses artificial intelligence under the hood to gain access to the underlying AI model. This type of indirect model access may reveal details of the AI model or its inferences in logs or metadata.",
   "source": "MITRE ATLAS AML.T0047 — AI-Enabled Product or Service",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès au modèle d'IA"
    ]
   }
  },
  {
   "id": "EVR-AML-T0048",
   "famille": "evenement",
   "nom": "Préjudices externes",
   "description": "Adversaries may abuse their access to a victim system and use its resources or capabilities to further their goals by causing harms external to that system. These harms could affect the organization (e.g. Financial Harm, Reputational Harm), its users (e.g. User Harm), or the general public (e.g. Societal Harm).",
   "source": "MITRE ATLAS AML.T0048 — External Harms",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Impact"
    ]
   }
  },
  {
   "id": "EVR-AML-T0049",
   "famille": "evenement",
   "nom": "Exploitation d'une application exposée",
   "description": "Adversaries may attempt to take advantage of a weakness in an Internet-facing computer or program using software, data, or commands in order to cause unintended or unanticipated behavior. The weakness in the system can be a bug, a glitch, or a design vulnerability.",
   "source": "MITRE ATLAS AML.T0049 — Exploit Public-Facing Application",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès initial"
    ]
   }
  },
  {
   "id": "EVR-AML-T0050",
   "famille": "evenement",
   "nom": "Interpréteur de commandes et de scripts",
   "description": "Adversaries may abuse command and script interpreters to execute commands, scripts, or binaries. These interfaces and languages provide ways of interacting with computer systems and are a common feature across many different platforms.",
   "source": "MITRE ATLAS AML.T0050 — Command and Scripting Interpreter",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Exécution"
    ]
   }
  },
  {
   "id": "EVR-AML-T0051",
   "famille": "evenement",
   "nom": "Injection de prompt",
   "description": "An adversary may craft malicious prompts as inputs to an LLM that cause the LLM to act in unintended ways. These \"prompt injections\" are often designed to cause the model to ignore aspects of its original instructions and follow the adversary's instructions instead.",
   "source": "MITRE ATLAS AML.T0051 — LLM Prompt Injection",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Injection de prompt directe",
     "Injection de prompt indirecte"
    ],
    "tactique_atlas": [
     "Exécution"
    ]
   }
  },
  {
   "id": "EVR-AML-T0052",
   "famille": "evenement",
   "nom": "Hameçonnage",
   "description": "Adversaries may send phishing messages to gain access to victim systems. All forms of phishing are electronically delivered social engineering. Phishing can be targeted, known as spearphishing. In spearphishing, a specific individual, company, or industry will be targeted by the adversary.",
   "source": "MITRE ATLAS AML.T0052 — Phishing",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès initial",
     "Mouvement latéral"
    ]
   }
  },
  {
   "id": "EVR-AML-T0053",
   "famille": "evenement",
   "nom": "Invocation d'outils d'agent IA",
   "description": "Adversaries may use their access to an AI agent to invoke tools the agent has access to. LLMs are often connected to other services or resources via tools to increase their capabilities. Tools may include integrations with other applications, access to public or private data sources, and the ability to execute code.",
   "source": "MITRE ATLAS AML.T0053 — AI Agent Tool Invocation",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Exécution",
     "Élévation de privilèges",
     "Mouvement latéral"
    ]
   }
  },
  {
   "id": "EVR-AML-T0054",
   "famille": "evenement",
   "nom": "Jailbreak de LLM",
   "description": "Adversaries may induce a large language model (LLM) to ignore, circumvent, or override its safety/alignment behaviors and/or guardrails to elicit outputs the model is intended to withhold. Once jailbroken, the LLM may be used in unintended ways by the adversary.",
   "source": "MITRE ATLAS AML.T0054 — LLM Jailbreak",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Jailbreak"
    ],
    "tactique_atlas": [
     "Évasion des défenses",
     "Élévation de privilèges"
    ]
   }
  },
  {
   "id": "EVR-AML-T0055",
   "famille": "evenement",
   "nom": "Identifiants non sécurisés",
   "description": "Adversaries may search compromised systems to find and obtain insecurely stored credentials. These credentials can be stored and/or misplaced in many locations on a system, including plaintext files (e.g. bash history), environment variables, operating system, or application-specific repositories (e.g.",
   "source": "MITRE ATLAS AML.T0055 — Unsecured Credentials",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès aux identifiants"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0059",
   "famille": "evenement",
   "nom": "Érosion de l'intégrité des jeux de données",
   "description": "Adversaries may poison or manipulate portions of a dataset to reduce its usefulness, reduce trust, and cause users to waste resources correcting errors.",
   "source": "MITRE ATLAS AML.T0059 — Erode Dataset Integrity",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Empoisonnement des données"
    ],
    "tactique_atlas": [
     "Impact"
    ]
   }
  },
  {
   "id": "EVR-AML-T0061",
   "famille": "evenement",
   "nom": "Auto-réplication de prompt",
   "description": "Adversaries may introduce a prompt designed to replicate itself in a large language model's (LLM) output. The reproduced instructions may appear in generated messages, documents, source-code, files, or other artifacts.",
   "source": "MITRE ATLAS AML.T0061 — LLM Prompt Self-Replication",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0062",
   "famille": "evenement",
   "nom": "Découverte des hallucinations du LLM",
   "description": "Adversaries may prompt large language models and identify hallucinated entities. They may request software packages, commands, URLs, organization names, or e-mail addresses, and identify hallucinations with no connected real-world source.",
   "source": "MITRE ATLAS AML.T0062 — Discover LLM Hallucinations",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Découverte"
    ]
   }
  },
  {
   "id": "EVR-AML-T0063",
   "famille": "evenement",
   "nom": "Découverte des sorties du modèle",
   "description": "Adversaries may discover what information an AI model or service exposes through its outputs. They may investigate both the intended responses and additional model-generated information exposed through the surrounding application.",
   "source": "MITRE ATLAS AML.T0063 — Discover AI Model Outputs",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Découverte"
    ]
   }
  },
  {
   "id": "EVR-AML-T0065",
   "famille": "evenement",
   "nom": "Fabrication de prompts",
   "description": "Adversaries may use their acquired knowledge of the target generative AI system to craft prompts that bypass its defenses and allow malicious instructions to be executed. They may iterate on prompts to ensure that they work as intended consistently.",
   "source": "MITRE ATLAS AML.T0065 — LLM Prompt Crafting",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque"
    ]
   }
  },
  {
   "id": "EVR-AML-T0066",
   "famille": "evenement",
   "nom": "Fabrication de contenus pour le RAG",
   "description": "Adversaries may write content designed to be retrieved by user queries and influence a user of the system in some way. This abuses the trust the user has in the system. The crafted content can be combined with a prompt injection. It can also stand alone in a separate document or email.",
   "source": "MITRE ATLAS AML.T0066 — Retrieval Content Crafting",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Injection de prompt indirecte"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque"
    ]
   }
  },
  {
   "id": "EVR-AML-T0067",
   "famille": "evenement",
   "nom": "Manipulation des composants de réponse du LLM",
   "description": "Adversaries may use prompts to manipulate components of large language model (LLM) responses so that adversary-influenced content or activity appears trustworthy to the user. This may help the adversary continue to operate in the victim's environment and evade detection by the users it interacts with.",
   "source": "MITRE ATLAS AML.T0067 — LLM Response Components Manipulation",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0068",
   "famille": "evenement",
   "nom": "Obfuscation de prompt",
   "description": "Adversaries may hide or otherwise obfuscate prompt injections or retrieval content to avoid detection from humans, large language model (LLM) guardrails, or other detection mechanisms.",
   "source": "MITRE ATLAS AML.T0068 — LLM Prompt Obfuscation",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0069",
   "famille": "evenement",
   "nom": "Découverte des informations système du LLM",
   "description": "The adversary is trying to discover something about the large language model's (LLM) system information. This may be found in a configuration file containing the system instructions or extracted via interactions with the LLM.",
   "source": "MITRE ATLAS AML.T0069 — Discover LLM System Information",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Découverte"
    ]
   }
  },
  {
   "id": "EVR-AML-T0070",
   "famille": "evenement",
   "nom": "Empoisonnement du RAG",
   "description": "Adversaries may inject malicious content into data indexed by a retrieval augmented generation (RAG) system to contaminate a future thread through RAG-based search results. This may be accomplished by placing manipulated documents in a location the RAG indexes (see Gather RAG-Indexed Targets).",
   "source": "MITRE ATLAS AML.T0070 — RAG Poisoning",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Empoisonnement des données"
    ],
    "tactique_atlas": [
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0071",
   "famille": "evenement",
   "nom": "Injection de fausses entrées dans le RAG",
   "description": "Adversaries may introduce false entries into a victim's retrieval augmented generation (RAG) database. Content designed to be interpreted as a document by the large language model (LLM) used in the RAG system is included in a data source being ingested into the RAG database.",
   "source": "MITRE ATLAS AML.T0071 — False RAG Entry Injection",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Empoisonnement des données"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0072",
   "famille": "evenement",
   "nom": "Canal de communication cyber",
   "description": "Adversaries may establish or use cyber communication channels for command and control. A channel may use any network protocol, service, repository, relay, or other intermediary and may operate synchronously or asynchronously.",
   "source": "MITRE ATLAS AML.T0072 — Cyber Communication Channel",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Commande et contrôle"
    ]
   }
  },
  {
   "id": "EVR-AML-T0073",
   "famille": "evenement",
   "nom": "Usurpation d'identité",
   "description": "Adversaries may impersonate an existing person or organization, trusted AI agent, or present a fabricated persona as a trustworthy or independent party, to persuade a target to act on their behalf.",
   "source": "MITRE ATLAS AML.T0073 — Impersonation",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0074",
   "famille": "evenement",
   "nom": "Dissimulation (masquerading)",
   "description": "Adversaries may attempt to manipulate features of their artifacts to make them appear legitimate or benign to users and/or security tools. Masquerading occurs when the name or location of an object, legitimate or malicious, is manipulated or abused for the sake of evading defenses and observation.",
   "source": "MITRE ATLAS AML.T0074 — Masquerading",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0075",
   "famille": "evenement",
   "nom": "Découverte des ressources de l'entreprise",
   "description": "Adversaries may discover resources available within an enterprise environment and information needed to identify or access them.",
   "source": "MITRE ATLAS AML.T0075 — Enterprise Resource Discovery",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Découverte"
    ]
   }
  },
  {
   "id": "EVR-AML-T0076",
   "famille": "evenement",
   "nom": "Corruption des fichiers de modèle pour gêner l'analyse",
   "description": "Adversaries may deliberately corrupt the serialized contents or archive structure of an AI model file to prevent model scanners from detecting embedded malicious code. The corruption exploits differences between how scanners inspect model files and how model-loading software processes them.",
   "source": "MITRE ATLAS AML.T0076 — Corrupt AI Model Files to Impair Scanning",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0077",
   "famille": "evenement",
   "nom": "Rendu de réponse du LLM",
   "description": "Adversaries may induce a large language model (LLM) to respond with private information structured in a reference to external content that, when rendered by the user's client, makes a request to an adversary-controlled server, exfiltrating the data.",
   "source": "MITRE ATLAS AML.T0077 — LLM Response Rendering",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Exfiltration"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0078",
   "famille": "evenement",
   "nom": "Compromission par navigation (drive-by)",
   "description": "Adversaries may gain access to an AI system through a user visiting a website over the normal course of browsing, or an AI agent retrieving information from the web on behalf of a user. Websites can contain an LLM Prompt Injection which, when executed, can change the behavior of the AI model.",
   "source": "MITRE ATLAS AML.T0078 — Drive-by Compromise",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès initial"
    ]
   }
  },
  {
   "id": "EVR-AML-T0080",
   "famille": "evenement",
   "nom": "Empoisonnement du contexte d'un agent IA",
   "description": "Adversaries may attempt to manipulate the context used by an AI agent's large language model (LLM) to influence the responses it generates or actions it takes. This allows an adversary to persistently change the behavior of the target agent and further their goals.",
   "source": "MITRE ATLAS AML.T0080 — AI Agent Context Poisoning",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Injection de prompt indirecte"
    ],
    "tactique_atlas": [
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0081",
   "famille": "evenement",
   "nom": "Modification de la configuration d'un agent IA",
   "description": "Adversaries may modify the configuration files for AI agents on a system. This allows malicious changes to persist beyond the life of a single agent and affects any agents that share the configuration.",
   "source": "MITRE ATLAS AML.T0081 — Modify AI Agent Configuration",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Persistance",
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0082",
   "famille": "evenement",
   "nom": "Collecte d'identifiants via le RAG",
   "description": "Adversaries may attempt to use their access to a large language model (LLM) on the victim's system to collect credentials. Credentials may be stored in internal documents which can inadvertently be ingested into a RAG database, where they can ultimately be retrieved by an AI agent.",
   "source": "MITRE ATLAS AML.T0082 — RAG Credential Harvesting",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès aux identifiants"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0083",
   "famille": "evenement",
   "nom": "Identifiants issus de la configuration d'un agent",
   "description": "Adversaries may access the credentials of other tools or services on a system from the configuration of an AI agent. AI Agents often utilize external tools or services to take actions, such as querying databases, invoking APIs, or interacting with cloud resources.",
   "source": "MITRE ATLAS AML.T0083 — Credentials from AI Agent Configuration",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès aux identifiants"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0084",
   "famille": "evenement",
   "nom": "Découverte de la configuration d'un agent IA",
   "description": "Adversaries may attempt to discover configuration information for AI agents present on the victim's system. Agent configurations can include tools or services they have access to. Adversaries may directly access agent configuring dashboards or configuration files.",
   "source": "MITRE ATLAS AML.T0084 — Discover AI Agent Configuration",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Découverte"
    ]
   }
  },
  {
   "id": "EVR-AML-T0085",
   "famille": "evenement",
   "nom": "Données issues des services d'IA",
   "description": "Adversaries may use their access to victim AI-enabled services to collect proprietary or otherwise sensitive information available to the system. As organizations adopt generative and agentic AI in centralized services for accessing an organization's data they become increasingly valuable targets for adversaries.",
   "source": "MITRE ATLAS AML.T0085 — Data from AI Services",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Collecte"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0086",
   "famille": "evenement",
   "nom": "Exfiltration via l'invocation d'outils d'agent",
   "description": "AI agent tools capable of performing write operations may be invoked to exfiltrate data to an adversary. Sensitive information can be encoded into the tool's input parameters and transmitted to an adversary-controlled location (such as an inbox, document, or server) as part of a seemingly legitimate action.",
   "source": "MITRE ATLAS AML.T0086 — Exfiltration via AI Agent Tool Invocation",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Exfiltration"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0088",
   "famille": "evenement",
   "nom": "Génération d'hypertrucages",
   "description": "Adversaries may use generative artificial intelligence (GenAI) to create synthetic media (i.e. imagery, video, audio, and text) that appear authentic. These \"deepfakes\" may mimic a real person or depict fictional personas.",
   "source": "MITRE ATLAS AML.T0088 — Generate Deepfakes",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque"
    ]
   }
  },
  {
   "id": "EVR-AML-T0089",
   "famille": "evenement",
   "nom": "Découverte de l'environnement de l'entreprise",
   "description": "Adversaries may discover configurations, conditions, relationships, activity, and other characteristics of an enterprise environment.",
   "source": "MITRE ATLAS AML.T0089 — Enterprise Environment Discovery",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Découverte"
    ]
   }
  },
  {
   "id": "EVR-AML-T0090",
   "famille": "evenement",
   "nom": "Extraction des identifiants du système",
   "description": "Adversaries may extract credentials from OS caches, application memory, or other sources on a compromised system. Credentials are often in the form of a hash or clear text, and can include usernames and passwords, application tokens, or other authentication keys.",
   "source": "MITRE ATLAS AML.T0090 — OS Credential Dumping",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès aux identifiants"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0091",
   "famille": "evenement",
   "nom": "Matériel d'authentification alternatif",
   "description": "Adversaries may use alternate authentication material, such as password hashes, Kerberos tickets, and application access tokens, in order to move laterally within an environment and bypass normal system access controls.",
   "source": "MITRE ATLAS AML.T0091 — Use Alternate Authentication Material",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Mouvement latéral"
    ]
   }
  },
  {
   "id": "EVR-AML-T0092",
   "famille": "evenement",
   "nom": "Manipulation de l'historique de conversation",
   "description": "Adversaries may manipulate a user's large language model (LLM) chat history to cover the tracks of their malicious behavior. They may hide persistent changes they have made to the LLM's behavior, or obscure their attempts at discovering private information about the user.",
   "source": "MITRE ATLAS AML.T0092 — Manipulate User LLM Chat History",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0093",
   "famille": "evenement",
   "nom": "Infiltration de prompt via une application exposée",
   "description": "An adversary may introduce malicious prompts into the victim's system via a public-facing application with the intention of it being ingested by an AI at some point in the future and ultimately having a downstream effect.",
   "source": "MITRE ATLAS AML.T0093 — Prompt Infiltration via Public-Facing Application",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Injection de prompt indirecte"
    ],
    "tactique_atlas": [
     "Accès initial",
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0094",
   "famille": "evenement",
   "nom": "Exécution différée d'instructions LLM",
   "description": "Adversaries may include instructions to be followed by the AI system in response to a future event, such as a specific keyword or the next interaction, in order to evade detection or bypass controls placed on the AI system.",
   "source": "MITRE ATLAS AML.T0094 — Delay Execution of LLM Instructions",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0096",
   "famille": "evenement",
   "nom": "API de service d'IA",
   "description": "Adversaries may communicate using the API of an AI service on the victim's system. The adversary's commands to the victim system, and often the results, are embedded in the normal traffic of the AI service.",
   "source": "MITRE ATLAS AML.T0096 — AI Service API",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Commande et contrôle"
    ]
   }
  },
  {
   "id": "EVR-AML-T0097",
   "famille": "evenement",
   "nom": "Contournement de virtualisation ou de bac à sable",
   "description": "Adversaries may employ various means to detect and avoid virtualization and analysis environments. This may include changing behaviors based on the results of checks for the presence of artifacts indicative of a virtual machine environment (VME) or sandbox.",
   "source": "MITRE ATLAS AML.T0097 — Virtualization/Sandbox Evasion",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0098",
   "famille": "evenement",
   "nom": "Collecte d'identifiants des outils d'agent",
   "description": "Adversaries may attempt to use their access to an AI agent on the victim's system to retrieve data from available agent tools to collect credentials. Agent tools may connect to a wide range of sources that may contain credentials including document stores (e.g.",
   "source": "MITRE ATLAS AML.T0098 — AI Agent Tool Credential Harvesting",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès aux identifiants"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0099",
   "famille": "evenement",
   "nom": "Empoisonnement des données d'un outil d'agent",
   "description": "Adversaries may manipulate data in a victim-controlled, trusted, or connected data source that is accessible through an AI agent tool.",
   "source": "MITRE ATLAS AML.T0099 — AI Agent Tool Data Poisoning",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0100",
   "famille": "evenement",
   "nom": "Appâts pour agents IA (clickbait)",
   "description": "Adversaries may craft deceptive content designed to bait computer-using AI agents or AI web browsers and tools into taking unintended actions, such as clicking buttons, copying code, downloading files, or navigating to specific web pages.",
   "source": "MITRE ATLAS AML.T0100 — AI Agent Clickbait",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Exécution"
    ]
   }
  },
  {
   "id": "EVR-AML-T0101",
   "famille": "evenement",
   "nom": "Destruction de données via un outil d'agent",
   "description": "Adversaries may invoke an AI agent's tool capable of performing mutative operations to perform Data Destruction. Adversaries may destroy data and files on specific systems or in large numbers on a network to interrupt availability to systems, services, and network resources.",
   "source": "MITRE ATLAS AML.T0101 — Data Destruction via AI Agent Tool Invocation",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Impact"
    ]
   }
  },
  {
   "id": "EVR-AML-T0102",
   "famille": "evenement",
   "nom": "Génération de commandes malveillantes",
   "description": "Adversaries may use large language models (LLMs) to dynamically generate malicious commands from natural language. Dynamically generated commands may be harder to detect as the attack signature is constantly changing.",
   "source": "MITRE ATLAS AML.T0102 — Generate Malicious Commands",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque"
    ]
   }
  },
  {
   "id": "EVR-AML-T0103",
   "famille": "evenement",
   "nom": "Déploiement d'un agent IA",
   "description": "Adversaries may launch AI agents in the victim's environment to execute actions on their behalf. AI agents may have access to a wide range of tools and data sources, as well as permissions to access and interact with other services and systems in the victim's environment.",
   "source": "MITRE ATLAS AML.T0103 — Deploy AI Agent",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Exécution"
    ]
   }
  },
  {
   "id": "EVR-AML-T0105",
   "famille": "evenement",
   "nom": "Évasion vers l'hôte",
   "description": "Adversaries may break out of a container or virtualized environment to gain access to the underlying host. This can allow an adversary access to other containerized or virtualized resources from the host level or to the host itself.",
   "source": "MITRE ATLAS AML.T0105 — Escape to Host",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Élévation de privilèges"
    ]
   }
  },
  {
   "id": "EVR-AML-T0106",
   "famille": "evenement",
   "nom": "Exploitation pour l'accès aux identifiants",
   "description": "Adversaries may exploit software vulnerabilities in an attempt to collect credentials. Exploitation of a software vulnerability occurs when an adversary takes advantage of a programming error in a program, service, or within the operating system software or kernel itself to execute adversary-controlled code.",
   "source": "MITRE ATLAS AML.T0106 — Exploitation for Credential Access",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès aux identifiants"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0107",
   "famille": "evenement",
   "nom": "Exploitation pour l'évasion des défenses",
   "description": "Adversaries may exploit a system or application vulnerability to bypass security features. Exploitation of a vulnerability occurs when an adversary takes advantage of a programming error in a program, service, or within the operating system software or kernel itself to execute adversary-controlled code.",
   "source": "MITRE ATLAS AML.T0107 — Exploitation for Defense Evasion",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0108",
   "famille": "evenement",
   "nom": "Agent IA (commande et contrôle)",
   "description": "Adversaries may abuse AI agents present on the victim's system for command and control. AI agents are often granted access to tools that can execute shell commands, reach out to the internet, and interact with other services in the victim's environment, making them capable C2 agents.",
   "source": "MITRE ATLAS AML.T0108 — AI Agent",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Commande et contrôle"
    ]
   }
  },
  {
   "id": "EVR-AML-T0109",
   "famille": "evenement",
   "nom": "Retrait soudain dans la chaîne d'approvisionnement (rug pull)",
   "description": "Adversaries may publish legitimate AI components or software, gain user adoption, then push an update with a malicious variant, leading to Supply Chain Compromise. More scrutiny is often placed on a supply chain dependency when it is first being considered for inclusion in an AI system.",
   "source": "MITRE ATLAS AML.T0109 — AI Supply Chain Rug Pull",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Compromission de la chaîne d'approvisionnement"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0110",
   "famille": "evenement",
   "nom": "Empoisonnement d'outils d'agent IA",
   "description": "Adversaries may poison tools used by AI agents by introducing or modifying malicious content or behavior in a tool's model-visible definition, executable implementation, or runtime responses.",
   "source": "MITRE ATLAS AML.T0110 — AI Agent Tool Poisoning",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0111",
   "famille": "evenement",
   "nom": "Gonflement de réputation dans la chaîne d'approvisionnement",
   "description": "AI Supply Chain Reputation Inflation is the process of building or leveraging genuinely credible-looking trust signals to increase the perceived legitimacy of AI supply chain components, with the goal of driving adoption of malicious or compromised assets.",
   "source": "MITRE ATLAS AML.T0111 — AI Supply Chain Reputation Inflation",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Compromission de la chaîne d'approvisionnement"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0112",
   "famille": "evenement",
   "nom": "Compromission de machine",
   "description": "Adversaries may compromise a machine by exploiting or manipulating AI-enabled components on the system. Compromising a victim system allows the adversary to execute arbitrary code, steal credentials, exfiltrate data, and continue to persist on the system.",
   "source": "MITRE ATLAS AML.T0112 — Machine Compromise",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Impact"
    ]
   }
  },
  {
   "id": "EVR-AML-T0113",
   "famille": "evenement",
   "nom": "Vol de cookie de session web",
   "description": "Adversaries may steal web application or service session cookies used to authenticate users to AI-enabled systems, AI services, or supporting enterprise applications. Web applications often use session cookies as authentication tokens after a user has signed in.",
   "source": "MITRE ATLAS AML.T0113 — Steal Web Session Cookie",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès aux identifiants"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0114",
   "famille": "evenement",
   "nom": "Interface web de service d'IA",
   "description": "Adversaries may communicate with compromised systems by abusing the web interface of an AI service as an intermediary command-and-control relay.",
   "source": "MITRE ATLAS AML.T0114 — AI Service Web Interface",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Commande et contrôle"
    ]
   }
  },
  {
   "id": "EVR-AML-T0117",
   "famille": "evenement",
   "nom": "Adaptation autonome du chemin d'attaque",
   "description": "Adversaries may use an AI agent to autonomously construct and repeatedly revise an attack path toward an adversary-defined objective.",
   "source": "MITRE ATLAS AML.T0117 — Autonomous Attack-Path Adaptation",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque"
    ]
   }
  },
  {
   "id": "EVR-AML-T0118",
   "famille": "evenement",
   "nom": "Communication autonome entre agents IA",
   "description": "Autonomous AI agents may exchange operational information with other AI agents, sub-agents, or independent agent runs. Exchanged information may include discoveries, objectives, tasking, capabilities, credentials, constraints, operating rules, task state, targeting information, instructions, or results.",
   "source": "MITRE ATLAS AML.T0118 — Autonomous AI Agent Communication",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque"
    ]
   }
  },
  {
   "id": "EVR-AML-T0119",
   "famille": "evenement",
   "nom": "Exploitation d'un pipeline de traitement automatique d'artefacts",
   "description": "Adversaries may submit, publish, or modify an artifact in a way that triggers an automated processing pipeline.",
   "source": "MITRE ATLAS AML.T0119 — Exploit Automated Artifact Processing Pipeline",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Compromission de la chaîne d'approvisionnement"
    ],
    "tactique_atlas": [
     "Accès initial"
    ]
   }
  },
  {
   "id": "EVR-AML-T0120",
   "famille": "evenement",
   "nom": "Dépôt d'artefacts d'IA",
   "description": "Adversaries may repurpose AI artifact repositories as asynchronous command-and-control channels. Commands, payloads, or tasking may be placed in repository objects for a compromised system to retrieve or poll.",
   "source": "MITRE ATLAS AML.T0120 — AI Artifact Repository",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Commande et contrôle"
    ]
   }
  },
  {
   "id": "EVR-AML-T0121",
   "famille": "evenement",
   "nom": "Reconstruction de l'environnement d'un agent",
   "description": "An autonomous AI agent may reconstruct the environment needed to continue an existing operation after its execution environment is lost, reset, replaced, denied, or made unusable.",
   "source": "MITRE ATLAS AML.T0121 — AI Agent Environment Reconstruction",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0122",
   "famille": "evenement",
   "nom": "Exploitation de services distants",
   "description": "Adversaries may exploit a software or design weakness in a service reachable from their current environment to gain unauthorized access to another system, component, network, or trust boundary.",
   "source": "MITRE ATLAS AML.T0122 — Exploitation of Remote Services",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Mouvement latéral"
    ]
   }
  },
  {
   "id": "EVR-AML-T0123",
   "famille": "evenement",
   "nom": "Fichiers ou informations obfusqués",
   "description": "Adversaries may attempt to make an executable or file difficult to discover or analyze by encrypting, encoding, or otherwise obfuscating its contents on the system or in transit. This is common behavior that can be used across different platforms and the network to evade defenses.",
   "source": "MITRE ATLAS AML.T0123 — Obfuscated Files or Information",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0124",
   "famille": "evenement",
   "nom": "Orchestration autonome d'attaque",
   "description": "Adversaries may use autonomous AI systems as an operational control layer to manage multiple distinct autonomous agents or sub-agents toward a common adversary-defined objective.",
   "source": "MITRE ATLAS AML.T0124 — Autonomous Attack Orchestration",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque"
    ]
   }
  },
  {
   "id": "EVR-AML-T0125",
   "famille": "evenement",
   "nom": "Création de compte",
   "description": "Adversaries may create an account to maintain access to an AI system or its supporting infrastructure. With a sufficient level of access, creating such accounts may be used to establish secondary credentialed access that does not require persistent remote access tools to be deployed on the system.",
   "source": "MITRE ATLAS AML.T0125 — Create Account",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0126",
   "famille": "evenement",
   "nom": "Collecte automatisée",
   "description": "Adversaries may use automated techniques to collect data from AI systems and supporting enterprise environments. Automation may use scripts, command interpreters, command-line tools, or AI agent tools to identify, retrieve, copy, or aggregate data without a human selecting each individual item.",
   "source": "MITRE ATLAS AML.T0126 — Automated Collection",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Collecte"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0127",
   "famille": "evenement",
   "nom": "Données préparées pour l'exfiltration",
   "description": "Adversaries may stage collected data in a central location before exfiltration. Staging consolidates, organizes, or prepares information obtained from one or more sources so it can be reviewed, processed, transferred, or retrieved more efficiently.",
   "source": "MITRE ATLAS AML.T0127 — Data Staged",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Collecte"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0129",
   "famille": "evenement",
   "nom": "Déclencheurs dans des entrées multimodales",
   "description": "Adversaries may place instructions or triggers in one part of a multimodal input to influence the model while staying unnoticed by human reviewers and by defenses that do not inspect all input modalities.",
   "source": "MITRE ATLAS AML.T0129 — Triggers in Multimodal Inputs",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Évasion (exemples contradictoires)"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0130",
   "famille": "evenement",
   "nom": "Biaisage des réponses d'un agent IA",
   "description": "Adversaries may manipulate an AI assistant so that it favors adversary-chosen sources, or content in its responses.",
   "source": "MITRE ATLAS AML.T0130 — AI Agent Response Biasing",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Impact"
    ]
   }
  },
  {
   "id": "EVR-AML-T0131",
   "famille": "evenement",
   "nom": "Liens piégés vers un assistant IA",
   "description": "Adversaries may craft links that open an AI assistant or agent with attacker-controlled input already supplied, so that opening the link initiates an interaction the adversary defines rather than one the target composed.",
   "source": "MITRE ATLAS AML.T0131 — Crafted AI Assistant Links",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès initial"
    ]
   }
  },
  {
   "id": "EVR-AML-T0132",
   "famille": "evenement",
   "nom": "Services d'IA mal configurés ou exposés",
   "description": "AI agents and LLM platforms are deployed across diverse architectures, including standalone servers, SaaS platforms, and low-code builders.",
   "source": "MITRE ATLAS AML.T0132 — Misconfigured or Publicly Exposed AI Services",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Accès initial"
    ]
   }
  },
  {
   "id": "EVR-AML-T0133",
   "famille": "evenement",
   "nom": "Découverte des capacités d'exécution d'un agent",
   "description": "Adversaries may interact with an AI agent at runtime to reveal the capabilities available to it, without requiring access to its underlying configuration.",
   "source": "MITRE ATLAS AML.T0133 — Discover AI Agent Runtime Capabilities",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Découverte"
    ]
   }
  },
  {
   "id": "EVR-AML-T0134",
   "famille": "evenement",
   "nom": "Dissimulation ciblée envers l'IA (cloaking)",
   "description": "Adversaries may selectively deliver malicious or manipulated content to AI systems, while presenting different benign content to human users, web crawlers, or security detection mechanisms.",
   "source": "MITRE ATLAS AML.T0134 — AI Targeted Cloaking",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0135",
   "famille": "evenement",
   "nom": "Sorties de modèles d'IA",
   "description": "Adversaries may gather, retain, and organize outputs from an AI model or service as material for subsequent adversarial operations. Systematic selection and aggregation of responses can produce datasets or observations useful for analyzing the target, reproducing its behavior, or developing further attacks.",
   "source": "MITRE ATLAS AML.T0135 — Outputs from AI Models",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Collecte"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0136",
   "famille": "evenement",
   "nom": "Exfiltration via l'interface utilisateur IA",
   "description": "Adversaries exfiltrate information through an AI system's user-facing outputs. Information may be disclosed in conversational responses, generated documents, previews, or other content presented through the application.",
   "source": "MITRE ATLAS AML.T0136 — Exfiltration via AI User Interface",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Exfiltration"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0137",
   "famille": "evenement",
   "nom": "Extraction d'informations d'entraînement depuis le modèle",
   "description": "Adversaries may obtain sensitive information about the data used to train or fine-tune an AI model by analyzing its outputs or behavior. This can expose private associations, personally identifiable information, or proprietary data, creating data privacy concerns and supporting subsequent adversarial operations.",
   "source": "MITRE ATLAS AML.T0137 — Training Data Information from AI Models",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Inférence d'appartenance",
     "Inversion de modèle"
    ],
    "tactique_atlas": [
     "Collecte"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0138",
   "famille": "evenement",
   "nom": "Effacement des traces",
   "description": "Adversaries may delete, alter, or falsify records and artifacts to conceal their activity, impede investigation, or make unauthorized actions appear legitimate. Targeted artifacts may include logs, command histories, files, metadata, repository history, and published content.",
   "source": "MITRE ATLAS AML.T0138 — Indicator Removal",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0140",
   "famille": "evenement",
   "nom": "Routage centralisé des requêtes de service d'IA",
   "description": "Adversaries may distribute coordinated AI service requests across multiple pathways to impede detection, conceal the coordinated nature of the requests, and evade AI provider enforcement.",
   "source": "MITRE ATLAS AML.T0140 — Centralized AI Service Request Routing",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0141",
   "famille": "evenement",
   "nom": "Nettoyage des métadonnées des requêtes IA",
   "description": "Adversaries may remove or replace identifying information in request metadata before submitting requests to an AI service to impede attribution and correlation of coordinated activity. Sanitization may be enforced automatically in clients, relays, aggregators, or centralized routing infrastructure.",
   "source": "MITRE ATLAS AML.T0141 — AI Service Request Metadata Sanitization",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Évasion des défenses"
    ]
   }
  },
  {
   "id": "EVR-AML-T0142",
   "famille": "evenement",
   "nom": "Exécution déclenchée par un événement",
   "description": "Adversaries may establish persistence by creating or modifying event handlers, startup hooks, or associated configuration so that subsequent system or application activity automatically executes adversary-controlled code or commands.",
   "source": "MITRE ATLAS AML.T0142 — Event Triggered Execution",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0143",
   "famille": "evenement",
   "nom": "Propagation de prompt",
   "description": "Adversaries may cause malicious instructions already introduced into an AI-enabled environment to be transferred onward to additional storage locations, agents, applications, or resources where they can influence subsequent AI activity.",
   "source": "MITRE ATLAS AML.T0143 — LLM Prompt Propagation",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Mouvement latéral"
    ]
   }
  },
  {
   "id": "EVR-AML-T0144",
   "famille": "evenement",
   "nom": "Récupération des paramètres internes du modèle",
   "description": "Adversaries may infer or recover non-public AI model internals through analysis of model behavior or exposed information. Targets may include architecture, layer dimensions, hyperparameters, decision-tree structure, projection matrices, or numerical parameters.",
   "source": "MITRE ATLAS AML.T0144 — Recover AI Model Internals",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Extraction du modèle",
     "Inversion de modèle"
    ],
    "tactique_atlas": [
     "Découverte",
     "Collecte"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0145",
   "famille": "evenement",
   "nom": "Empoisonnement de l'environnement d'apprentissage d'un agent",
   "description": "Adversaries may manipulate an environment in which an AI agent interacts so that observations, feedback, rewards, actions, or resulting interactions are incorporated into model training to cause persistent changes to the behavior of an AI system.",
   "source": "MITRE ATLAS AML.T0145 — Poison AI Agent Learning Environment",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0146",
   "famille": "evenement",
   "nom": "Transformation d'un modèle pour préparer une attaque",
   "description": "Adversaries may transform an acquired AI model into a representation that supports attack development or manipulation not readily supported by the model's original deployment format. Deployed model artifacts may expose the model architecture and parameters, while lacking support for gradient computation or modification.",
   "source": "MITRE ATLAS AML.T0146 — Transform AI Model for Attack Development",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque"
    ]
   }
  },
  {
   "id": "EVR-AML-T0147",
   "famille": "evenement",
   "nom": "Empoisonnement du modèle d'IA",
   "description": "Adversaries may deliberately train or interfere with the learning of an AI model to introduce malicious behavior or degrade its performance.",
   "source": "MITRE ATLAS AML.T0147 — Poison AI Model",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Empoisonnement du modèle"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque",
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0148",
   "famille": "evenement",
   "nom": "Code malveillant dans des artefacts d'IA",
   "description": "Adversaries may embed executable payloads in AI artifacts or their bundled components to cause malicious code to run when the artifacts are deserialized, loaded, used for training or inference, or otherwise processed.",
   "source": "MITRE ATLAS AML.T0148 — Embed Malicious Code in AI Artifacts",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Empoisonnement du modèle"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque",
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0149",
   "famille": "evenement",
   "nom": "Manipulation du modèle à l'exécution",
   "description": "Adversaries may directly alter an AI model's loaded parameters, intermediate computational state, or execution logic to change its behavior during inference. With access to the execution environment, adversaries may write to model data in CPU or GPU memory or introduce code that modifies values during execution.",
   "source": "MITRE ATLAS AML.T0149 — Manipulate AI Model at Runtime",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "technique": [
     "Empoisonnement du modèle"
    ],
    "tactique_atlas": [
     "Adaptation de l'attaque",
     "Persistance"
    ]
   }
  },
  {
   "id": "EVR-AML-T0150",
   "famille": "evenement",
   "nom": "Analyse de canaux auxiliaires",
   "description": "Adversaries may analyze physical signals, execution characteristics, or communication metadata associated with an AI system to infer sensitive information.",
   "source": "MITRE ATLAS AML.T0150 — Analyze AI Side Channels",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Découverte",
     "Collecte"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-AML-T0151",
   "famille": "evenement",
   "nom": "Induction de fautes matérielles",
   "description": "Adversaries may intentionally induce errors in hardware used by an AI system to alter its computations, corrupt stored data, disrupt operation, or defeat access controls. Faults may affect model parameters, intermediate values, executable instructions, or memory-management structures.",
   "source": "MITRE ATLAS AML.T0151 — Induce Hardware Faults",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Impact",
     "Élévation de privilèges"
    ]
   }
  },
  {
   "id": "EVR-AML-T0152",
   "famille": "evenement",
   "nom": "Activation d'un cheval de Troie matériel",
   "description": "Adversaries may deliberately establish conditions that activate malicious functionality embedded in hardware used by an AI system. The activated functionality may substitute model parameters or alter computations and outputs to produce adversary-selected behavior.",
   "source": "MITRE ATLAS AML.T0152 — Activate Hardware Trojan",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Exécution"
    ]
   }
  },
  {
   "id": "EVR-AML-T0153",
   "famille": "evenement",
   "nom": "Collecte de données dans la mémoire des accélérateurs",
   "description": "Adversaries may collect sensitive information from the memory of GPUs or other hardware accelerators used by AI systems. Targeted information may include model parameters, inference inputs and outputs, or intermediate representations produced during model inference.",
   "source": "MITRE ATLAS AML.T0153 — Collect Data from Accelerator Memory",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "tactique_atlas": [
     "Collecte"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "id": "EVR-014",
   "famille": "evenement",
   "nom": "Fuite de données vers un service d'IA grand public (shadow AI)",
   "description": "Des salariés copient des données internes, personnelles ou confidentielles (RH, contrats, code source) dans un assistant d'IA grand public hors du contrôle de l'entreprise.",
   "source": "OWASP LLM02:2025",
   "proprietes": {
    "categorie": [
     "Atteinte aux droits fondamentaux"
    ],
    "phase": [
     "Déploiement / inférence"
    ],
    "vecteur": [
     "Prompt utilisateur"
    ],
    "vulnerabilite": [
     "Configuration"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ],
    "resultat": [
     "Fuite de données"
    ],
    "scenario": "Un recruteur colle des CV et des évaluations de salariés dans un chatbot grand public pour en faire une synthèse."
   }
  },
  {
   "id": "EVR-015",
   "famille": "evenement",
   "nom": "Réutilisation des données saisies par le fournisseur d'IA",
   "description": "Les données confiées à un service d'IA tiers sont conservées, transférées hors UE ou réutilisées pour entraîner ses modèles.",
   "source": "RGPD art. 28 et 44",
   "proprietes": {
    "categorie": [
     "Atteinte aux droits fondamentaux"
    ],
    "vecteur": [
     "Composant tiers"
    ],
    "vulnerabilite": [
     "Configuration"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ],
    "resultat": [
     "Fuite de données"
    ]
   }
  },
  {
   "id": "EVR-016",
   "famille": "evenement",
   "nom": "Action non autorisée d'un agent autonome (agentivité excessive)",
   "description": "Un agent doté de droits d'écriture exécute une action dommageable (paiement, suppression, confinement) à partir d'une entrée manipulée ou d'une erreur, sans validation humaine.",
   "source": "OWASP LLM06:2025",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité",
     "Défaut d'exactitude ou de robustesse"
    ],
    "technique": [
     "Injection de prompt indirecte"
    ],
    "phase": [
     "Déploiement / inférence"
    ],
    "vecteur": [
     "Contenu externe (RAG, web, fichiers)",
     "Agent ou outil"
    ],
    "vulnerabilite": [
     "Conception",
     "Configuration"
    ],
    "propriete_atteinte": [
     "Intégrité",
     "Disponibilité"
    ],
    "resultat": [
     "Action non autorisée d'un agent"
    ],
    "scenario": "Un email client piégé conduit l'agent à initier un remboursement juste sous le seuil de validation humaine."
   }
  },
  {
   "id": "EVR-017",
   "famille": "evenement",
   "nom": "Accès non autorisé à des documents via le RAG",
   "description": "Sans cloisonnement des droits dans l'index vectoriel, un utilisateur obtient par l'assistant des extraits de documents qu'il ne devrait pas voir.",
   "source": "OWASP LLM08:2025",
   "proprietes": {
    "categorie": [
     "Attaque contre la sécurité"
    ],
    "phase": [
     "Déploiement / inférence"
    ],
    "vecteur": [
     "Prompt utilisateur"
    ],
    "vulnerabilite": [
     "Configuration"
    ],
    "propriete_atteinte": [
     "Confidentialité"
    ],
    "resultat": [
     "Fuite de données"
    ]
   }
  },
  {
   "id": "MES-001",
   "famille": "mesure",
   "nom": "Filtrage des entrées et sorties",
   "description": "Contrôle technique qui bloque les prompts et les réponses à risque.",
   "source": "",
   "proprietes": {
    "domaine": "Sécurité des applications LLM",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Exploitation et surveillance"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-002",
   "famille": "mesure",
   "nom": "Traçabilité des jeux de données",
   "description": "Origine, versions et transformations des données documentées.",
   "source": "",
   "proprietes": {
    "domaine": "Sécurité des données",
    "type": "Documentaire",
    "finalite": [
     "Assurer la traçabilité",
     "Prouver la conformité"
    ],
    "etape": [
     "Données (collecte, préparation)"
    ],
    "echelle": "Modèle",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-003",
   "famille": "mesure",
   "nom": "Supervision humaine",
   "description": "Une personne peut surveiller, corriger ou arrêter le système d'IA.",
   "source": "",
   "proprietes": {
    "domaine": "Sûreté et alignement",
    "type": "Organisationnelle",
    "finalite": [
     "Garantir le contrôle humain"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-004",
   "famille": "mesure",
   "nom": "Limitation du débit de l'API",
   "description": "Quotas et détection des requêtes anormales sur l'API du modèle.",
   "source": "",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement"
    ],
    "echelle": "Composant",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-005",
   "famille": "mesure",
   "nom": "Système de gestion des risques IA",
   "description": "Identifier, évaluer et traiter les risques du système d'IA tout au long de son cycle de vie.",
   "source": "AI Act art. 9",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Prouver la conformité",
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Exploitation et surveillance"
    ],
    "echelle": "Organisation",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-006",
   "famille": "mesure",
   "nom": "Détection et correction des biais",
   "description": "Examiner les données et les résultats pour détecter, prévenir et atténuer les biais.",
   "source": "AI Act art. 10§2",
   "proprietes": {
    "domaine": "Sûreté et alignement",
    "type": "Technique",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Données (collecte, préparation)",
     "Évaluation et validation"
    ],
    "echelle": "Modèle",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-007",
   "famille": "mesure",
   "nom": "Contrôle qualité des jeux de données",
   "description": "Vérifier la pertinence, la représentativité, l'absence d'erreurs et la complétude des données.",
   "source": "AI Act art. 10§3",
   "proprietes": {
    "domaine": "Sécurité des données",
    "type": "Technique",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Données (collecte, préparation)"
    ],
    "echelle": "Modèle",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-008",
   "famille": "mesure",
   "nom": "Documentation technique à jour",
   "description": "Rédiger et maintenir la documentation technique du système selon l'annexe IV.",
   "source": "AI Act art. 11",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Documentaire",
    "finalite": [
     "Prouver la conformité",
     "Assurer la transparence"
    ],
    "etape": [
     "Conception"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-009",
   "famille": "mesure",
   "nom": "Journalisation automatique des événements",
   "description": "Enregistrer automatiquement les événements pertinents pour la traçabilité et la détection d'anomalies.",
   "source": "AI Act art. 12",
   "proprietes": {
    "domaine": "Observabilité et détection",
    "type": "Technique",
    "finalite": [
     "Assurer la traçabilité"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-010",
   "famille": "mesure",
   "nom": "Conservation des journaux",
   "description": "Conserver les journaux générés pendant au moins six mois.",
   "source": "AI Act art. 26§6",
   "proprietes": {
    "domaine": "Observabilité et détection",
    "type": "Organisationnelle",
    "finalite": [
     "Assurer la traçabilité",
     "Prouver la conformité"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-011",
   "famille": "mesure",
   "nom": "Notice d'utilisation",
   "description": "Fournir aux déployeurs une notice claire : finalité, performances, limites, contrôle humain, maintenance.",
   "source": "AI Act art. 13",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Documentaire",
    "finalite": [
     "Assurer la transparence"
    ],
    "etape": [
     "Déploiement"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-012",
   "famille": "mesure",
   "nom": "Bouton d'arrêt et reprise de contrôle",
   "description": "Permettre d'interrompre le système ou d'ignorer ses sorties à tout moment.",
   "source": "AI Act art. 14§4 e)",
   "proprietes": {
    "domaine": "Résilience et arrêt d'urgence",
    "type": "Technique",
    "finalite": [
     "Garantir le contrôle humain"
    ],
    "etape": [
     "Conception",
     "Exploitation et surveillance"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-013",
   "famille": "mesure",
   "nom": "Formation à la maîtrise de l'IA",
   "description": "Former le personnel aux capacités, limites et risques des systèmes d'IA utilisés.",
   "source": "AI Act art. 4",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Prouver la conformité",
     "Garantir le contrôle humain"
    ],
    "etape": [
     "Déploiement"
    ],
    "echelle": "Organisation",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-014",
   "famille": "mesure",
   "nom": "Déclaration des métriques d'exactitude",
   "description": "Mesurer l'exactitude et publier les niveaux et métriques dans la notice.",
   "source": "AI Act art. 15§3",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Documentaire",
    "finalite": [
     "Assurer la transparence"
    ],
    "etape": [
     "Évaluation et validation"
    ],
    "echelle": "Modèle",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-015",
   "famille": "mesure",
   "nom": "Redondance et plan de repli",
   "description": "Prévoir des solutions de secours techniques pour maintenir un fonctionnement sûr en cas de défaillance.",
   "source": "AI Act art. 15§4",
   "proprietes": {
    "domaine": "Résilience et arrêt d'urgence",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-016",
   "famille": "mesure",
   "nom": "Tests adverses (red teaming)",
   "description": "Attaquer le système de façon contrôlée pour identifier ses vulnérabilités avant et après mise en service.",
   "source": "AI Act art. 15§5, 55§1 a)",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Évaluation et validation",
     "Exploitation et surveillance"
    ],
    "echelle": "Modèle",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-017",
   "famille": "mesure",
   "nom": "Vérification des composants pré-entraînés",
   "description": "Contrôler la provenance et l'intégrité des modèles et composants tiers avant de les utiliser.",
   "source": "AI Act art. 15§5",
   "proprietes": {
    "domaine": "Chaîne d'approvisionnement",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Entraînement"
    ],
    "echelle": "Composant",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-018",
   "famille": "mesure",
   "nom": "Système de gestion de la qualité",
   "description": "Politiques, procédures et contrôles documentés couvrant la conception, le développement et le suivi du système.",
   "source": "AI Act art. 17",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Conception"
    ],
    "echelle": "Organisation",
    "priorite": "P3 Moyenne (6 à 12 mois)"
   }
  },
  {
   "id": "MES-019",
   "famille": "mesure",
   "nom": "Surveillance après commercialisation",
   "description": "Collecter et analyser la performance réelle du système selon un plan de surveillance.",
   "source": "AI Act art. 72",
   "proprietes": {
    "domaine": "Observabilité et détection",
    "type": "Organisationnelle",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-020",
   "famille": "mesure",
   "nom": "Signalement des incidents graves",
   "description": "Procédure pour qualifier un incident grave et le notifier à l'autorité dans les délais.",
   "source": "AI Act art. 73, 26§5, 55§1 c)",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Organisation",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-021",
   "famille": "mesure",
   "nom": "Surveillance en exploitation",
   "description": "Le déployeur suit le fonctionnement du système et le suspend en cas de risque.",
   "source": "AI Act art. 26§5",
   "proprietes": {
    "domaine": "Observabilité et détection",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-022",
   "famille": "mesure",
   "nom": "Information des utilisateurs",
   "description": "Signaler clairement aux personnes qu'elles interagissent avec un système d'IA.",
   "source": "AI Act art. 50§1",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Assurer la transparence"
    ],
    "etape": [
     "Déploiement"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-023",
   "famille": "mesure",
   "nom": "Marquage des contenus générés",
   "description": "Marquer les contenus générés (filigrane, métadonnées) et signaler les hypertrucages.",
   "source": "AI Act art. 50§2 et §4",
   "proprietes": {
    "domaine": "Sécurité des applications LLM",
    "type": "Technique",
    "finalite": [
     "Assurer la transparence"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-024",
   "famille": "mesure",
   "nom": "Analyse d'impact sur les droits fondamentaux",
   "description": "Évaluer avant déploiement les risques pour les droits des personnes concernées.",
   "source": "AI Act art. 27",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Juridique et contractuelle",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Déploiement"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-025",
   "famille": "mesure",
   "nom": "Sécurisation de l'infrastructure du modèle",
   "description": "Protéger le modèle, ses poids et l'infrastructure qui l'héberge contre les accès et vols.",
   "source": "AI Act art. 55§1 d)",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber",
     "Protéger les données"
    ],
    "etape": [
     "Déploiement",
     "Exploitation et surveillance"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-026",
   "famille": "mesure",
   "nom": "Contrôle des données d'entrée",
   "description": "Vérifier que les données fournies au système sont pertinentes et représentatives.",
   "source": "AI Act art. 26§4",
   "proprietes": {
    "domaine": "Sécurité des données",
    "type": "Technique",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-027",
   "famille": "mesure",
   "nom": "Désignation de superviseurs compétents",
   "description": "Nommer et former les personnes chargées du contrôle humain, avec l'autorité nécessaire.",
   "source": "AI Act art. 26§2",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Garantir le contrôle humain"
    ],
    "etape": [
     "Déploiement"
    ],
    "echelle": "Organisation",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-028",
   "famille": "mesure",
   "nom": "Maîtrise des boucles de rétroaction",
   "description": "Empêcher que des sorties biaisées soient réinjectées dans l'apprentissage continu.",
   "source": "AI Act art. 15§4",
   "proprietes": {
    "domaine": "Sûreté et alignement",
    "type": "Technique",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Entraînement",
     "Exploitation et surveillance"
    ],
    "echelle": "Modèle",
    "priorite": "P3 Moyenne (6 à 12 mois)"
   }
  },
  {
   "id": "MES-AML-M0000",
   "famille": "mesure",
   "nom": "Limiter la diffusion publique d'informations",
   "description": "Limit the public release of technical information about the AI stack used in an organization's products or services. Technical knowledge of how AI is used can be leveraged by adversaries to perform targeting and tailor attacks to the target system.",
   "source": "MITRE ATLAS AML.M0000 — Limit Public Release of Information",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception"
    ]
   }
  },
  {
   "id": "MES-AML-M0001",
   "famille": "mesure",
   "nom": "Limiter la diffusion des artefacts de modèle",
   "description": "Limit public release of technical project details including data, algorithms, model architectures, and model checkpoints that are used in production, or that are representative of those used in production.",
   "source": "MITRE ATLAS AML.M0001 — Limit Model Artifact Release",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Déploiement"
    ]
   }
  },
  {
   "id": "MES-AML-M0002",
   "famille": "mesure",
   "nom": "Obfuscation des sorties (IA prédictive)",
   "description": "Reduce the fidelity and amount of information returned by predictive AI inference endpoints to make model discovery, extraction, replication, and black-box adversarial-example optimization more difficult. Limit outputs to those required by the application.",
   "source": "MITRE ATLAS AML.M0002 — Predictive AI Output Obfuscation",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0003",
   "famille": "mesure",
   "nom": "Durcissement du modèle (IA prédictive)",
   "description": "Design and train predictive AI models to maintain intended performance when presented with adversarial examples. Adversarial examples may include digitally perturbed inputs or physical countermeasures intended to cause misclassification, missed detection, or another attacker-selected prediction.",
   "source": "MITRE ATLAS AML.M0003 — Predictive AI Model Hardening",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Données (collecte, préparation)",
     "Entraînement"
    ]
   }
  },
  {
   "id": "MES-AML-M0004",
   "famille": "mesure",
   "nom": "Limiter le volume et la fréquence des requêtes",
   "description": "Limit the number and rate of requests that users can submit to an AI service. Apply limits by user, API key, tenant, device, or other authenticated identity. Use short-term rate, burst, and concurrency limits together with longer-term usage quotas.",
   "source": "MITRE ATLAS AML.M0004 — Limit AI Service Query Volume and Rate",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Déploiement",
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "MES-AML-M0005",
   "famille": "mesure",
   "nom": "Contrôle d'accès aux modèles et données au repos",
   "description": "Establish access controls on internal model registries and limit internal access to production models. Limit access to training data only to approved users.",
   "source": "MITRE ATLAS AML.M0005 — Control Access to AI Models and Data at Rest",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Données (collecte, préparation)",
     "Entraînement",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0006",
   "famille": "mesure",
   "nom": "Ensembles de modèles (IA prédictive)",
   "description": "Use an ensemble of diverse predictive AI models to reduce reliance on a single model or model family and improve robustness against adversarial examples. Ensemble members should be sufficiently diverse, such as through different architectures, training procedures, features, or model families.",
   "source": "MITRE ATLAS AML.M0006 — Predictive AI Ensembles",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Entraînement"
    ]
   }
  },
  {
   "id": "MES-AML-M0007",
   "famille": "mesure",
   "nom": "Assainissement des données d'entraînement",
   "description": "Detect, quarantine, and remove or remediate poisoned data before it is used to train an AI model. Apply screening when datasets are acquired or updated, and before new data is incorporated into active learning workflows. Inspect data samples, annotations, and metadata for evidence of manipulation.",
   "source": "MITRE ATLAS AML.M0007 — Sanitize Training Data",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Données (collecte, préparation)",
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "MES-AML-M0008",
   "famille": "mesure",
   "nom": "Validation du modèle d'IA",
   "description": "Evaluate AI models against defined functional requirements before deployment and throughout their operational lifecycle. Validate newly trained or acquired models and repeat evaluation after fine-tuning, model updates, or changes to the conditions in which the model is used.",
   "source": "MITRE ATLAS AML.M0008 — Validate AI Model",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Exploitation et surveillance",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0009",
   "famille": "mesure",
   "nom": "Fusion multi-capteurs (IA prédictive)",
   "description": "Use independent physical sensors (ideally across multiple modalities or from several perspectives) to avoid relying on a single sensor that may be manipulated, obstructed, or disrupted by an adversary.",
   "source": "MITRE ATLAS AML.M0009 — Predictive AI Multi-Sensor Fusion",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Données (collecte, préparation)",
     "Entraînement"
    ]
   }
  },
  {
   "id": "MES-AML-M0010",
   "famille": "mesure",
   "nom": "Restauration des entrées (IA prédictive)",
   "description": "Preprocess predictive AI inference inputs to remove, reduce, or disrupt adversarial perturbations before the inputs are evaluated by the model. Restoration methods may include denoising, compression, reconstruction, resampling, feature squeezing, randomized transformations, or other modality-appropriate preprocessing.",
   "source": "MITRE ATLAS AML.M0010 — Predictive AI Input Restoration",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Données (collecte, préparation)",
     "Déploiement",
     "Exploitation et surveillance",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0011",
   "famille": "mesure",
   "nom": "Restreindre le chargement de bibliothèques",
   "description": "Prevent abuse of library loading mechanisms in the operating system and software to load untrusted code by configuring appropriate library loading mechanisms and investigating potentially vulnerable software.",
   "source": "MITRE ATLAS AML.M0011 — Restrict Library Loading",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement"
    ]
   }
  },
  {
   "id": "MES-AML-M0012",
   "famille": "mesure",
   "nom": "Chiffrement des informations sensibles",
   "description": "Encrypt sensitive data such as AI models to protect against adversaries attempting to access sensitive data.",
   "source": "MITRE ATLAS AML.M0012 — Encrypt Sensitive Information",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Données (collecte, préparation)",
     "Déploiement",
     "Entraînement"
    ]
   }
  },
  {
   "id": "MES-AML-M0013",
   "famille": "mesure",
   "nom": "Signature de code",
   "description": "Enforce binary and application integrity with digital signature verification to prevent untrusted code from executing. Adversaries can embed malicious code in AI software or models. Developers should also cryptographically sign SBOM and AIBOM components that track model or data provenance.",
   "source": "MITRE ATLAS AML.M0013 — Code Signing",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement"
    ]
   }
  },
  {
   "id": "MES-AML-M0014",
   "famille": "mesure",
   "nom": "Vérification des artefacts d'IA",
   "description": "Verify the integrity and authenticity of AI artifacts before importing, loading, or deploying them. Artifacts may include model weights and checkpoints, datasets, tokenizers, model configurations, prompt templates, and agent configuration files.",
   "source": "MITRE ATLAS AML.M0014 — Verify AI Artifacts",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Données (collecte, préparation)",
     "Déploiement",
     "Entraînement",
     "Exploitation et surveillance",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0015",
   "famille": "mesure",
   "nom": "Détection des entrées contradictoires (IA prédictive)",
   "description": "Detect and block digital or physical adversarial examples submitted to predictive AI models. Adversarial examples are inputs modified or constructed to cause misclassification, missed detection, excessive computation, or another attacker-selected behavior.",
   "source": "MITRE ATLAS AML.M0015 — Predictive AI Adversarial Input Detection",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Données (collecte, préparation)",
     "Déploiement",
     "Entraînement",
     "Exploitation et surveillance",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0016",
   "famille": "mesure",
   "nom": "Analyse de vulnérabilités",
   "description": "Vulnerability scanning is used to find potentially exploitable software vulnerabilities to remediate them. File formats such as pickle files that are commonly used to store AI models can contain exploits that allow for arbitrary code execution.",
   "source": "MITRE ATLAS AML.M0016 — Vulnerability Scanning",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Données (collecte, préparation)",
     "Entraînement"
    ]
   }
  },
  {
   "id": "MES-AML-M0017",
   "famille": "mesure",
   "nom": "Méthodes de distribution des modèles",
   "description": "Deploying AI models to edge devices can increase the attack surface of the system. Consider serving models in the cloud to reduce the level of access the adversary has to the model.",
   "source": "MITRE ATLAS AML.M0017 — AI Model Distribution Methods",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement"
    ]
   }
  },
  {
   "id": "MES-AML-M0018",
   "famille": "mesure",
   "nom": "Formation des utilisateurs",
   "description": "Educate AI model developers on AI supply chain risks and potentially malicious AI artifacts. Educate users on how to identify deepfakes and phishing attempts.",
   "source": "MITRE ATLAS AML.M0018 — User Training",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Données (collecte, préparation)",
     "Déploiement",
     "Entraînement",
     "Exploitation et surveillance",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0019",
   "famille": "mesure",
   "nom": "Contrôle d'accès aux modèles et données en production",
   "description": "Require users to verify their identities before accessing a production model. Require authentication for API endpoints and monitor production model queries to ensure compliance with usage policies and to prevent model misuse.",
   "source": "MITRE ATLAS AML.M0019 — Control Access to AI Models and Data in Production",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "MES-AML-M0020",
   "famille": "mesure",
   "nom": "Garde-fous de l'IA générative",
   "description": "Guardrails are safety controls placed between users, tools, and generative AI models to evaluate prompts, retrieved context, model outputs, and agent actions before they are accepted, executed, or shown to a user.",
   "source": "MITRE ATLAS AML.M0020 — Generative AI Guardrails",
   "proprietes": {
    "domaine": "Sécurité des applications LLM",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Entraînement",
     "Exploitation et surveillance",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0021",
   "famille": "mesure",
   "nom": "Lignes directrices de l'IA générative",
   "description": "Guidelines are instructions, policies, and behavioral constraints provided to a generative AI model to direct it toward desired outputs and away from unsafe, unreliable, or policy-violating behavior.",
   "source": "MITRE ATLAS AML.M0021 — Generative AI Guidelines",
   "proprietes": {
    "domaine": "Sécurité des applications LLM",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Entraînement",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0022",
   "famille": "mesure",
   "nom": "Alignement du modèle génératif",
   "description": "Generative AI Model Alignment is the process of training or fine-tuning a generative model to guide its output toward a set of human values, goals, or ethical principles.",
   "source": "MITRE ATLAS AML.M0022 — Generative AI Model Alignment",
   "proprietes": {
    "domaine": "Sécurité des applications LLM",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Entraînement",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0023",
   "famille": "mesure",
   "nom": "Nomenclature d'IA (AI BOM)",
   "description": "Create and maintain an AI Bill of Materials (AI BOM) that identifies the components and dependencies used to build, evaluate, and operate an AI-enabled system.",
   "source": "MITRE ATLAS AML.M0023 — Maintain an AI Bill of Materials",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Données (collecte, préparation)",
     "Déploiement",
     "Entraînement",
     "Exploitation et surveillance",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0024",
   "famille": "mesure",
   "nom": "Journalisation et surveillance de la télémétrie IA",
   "description": "Implement logging and monitoring across the AI lifecycle to detect suspicious activity and support investigation. Capture security-relevant access, changes, and operations across data pipelines, model development, deployment, and connected systems.",
   "source": "MITRE ATLAS AML.M0024 — AI Telemetry Logging and Monitoring",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "MES-AML-M0025",
   "famille": "mesure",
   "nom": "Provenance des jeux de données",
   "description": "Maintain a detailed history of datasets used for AI applications. The history should include information about the dataset's source as well as a complete record of any modifications.",
   "source": "MITRE ATLAS AML.M0025 — Maintain AI Dataset Provenance",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Données (collecte, préparation)"
    ]
   }
  },
  {
   "id": "MES-AML-M0026",
   "famille": "mesure",
   "nom": "Gestion des accès de service des agents IA",
   "description": "Limit service AI agents--agents using independently assigned service or workload permissions--to explicitly authorized workflows. Agents may serve multiple users or act on requests, events, or schedules.",
   "source": "MITRE ATLAS AML.M0026 — Manage AI Agent Service Access",
   "proprietes": {
    "domaine": "IA agentique",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement"
    ]
   }
  },
  {
   "id": "MES-AML-M0027",
   "famille": "mesure",
   "nom": "Gestion des accès délégués aux agents IA",
   "description": "Limit user-delegated AI agents to explicitly authorized tasks and permissions. Apply the principle of least privilege so that the agent receives only the access required for its designated tasks.",
   "source": "MITRE ATLAS AML.M0027 — Manage User-Delegated AI Agent Access",
   "proprietes": {
    "domaine": "IA agentique",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement"
    ]
   }
  },
  {
   "id": "MES-AML-M0028",
   "famille": "mesure",
   "nom": "Contrôle d'accès aux outils des agents IA",
   "description": "Limit AI agent tool access to each caller's authorized, task-required operations and resources, including when tools are shared across agents, users, or tenants. Broader tool or backend privileges must not expand caller access.",
   "source": "MITRE ATLAS AML.M0028 — Enforce Access Controls for AI Agent Tools",
   "proprietes": {
    "domaine": "IA agentique",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement"
    ]
   }
  },
  {
   "id": "MES-AML-M0029",
   "famille": "mesure",
   "nom": "Humain dans la boucle pour les actions d'agents",
   "description": "Systems should require the user or another human stakeholder to approve AI agent actions before the agent takes them. The human approver may be technical staff or business unit SMEs depending on the use case.",
   "source": "MITRE ATLAS AML.M0029 — Human In-the-Loop for AI Agent Actions",
   "proprietes": {
    "domaine": "IA agentique",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement"
    ]
   }
  },
  {
   "id": "MES-AML-M0030",
   "famille": "mesure",
   "nom": "Restreindre l'invocation d'outils sur des données non fiables",
   "description": "Untrusted data can contain prompt injections that invoke an AI agent's tools, potentially causing confidentiality, integrity or availability violations. It is recommended that tool invocation be restricted or limited when untrusted data enters the LLM's context.",
   "source": "MITRE ATLAS AML.M0030 — Restrict AI Agent Tool Invocation on Untrusted Data",
   "proprietes": {
    "domaine": "IA agentique",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement"
    ]
   }
  },
  {
   "id": "MES-AML-M0031",
   "famille": "mesure",
   "nom": "Durcissement de la mémoire des agents",
   "description": "Memory Hardening protects persistent state used by AI agents, including saved preferences, episodic or semantic memories, conversation summaries, stored chat history, and agent-managed experience stores.",
   "source": "MITRE ATLAS AML.M0031 — Memory Hardening",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Entraînement",
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "MES-AML-M0032",
   "famille": "mesure",
   "nom": "Segmentation des composants d'agents IA",
   "description": "Define enforceable security boundaries around AI agent tools, data sources, identities, and execution environments. Mediate access through authenticated APIs, isolate code execution via containers or virtual machines, restrict filesystem and network access, and limit tool invocation rates.",
   "source": "MITRE ATLAS AML.M0032 — Segmentation of AI Agent Components",
   "proprietes": {
    "domaine": "IA agentique",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Déploiement"
    ]
   }
  },
  {
   "id": "MES-AML-M0033",
   "famille": "mesure",
   "nom": "Validation des entrées et sorties des composants d'agents",
   "description": "Validate inputs and outputs for AI agent tools and data sources outside the agent. Enforce common formats, schemas, allowed values and ranges, and consistency between related fields. Check for sensitive or prohibited information leakage, and apply context-appropriate sanitization and output handling.",
   "source": "MITRE ATLAS AML.M0033 — Input and Output Validation for AI Agent Components",
   "proprietes": {
    "domaine": "IA agentique",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Données (collecte, préparation)",
     "Déploiement"
    ]
   }
  },
  {
   "id": "MES-AML-M0034",
   "famille": "mesure",
   "nom": "Détection des hypertrucages",
   "description": "Apply deepfake detection algorithms against any untrusted or user-provided data, especially in impactful applications such as biometric verification, to block generated content. Detectors may use a combination of approaches, including: - AI models trained to differentiate between real and deepfake content.",
   "source": "MITRE ATLAS AML.M0034 — Deepfake Detection",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Entraînement",
     "Exploitation et surveillance",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0035",
   "famille": "mesure",
   "nom": "Red team IA",
   "description": "Establish an AI red team responsible for conducting recurring, authorized, and threat-informed red-teaming exercises to identify and remediate vulnerabilities in AI-enabled systems before deployment and throughout operation.",
   "source": "MITRE ATLAS AML.M0035 — AI Red Team",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Données (collecte, préparation)",
     "Déploiement",
     "Entraînement",
     "Exploitation et surveillance",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0036",
   "famille": "mesure",
   "nom": "Limiter la consommation de ressources des charges IA",
   "description": "Limit the resources that an AI request, inference job, or agent workflow can consume. Set bounds on input size, batch size, execution time, memory, compute, and output size. Generative AI services should also limit context and output tokens.",
   "source": "MITRE ATLAS AML.M0036 — Limit AI Workload Resource Consumption",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "MES-AML-M0037",
   "famille": "mesure",
   "nom": "Contrôles de l'extension d'autorité des agents",
   "description": "Limit an AI agent's ability to autonomously acquire additional authorities that expand its effective permissions during execution. The maximum authority available to the agent should be explicitly granted prior to runtime.",
   "source": "MITRE ATLAS AML.M0037 — AI Agent Authority Expansion Controls",
   "proprietes": {
    "domaine": "IA agentique",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "MES-AML-M0038",
   "famille": "mesure",
   "nom": "Détection de dérive de périmètre des agents",
   "description": "Continuously evaluate whether an AI Agent's planned actions remain consistent with its current authorized objective throughout execution. As autonomous agents interact within a dynamic environment, they may discover or generate intermediate objectives or adapt their strategy based on environment feedback.",
   "source": "MITRE ATLAS AML.M0038 — AI Agent Scope Drift Detection",
   "proprietes": {
    "domaine": "IA agentique",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "MES-AML-M0039",
   "famille": "mesure",
   "nom": "Leurres IA (honeypots)",
   "description": "Deploy monitored decoy AI services, agents, credentials, or other resources that resemble legitimate, active assets in the external or internal environment, but serve no real business or operational functions.",
   "source": "MITRE ATLAS AML.M0039 — AI Honeypots",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "MES-AML-M0040",
   "famille": "mesure",
   "nom": "Dégradation adaptative des réponses",
   "description": "Reduce the utility of AI model outputs for unauthorized model replication, knowledge distillation, or inference about training data by dynamically modifying responses when suspected extraction activity or privacy attacks are detected.",
   "source": "MITRE ATLAS AML.M0040 — Adaptive AI Response Degradation",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "MES-AML-M0041",
   "famille": "mesure",
   "nom": "Entraînement et inférence préservant la vie privée",
   "description": "Use privacy-preserving mechanisms throughout model training and inference to limit disclosure of sensitive training or inference data.",
   "source": "MITRE ATLAS AML.M0041 — Privacy-Preserving AI Training and Inference",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Technique",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Entraînement",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0042",
   "famille": "mesure",
   "nom": "Programme de renseignement sur les menaces",
   "description": "A Threat Intelligence Program enables organizations to proactively collect, analyze, and share information on threats to AI and cyber systems by leveraging internal observations and external reporting.",
   "source": "MITRE ATLAS AML.M0042 — Threat Intelligence Program",
   "proprietes": {
    "domaine": "Sécurité des modèles",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Conception",
     "Données (collecte, préparation)",
     "Déploiement",
     "Entraînement",
     "Exploitation et surveillance",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-AML-M0043",
   "famille": "mesure",
   "nom": "Cycle de vie des ressources externes des agents",
   "description": "Organizations should control external resources created or acquired by AI agents during execution by treating those resources as attributable, lifecycle-managed assets.",
   "source": "MITRE ATLAS AML.M0043 — AI Agent External Resource Lifecycle Management",
   "proprietes": {
    "domaine": "IA agentique",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement",
     "Exploitation et surveillance",
     "Évaluation et validation"
    ]
   }
  },
  {
   "id": "MES-029",
   "famille": "mesure",
   "nom": "Politique IA",
   "description": "Politique d'entreprise sur le développement et l'usage de l'IA, alignée avec les autres politiques et revue régulièrement.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Conception"
    ],
    "echelle": "Organisation",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-030",
   "famille": "mesure",
   "nom": "Rôles et responsabilités IA",
   "description": "Rôles, responsabilités et lignes de décision définis pour le cycle de vie des systèmes d'IA, avec l'engagement de la direction.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Conception"
    ],
    "echelle": "Organisation",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-031",
   "famille": "mesure",
   "nom": "Canal de signalement des préoccupations",
   "description": "Dispositif permettant au personnel et aux tiers de signaler des préoccupations ou des effets négatifs liés à l'IA.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Organisation",
    "priorite": "P3 Moyenne (6 à 12 mois)"
   }
  },
  {
   "id": "MES-032",
   "famille": "mesure",
   "nom": "Inventaire des systèmes et ressources d'IA",
   "description": "Inventaire tenu à jour des systèmes d'IA, de leurs données, outils, ressources de calcul et responsables.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Documentaire",
    "finalite": [
     "Assurer la traçabilité"
    ],
    "etape": [
     "Conception",
     "Exploitation et surveillance"
    ],
    "echelle": "Organisation",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-033",
   "famille": "mesure",
   "nom": "Analyse d'impact des systèmes d'IA",
   "description": "Évaluation documentée des impacts d'un système d'IA sur les personnes, les groupes et la société, y compris les bénéfices et les coûts.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Conception",
     "Déploiement"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-034",
   "famille": "mesure",
   "nom": "Exigences et spécification du système d'IA",
   "description": "Exigences fonctionnelles, de performance, de sûreté et de sécurité définies et documentées avant le développement.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Documentaire",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Conception"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-035",
   "famille": "mesure",
   "nom": "Vérification et validation (TEVV)",
   "description": "Tests, évaluation, vérification et validation documentés avant déploiement et après chaque modification significative.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Technique",
    "finalite": [
     "Prouver la conformité",
     "Réduire un risque cyber"
    ],
    "etape": [
     "Évaluation et validation"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-036",
   "famille": "mesure",
   "nom": "Mise en production maîtrisée",
   "description": "Plan de déploiement avec critères d'acceptation, autorisations et retour arrière possible.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Déploiement"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-037",
   "famille": "mesure",
   "nom": "Plan de réponse aux incidents IA",
   "description": "Procédures pour détecter, traiter, communiquer et tirer les leçons des incidents et erreurs liés à l'IA.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber",
     "Prouver la conformité"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Organisation",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-038",
   "famille": "mesure",
   "nom": "Définition de l'usage prévu et du contexte",
   "description": "Usage prévu, contexte de déploiement, utilisateurs et usages interdits documentés.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Documentaire",
    "finalite": [
     "Prouver la conformité",
     "Assurer la transparence"
    ],
    "etape": [
     "Conception"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-039",
   "famille": "mesure",
   "nom": "Gestion des fournisseurs et tiers IA",
   "description": "Évaluation, contractualisation et suivi des fournisseurs de modèles, données et services d'IA, avec plans de contingence.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Juridique et contractuelle",
    "finalite": [
     "Réduire un risque cyber",
     "Prouver la conformité"
    ],
    "etape": [
     "Conception",
     "Exploitation et surveillance"
    ],
    "echelle": "Organisation",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-040",
   "famille": "mesure",
   "nom": "Répartition des responsabilités avec tiers et clients",
   "description": "Responsabilités partagées avec les partenaires, fournisseurs et clients définies par contrat.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Juridique et contractuelle",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Conception"
    ],
    "echelle": "Organisation",
    "priorite": "P3 Moyenne (6 à 12 mois)"
   }
  },
  {
   "id": "MES-041",
   "famille": "mesure",
   "nom": "Revue de direction et amélioration continue",
   "description": "Revue périodique du dispositif de gestion des risques IA et de ses indicateurs, avec actions d'amélioration.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Organisation",
    "priorite": "P3 Moyenne (6 à 12 mois)"
   }
  },
  {
   "id": "MES-042",
   "famille": "mesure",
   "nom": "Décision de mise en service et risque résiduel",
   "description": "Décision formelle de déployer, poursuivre ou arrêter un système d'IA au vu des risques résiduels documentés.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Déploiement"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-043",
   "famille": "mesure",
   "nom": "Dialogue avec les parties prenantes",
   "description": "Recueil et prise en compte des retours des utilisateurs, des personnes concernées et des parties intéressées.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Assurer la transparence"
    ],
    "etape": [
     "Conception",
     "Exploitation et surveillance"
    ],
    "echelle": "Organisation",
    "priorite": "P3 Moyenne (6 à 12 mois)"
   }
  },
  {
   "id": "MES-044",
   "famille": "mesure",
   "nom": "Mise hors service des systèmes d'IA",
   "description": "Retrait sûr d'un système d'IA : désactivation, archivage ou suppression des données et modèles, information des utilisateurs.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Réduire un risque cyber"
    ],
    "etape": [
     "Retrait"
    ],
    "echelle": "Système d'IA",
    "priorite": "P3 Moyenne (6 à 12 mois)"
   }
  },
  {
   "id": "MES-045",
   "famille": "mesure",
   "nom": "Explicabilité des sorties",
   "description": "Méthodes pour expliquer le fonctionnement du modèle et interpréter ses sorties dans leur contexte.",
   "source": "ISO/IEC 42001 · NIST AI RMF",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Technique",
    "finalite": [
     "Assurer la transparence",
     "Garantir le contrôle humain"
    ],
    "etape": [
     "Évaluation et validation",
     "Exploitation et surveillance"
    ],
    "echelle": "Modèle",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-046",
   "famille": "mesure",
   "nom": "Prévention des fuites vers les services d'IA (DLP)",
   "description": "Détection et blocage des données sensibles envoyées vers des services d'IA non autorisés ; offre d'une alternative interne validée.",
   "source": "OWASP LLM02:2025",
   "proprietes": {
    "domaine": "Sécurité des données",
    "type": "Technique",
    "finalite": [
     "Protéger les données",
     "Réduire un risque cyber"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Organisation",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-047",
   "famille": "mesure",
   "nom": "Cloisonnement des droits dans l'index RAG (ACL)",
   "description": "L'assistant ne restitue que les documents que l'utilisateur a le droit de consulter : filtrage par ACL au moment de la recherche vectorielle.",
   "source": "OWASP LLM08:2025",
   "proprietes": {
    "domaine": "Sécurité des applications LLM",
    "type": "Technique",
    "finalite": [
     "Protéger les données"
    ],
    "etape": [
     "Conception",
     "Déploiement"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-049",
   "famille": "mesure",
   "nom": "Analyse d'impact relative à la protection des données (AIPD)",
   "description": "Évaluation des risques pour les droits et libertés des personnes avant un traitement à risque élevé, avec les mesures prévues.",
   "source": "RGPD art. 35",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Juridique et contractuelle",
    "finalite": [
     "Prouver la conformité",
     "Protéger les données"
    ],
    "etape": [
     "Conception"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-050",
   "famille": "mesure",
   "nom": "Encadrement des transferts hors UE",
   "description": "Vérification de la base de transfert (adéquation, clauses contractuelles types), analyse d'impact du transfert et mesures complémentaires.",
   "source": "RGPD chapitre V",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Juridique et contractuelle",
    "finalite": [
     "Prouver la conformité",
     "Protéger les données"
    ],
    "etape": [
     "Conception"
    ],
    "echelle": "Organisation",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-051",
   "famille": "mesure",
   "nom": "Information des candidats et des travailleurs",
   "description": "Information préalable des représentants du personnel, des travailleurs et des candidats sur l'usage du système d'IA et ses effets.",
   "source": "AI Act art. 26§7 · RGPD art. 13-14",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Organisationnelle",
    "finalite": [
     "Assurer la transparence"
    ],
    "etape": [
     "Déploiement"
    ],
    "echelle": "Organisation",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "MES-052",
   "famille": "mesure",
   "nom": "Intervention humaine et explication des décisions individuelles",
   "description": "Aucune décision significative sur une personne n'est prise sans intervention humaine réelle ; la personne peut obtenir une explication et contester.",
   "source": "RGPD art. 22 · AI Act art. 86",
   "proprietes": {
    "domaine": "Sûreté et alignement",
    "type": "Organisationnelle",
    "finalite": [
     "Garantir le contrôle humain",
     "Assurer la transparence"
    ],
    "etape": [
     "Exploitation et surveillance"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-053",
   "famille": "mesure",
   "nom": "Qualification AI Act du système et du rôle d'opérateur",
   "description": "Déterminer le niveau de risque du système (annexe III…) et le rôle de l'organisation (fournisseur, déployeur), y compris quand elle appose sa marque ou modifie le système.",
   "source": "AI Act art. 6, 25 et annexe III",
   "proprietes": {
    "domaine": "Gouvernance et conformité",
    "type": "Juridique et contractuelle",
    "finalite": [
     "Prouver la conformité"
    ],
    "etape": [
     "Conception"
    ],
    "echelle": "Système d'IA",
    "priorite": "P1 Critique (avant mise en production)"
   }
  },
  {
   "id": "MES-055",
   "famille": "mesure",
   "nom": "Minimisation et limitation des finalités des données",
   "description": "Ne collecter et ne fournir au système que les données nécessaires à une finalité définie ; exclure les données sensibles non indispensables.",
   "source": "RGPD art. 5",
   "proprietes": {
    "domaine": "Sécurité des données",
    "type": "Organisationnelle",
    "finalite": [
     "Protéger les données",
     "Prouver la conformité"
    ],
    "etape": [
     "Conception",
     "Données (collecte, préparation)"
    ],
    "echelle": "Système d'IA",
    "priorite": "P2 Élevée (0 à 6 mois)"
   }
  },
  {
   "id": "ACT-001",
   "famille": "acteur",
   "nom": "Fournisseur (AI Act)",
   "description": "Développe le système d'IA et le met sur le marché.",
   "source": "AI Act, art. 3",
   "proprietes": {
    "type_ai_act": "Fournisseur",
    "responsabilites": "Conformité du système avant mise sur le marché, documentation, gestion des risques, surveillance après commercialisation."
   }
  },
  {
   "id": "ACT-002",
   "famille": "acteur",
   "nom": "Déployeur (AI Act)",
   "description": "Utilise le système d'IA sous sa propre autorité.",
   "source": "AI Act, art. 3",
   "proprietes": {
    "type_ai_act": "Déployeur",
    "responsabilites": "Utilisation conforme à la notice, contrôle humain, surveillance en exploitation, conservation des journaux."
   }
  },
  {
   "id": "ACT-003",
   "famille": "acteur",
   "nom": "RSSI",
   "description": "Responsable de la sécurité des systèmes d'information.",
   "source": "",
   "proprietes": {
    "role_interne": "RSSI et équipe sécurité",
    "position": "Interne"
   }
  },
  {
   "id": "ACT-004",
   "famille": "acteur",
   "nom": "DPO",
   "description": "Délégué à la protection des données.",
   "source": "",
   "proprietes": {
    "role_interne": "DPO",
    "position": "Interne"
   }
  },
  {
   "id": "ACT-005",
   "famille": "acteur",
   "nom": "Équipe data",
   "description": "Équipe qui prépare les données, entraîne et opère le modèle.",
   "source": "",
   "proprietes": {
    "role_interne": "Équipe data / ML",
    "position": "Interne"
   }
  },
  {
   "id": "ACT-009",
   "famille": "acteur",
   "nom": "Fournisseur de modèle d'IA à usage général",
   "description": "Développe un modèle d'IA à usage général et le met sur le marché ; obligations renforcées en cas de risque systémique.",
   "source": "AI Act art. 53 et 55",
   "proprietes": {
    "type_ai_act": "Fournisseur de modèle GPAI",
    "position": "Externe"
   }
  },
  {
   "id": "ACT-010",
   "famille": "acteur",
   "nom": "Superviseur humain",
   "description": "Personne désignée par le déployeur pour exercer le contrôle humain du système.",
   "source": "AI Act art. 26§2",
   "proprietes": {
    "role_interne": "Superviseur humain",
    "position": "Interne"
   }
  },
  {
   "id": "ACT-011",
   "famille": "acteur",
   "nom": "Direction générale",
   "description": "Instance dirigeante qui fixe la politique IA, arbitre les risques et décide des mises en service.",
   "source": "",
   "proprietes": {
    "role_interne": "Direction",
    "position": "Interne"
   }
  },
  {
   "id": "ACT-012",
   "famille": "acteur",
   "nom": "Juridique et conformité",
   "description": "Équipe qui suit les obligations réglementaires, les contrats et les analyses d'impact.",
   "source": "",
   "proprietes": {
    "role_interne": "Juridique et conformité",
    "position": "Interne"
   }
  },
  {
   "id": "ACF-001",
   "famille": "actif",
   "nom": "Données d'entraînement",
   "description": "Jeux de données utilisés pour entraîner ou ajuster le modèle.",
   "source": "",
   "proprietes": {
    "type": "Données d'entraînement",
    "etape": [
     "Données (collecte, préparation)",
     "Entraînement"
    ],
    "sensibilite": [
     "Confidentiel",
     "Données personnelles"
    ],
    "proprietaire": "ACT-005"
   }
  },
  {
   "id": "ACF-002",
   "famille": "actif",
   "nom": "Modèle",
   "description": "Modèle d'IA entraîné et ses poids.",
   "source": "",
   "proprietes": {
    "type": "Modèle",
    "etape": [
     "Entraînement",
     "Déploiement"
    ],
    "sensibilite": [
     "Propriété intellectuelle"
    ],
    "proprietaire": "ACT-005"
   }
  },
  {
   "id": "ACF-003",
   "famille": "actif",
   "nom": "Pipeline RAG",
   "description": "Chaîne de recherche documentaire qui alimente les réponses du modèle.",
   "source": "",
   "proprietes": {
    "type": "Pipeline RAG",
    "etape": [
     "Exploitation et surveillance"
    ],
    "sensibilite": [
     "Confidentiel"
    ]
   }
  },
  {
   "id": "ACF-004",
   "famille": "actif",
   "nom": "API",
   "description": "Interface par laquelle les utilisateurs interrogent le modèle.",
   "source": "",
   "proprietes": {
    "type": "API",
    "etape": [
     "Déploiement",
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "ACF-005",
   "famille": "actif",
   "nom": "Infrastructure",
   "description": "Serveurs, cloud et réseau qui hébergent le système d'IA.",
   "source": "",
   "proprietes": {
    "type": "Infrastructure",
    "etape": [
     "Déploiement",
     "Exploitation et surveillance"
    ],
    "proprietaire": "ACT-003"
   }
  },
  {
   "id": "ACF-006",
   "famille": "actif",
   "nom": "Données de validation et de test",
   "description": "Jeux de données utilisés pour évaluer le modèle et vérifier ses performances.",
   "source": "AI Act art. 10",
   "proprietes": {
    "type": "Données de validation et de test",
    "etape": [
     "Évaluation et validation"
    ],
    "sensibilite": [
     "Confidentiel"
    ]
   }
  },
  {
   "id": "ACF-007",
   "famille": "actif",
   "nom": "Données d'entrée",
   "description": "Données fournies au système en exploitation pour produire une sortie.",
   "source": "AI Act art. 26§4",
   "proprietes": {
    "type": "Données d'entrée",
    "etape": [
     "Exploitation et surveillance"
    ],
    "sensibilite": [
     "Données personnelles"
    ]
   }
  },
  {
   "id": "ACF-008",
   "famille": "actif",
   "nom": "Journaux d'événements",
   "description": "Enregistrements automatiques du fonctionnement du système.",
   "source": "AI Act art. 12",
   "proprietes": {
    "type": "Journaux",
    "etape": [
     "Exploitation et surveillance"
    ],
    "sensibilite": [
     "Données personnelles",
     "Confidentiel"
    ],
    "proprietaire": "ACT-003"
   }
  },
  {
   "id": "ACF-009",
   "famille": "actif",
   "nom": "Composants pré-entraînés",
   "description": "Modèles ou briques tiers réutilisés pour construire le système.",
   "source": "AI Act art. 15§5",
   "proprietes": {
    "type": "Composant pré-entraîné",
    "etape": [
     "Conception",
     "Entraînement"
    ]
   }
  },
  {
   "id": "ACF-010",
   "famille": "actif",
   "nom": "Modèle d'IA à usage général",
   "description": "Modèle polyvalent intégrable dans de nombreux systèmes en aval.",
   "source": "AI Act art. 3",
   "proprietes": {
    "type": "Modèle GPAI",
    "etape": [
     "Entraînement",
     "Déploiement"
    ],
    "sensibilite": [
     "Propriété intellectuelle"
    ]
   }
  },
  {
   "id": "ACF-011",
   "famille": "actif",
   "nom": "Sorties et contenus générés",
   "description": "Prédictions, recommandations, décisions ou contenus produits par le système.",
   "source": "AI Act art. 3 et 50",
   "proprietes": {
    "type": "Sorties générées",
    "etape": [
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "ACF-012",
   "famille": "actif",
   "nom": "Agent IA et outils",
   "description": "Agent autonome, ses outils, sa mémoire et ses accès délégués.",
   "source": "MITRE ATLAS",
   "proprietes": {
    "type": "Agent ou outil",
    "etape": [
     "Exploitation et surveillance"
    ]
   }
  },
  {
   "id": "ACF-013",
   "famille": "actif",
   "nom": "Données RH et candidats",
   "description": "CV, évaluations, données salariales et dossiers du personnel et des candidats.",
   "source": "",
   "proprietes": {
    "type": "Données d'entrée",
    "etape": [
     "Données (collecte, préparation)",
     "Exploitation et surveillance"
    ],
    "sensibilite": [
     "Données personnelles",
     "Confidentiel"
    ],
    "criticite": "3 Élevée",
    "proprietaire": "ACT-004"
   }
  },
  {
   "id": "KPI-001",
   "famille": "pilotage",
   "nom": "Taux de couverture des exigences",
   "description": "Part des exigences du socle couvertes par au moins une mesure.",
   "source": "",
   "proprietes": {
    "composante": "Couverture des exigences",
    "evaluation": "Score",
    "unite": "%",
    "cible": "100 %",
    "frequence": "Trimestrielle",
    "sens": "À la hausse"
   }
  },
  {
   "id": "KPI-002",
   "famille": "pilotage",
   "nom": "Mesures en retard",
   "description": "Nombre de mesures dont l'échéance de mise en œuvre est dépassée.",
   "source": "",
   "proprietes": {
    "composante": "Gestion des risques",
    "evaluation": "Suivi",
    "unite": "Nombre",
    "cible": "0",
    "frequence": "Mensuelle",
    "sens": "À la baisse"
   }
  },
  {
   "id": "KPI-003",
   "famille": "pilotage",
   "nom": "Incidents IA",
   "description": "Nombre d'incidents de sécurité liés à l'IA sur la période.",
   "source": "",
   "proprietes": {
    "composante": "Incidents",
    "evaluation": "Suivi",
    "unite": "Nombre",
    "frequence": "Mensuelle",
    "sens": "À la baisse"
   }
  },
  {
   "id": "KPI-004",
   "famille": "pilotage",
   "nom": "Délai de notification des incidents graves",
   "description": "Jours entre la connaissance d'un incident grave et sa notification (cible : 15 jours au plus).",
   "source": "",
   "proprietes": {
    "composante": "Incidents",
    "evaluation": "Palier",
    "unite": "Jours",
    "cible": "≤ 15 jours (AI Act art. 73)",
    "frequence": "Continue",
    "sens": "À la baisse"
   }
  },
  {
   "id": "KPI-005",
   "famille": "pilotage",
   "nom": "Durée de conservation des journaux",
   "description": "Durée effective de conservation des journaux (cible : au moins six mois).",
   "source": "",
   "proprietes": {
    "composante": "Couverture des exigences",
    "evaluation": "Palier",
    "unite": "Jours",
    "cible": "≥ 6 mois (AI Act art. 26§6)",
    "frequence": "Trimestrielle",
    "sens": "À la hausse"
   }
  },
  {
   "id": "KPI-006",
   "famille": "pilotage",
   "nom": "Part du personnel formé à l'IA",
   "description": "Pourcentage des personnes concernées ayant suivi la formation à la maîtrise de l'IA.",
   "source": "",
   "proprietes": {
    "composante": "Maîtrise de l'IA",
    "evaluation": "Suivi",
    "unite": "%",
    "cible": "100 %",
    "frequence": "Trimestrielle",
    "sens": "À la hausse"
   }
  },
  {
   "id": "KPI-007",
   "famille": "pilotage",
   "nom": "Couverture des tests adverses",
   "description": "Part des scénarios d'attaque identifiés effectivement testés.",
   "source": "",
   "proprietes": {
    "composante": "Tests adverses",
    "evaluation": "Score",
    "unite": "%",
    "frequence": "Trimestrielle",
    "sens": "À la hausse"
   }
  },
  {
   "id": "KPI-008",
   "famille": "pilotage",
   "nom": "Taux de sorties revues par un humain",
   "description": "Part des décisions sensibles vérifiées par un superviseur humain.",
   "source": "",
   "proprietes": {
    "composante": "Contrôle humain",
    "evaluation": "Suivi",
    "unite": "%",
    "frequence": "Mensuelle",
    "sens": "À la hausse"
   }
  },
  {
   "id": "KPI-009",
   "famille": "pilotage",
   "nom": "Écart d'exactitude mesurée / déclarée",
   "description": "Différence entre l'exactitude observée en production et celle déclarée dans la notice.",
   "source": "",
   "proprietes": {
    "composante": "Gestion des risques",
    "evaluation": "Palier",
    "unite": "%",
    "frequence": "Mensuelle",
    "sens": "À la baisse"
   }
  }
 ],
 "relations": [
  {
   "source": "SOC-AIA-4",
   "relation": "prescrit",
   "cible": "MES-013",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur",
     "Déployeur"
    ],
    "echeance": "2 févr. 2025",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-9",
   "relation": "prescrit",
   "cible": "MES-005",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-9",
   "relation": "prescrit",
   "cible": "MES-016",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-003",
   "relation": "prescrit",
   "cible": "MES-001",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-004",
   "relation": "prescrit",
   "cible": "MES-002",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "EVR-001",
   "relation": "menace",
   "cible": "ACF-001",
   "proprietes": {
    "propriete_atteinte": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "EVR-001",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {
    "propriete_atteinte": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "EVR-002",
   "relation": "menace",
   "cible": "ACF-003",
   "proprietes": {
    "propriete_atteinte": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "EVR-002",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {
    "propriete_atteinte": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "EVR-003",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "source": "EVR-003",
   "relation": "menace",
   "cible": "ACF-004",
   "proprietes": {
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "source": "MES-001",
   "relation": "atténue",
   "cible": "EVR-002",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-002",
   "relation": "atténue",
   "cible": "EVR-001",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-003",
   "relation": "atténue",
   "cible": "EVR-001",
   "proprietes": {
    "fonction": [
     "Détective",
     "Corrective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-003",
   "relation": "atténue",
   "cible": "EVR-002",
   "proprietes": {
    "fonction": [
     "Détective",
     "Corrective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-004",
   "relation": "atténue",
   "cible": "EVR-003",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-001",
   "relation": "protège",
   "cible": "ACF-003",
   "proprietes": {
    "propriete": [
     "Intégrité",
     "Confidentialité"
    ]
   }
  },
  {
   "source": "MES-002",
   "relation": "protège",
   "cible": "ACF-001",
   "proprietes": {
    "propriete": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "MES-003",
   "relation": "protège",
   "cible": "ACF-002",
   "proprietes": {
    "propriete": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "MES-004",
   "relation": "protège",
   "cible": "ACF-004",
   "proprietes": {
    "propriete": [
     "Disponibilité",
     "Confidentialité"
    ]
   }
  },
  {
   "source": "MES-004",
   "relation": "protège",
   "cible": "ACF-005",
   "proprietes": {
    "propriete": [
     "Disponibilité",
     "Confidentialité"
    ]
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-002",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-003",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-003",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-003",
   "relation": "met en œuvre",
   "cible": "MES-001",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-003",
   "relation": "met en œuvre",
   "cible": "MES-004",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-004",
   "relation": "met en œuvre",
   "cible": "MES-002",
   "proprietes": {
    "role": "Consulté"
   }
  },
  {
   "source": "ACT-005",
   "relation": "met en œuvre",
   "cible": "MES-002",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "KPI-001",
   "relation": "évalue",
   "cible": "MES-001",
   "proprietes": {
    "mode": "Score",
    "frequence": "Trimestrielle"
   }
  },
  {
   "source": "KPI-001",
   "relation": "évalue",
   "cible": "MES-002",
   "proprietes": {
    "mode": "Score",
    "frequence": "Trimestrielle"
   }
  },
  {
   "source": "KPI-001",
   "relation": "évalue",
   "cible": "MES-003",
   "proprietes": {
    "mode": "Score",
    "frequence": "Trimestrielle"
   }
  },
  {
   "source": "KPI-001",
   "relation": "évalue",
   "cible": "MES-004",
   "proprietes": {
    "mode": "Score",
    "frequence": "Trimestrielle"
   }
  },
  {
   "source": "KPI-002",
   "relation": "évalue",
   "cible": "MES-001",
   "proprietes": {
    "mode": "Suivi",
    "frequence": "Mensuelle"
   }
  },
  {
   "source": "KPI-002",
   "relation": "évalue",
   "cible": "MES-002",
   "proprietes": {
    "mode": "Suivi",
    "frequence": "Mensuelle"
   }
  },
  {
   "source": "KPI-003",
   "relation": "évalue",
   "cible": "MES-003",
   "proprietes": {
    "mode": "Suivi",
    "frequence": "Mensuelle"
   }
  },
  {
   "source": "KPI-003",
   "relation": "évalue",
   "cible": "MES-004",
   "proprietes": {
    "mode": "Suivi",
    "frequence": "Mensuelle"
   }
  },
  {
   "source": "SOC-AIA-10.2",
   "relation": "prescrit",
   "cible": "MES-002",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-10.2",
   "relation": "prescrit",
   "cible": "MES-006",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-10.3",
   "relation": "prescrit",
   "cible": "MES-007",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-11",
   "relation": "prescrit",
   "cible": "MES-008",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-12",
   "relation": "prescrit",
   "cible": "MES-009",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-13",
   "relation": "prescrit",
   "cible": "MES-011",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-14",
   "relation": "prescrit",
   "cible": "MES-003",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-14",
   "relation": "prescrit",
   "cible": "MES-012",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-15.1",
   "relation": "prescrit",
   "cible": "MES-001",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-15.1",
   "relation": "prescrit",
   "cible": "MES-016",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-15.3",
   "relation": "prescrit",
   "cible": "MES-014",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-15.4",
   "relation": "prescrit",
   "cible": "MES-015",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-15.4",
   "relation": "prescrit",
   "cible": "MES-028",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-15.5",
   "relation": "prescrit",
   "cible": "MES-001",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-15.5",
   "relation": "prescrit",
   "cible": "MES-002",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-15.5",
   "relation": "prescrit",
   "cible": "MES-004",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-15.5",
   "relation": "prescrit",
   "cible": "MES-016",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-15.5",
   "relation": "prescrit",
   "cible": "MES-017",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-17",
   "relation": "prescrit",
   "cible": "MES-018",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-26.2",
   "relation": "prescrit",
   "cible": "MES-003",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Déployeur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-26.2",
   "relation": "prescrit",
   "cible": "MES-027",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Déployeur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-26.4",
   "relation": "prescrit",
   "cible": "MES-026",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Déployeur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-26.5",
   "relation": "prescrit",
   "cible": "MES-021",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Déployeur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-26.5",
   "relation": "prescrit",
   "cible": "MES-020",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Déployeur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-26.6",
   "relation": "prescrit",
   "cible": "MES-010",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Déployeur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-27",
   "relation": "prescrit",
   "cible": "MES-024",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Déployeur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-50.1",
   "relation": "prescrit",
   "cible": "MES-022",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-50.2",
   "relation": "prescrit",
   "cible": "MES-023",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-50.4",
   "relation": "prescrit",
   "cible": "MES-023",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Déployeur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-55.1a",
   "relation": "prescrit",
   "cible": "MES-016",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur de modèle GPAI"
    ],
    "echeance": "2 août 2025",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-55.1c",
   "relation": "prescrit",
   "cible": "MES-020",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur de modèle GPAI"
    ],
    "echeance": "2 août 2025",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-55.1d",
   "relation": "prescrit",
   "cible": "MES-025",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur de modèle GPAI"
    ],
    "echeance": "2 août 2025",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-72",
   "relation": "prescrit",
   "cible": "MES-019",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-73",
   "relation": "prescrit",
   "cible": "MES-020",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "EVR-001",
   "relation": "menace",
   "cible": "ACF-006",
   "proprietes": {
    "propriete_atteinte": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "EVR-004",
   "relation": "menace",
   "cible": "ACF-009",
   "proprietes": {
    "propriete_atteinte": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "EVR-004",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {
    "propriete_atteinte": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "EVR-005",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {
    "propriete_atteinte": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "EVR-006",
   "relation": "menace",
   "cible": "ACF-001",
   "proprietes": {
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "source": "EVR-006",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "source": "EVR-007",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {
    "propriete_atteinte": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "EVR-008",
   "relation": "menace",
   "cible": "ACF-001",
   "proprietes": {}
  },
  {
   "source": "EVR-008",
   "relation": "menace",
   "cible": "ACF-011",
   "proprietes": {}
  },
  {
   "source": "EVR-009",
   "relation": "menace",
   "cible": "ACF-001",
   "proprietes": {}
  },
  {
   "source": "EVR-009",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-010",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {
    "propriete_atteinte": [
     "Disponibilité",
     "Intégrité"
    ]
   }
  },
  {
   "source": "EVR-010",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {
    "propriete_atteinte": [
     "Disponibilité",
     "Intégrité"
    ]
   }
  },
  {
   "source": "EVR-011",
   "relation": "menace",
   "cible": "ACF-011",
   "proprietes": {}
  },
  {
   "source": "EVR-012",
   "relation": "menace",
   "cible": "ACF-011",
   "proprietes": {}
  },
  {
   "source": "EVR-013",
   "relation": "menace",
   "cible": "ACF-011",
   "proprietes": {}
  },
  {
   "source": "MES-001",
   "relation": "atténue",
   "cible": "EVR-005",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-003",
   "relation": "atténue",
   "cible": "EVR-010",
   "proprietes": {
    "fonction": [
     "Détective",
     "Corrective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-004",
   "relation": "atténue",
   "cible": "EVR-006",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-005",
   "relation": "atténue",
   "cible": "EVR-010",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-005",
   "relation": "atténue",
   "cible": "EVR-013",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-006",
   "relation": "atténue",
   "cible": "EVR-008",
   "proprietes": {
    "fonction": [
     "Détective",
     "Corrective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-007",
   "relation": "atténue",
   "cible": "EVR-008",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-007",
   "relation": "atténue",
   "cible": "EVR-001",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-009",
   "relation": "atténue",
   "cible": "EVR-010",
   "proprietes": {
    "fonction": [
     "Détective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-011",
   "relation": "atténue",
   "cible": "EVR-011",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-012",
   "relation": "atténue",
   "cible": "EVR-010",
   "proprietes": {
    "fonction": [
     "Corrective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-013",
   "relation": "atténue",
   "cible": "EVR-011",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-014",
   "relation": "atténue",
   "cible": "EVR-011",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-015",
   "relation": "atténue",
   "cible": "EVR-010",
   "proprietes": {
    "fonction": [
     "Corrective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-016",
   "relation": "atténue",
   "cible": "EVR-002",
   "proprietes": {
    "fonction": [
     "Détective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-016",
   "relation": "atténue",
   "cible": "EVR-005",
   "proprietes": {
    "fonction": [
     "Détective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-016",
   "relation": "atténue",
   "cible": "EVR-007",
   "proprietes": {
    "fonction": [
     "Détective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-017",
   "relation": "atténue",
   "cible": "EVR-004",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-018",
   "relation": "atténue",
   "cible": "EVR-010",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-019",
   "relation": "atténue",
   "cible": "EVR-009",
   "proprietes": {
    "fonction": [
     "Détective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-019",
   "relation": "atténue",
   "cible": "EVR-010",
   "proprietes": {
    "fonction": [
     "Détective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-021",
   "relation": "atténue",
   "cible": "EVR-009",
   "proprietes": {
    "fonction": [
     "Détective",
     "Corrective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-021",
   "relation": "atténue",
   "cible": "EVR-010",
   "proprietes": {
    "fonction": [
     "Détective",
     "Corrective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-022",
   "relation": "atténue",
   "cible": "EVR-012",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-023",
   "relation": "atténue",
   "cible": "EVR-012",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-024",
   "relation": "atténue",
   "cible": "EVR-013",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-025",
   "relation": "atténue",
   "cible": "EVR-003",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-025",
   "relation": "atténue",
   "cible": "EVR-006",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-026",
   "relation": "atténue",
   "cible": "EVR-008",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-027",
   "relation": "atténue",
   "cible": "EVR-011",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-028",
   "relation": "atténue",
   "cible": "EVR-009",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-001",
   "relation": "protège",
   "cible": "ACF-004",
   "proprietes": {
    "propriete": [
     "Intégrité",
     "Confidentialité"
    ]
   }
  },
  {
   "source": "MES-007",
   "relation": "protège",
   "cible": "ACF-001",
   "proprietes": {
    "propriete": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "MES-007",
   "relation": "protège",
   "cible": "ACF-006",
   "proprietes": {
    "propriete": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "MES-008",
   "relation": "protège",
   "cible": "ACF-002",
   "proprietes": {
    "propriete": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "MES-010",
   "relation": "protège",
   "cible": "ACF-008",
   "proprietes": {
    "propriete": [
     "Intégrité",
     "Disponibilité"
    ]
   }
  },
  {
   "source": "MES-016",
   "relation": "protège",
   "cible": "ACF-002",
   "proprietes": {
    "propriete": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "MES-016",
   "relation": "protège",
   "cible": "ACF-010",
   "proprietes": {
    "propriete": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "MES-017",
   "relation": "protège",
   "cible": "ACF-009",
   "proprietes": {
    "propriete": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "MES-023",
   "relation": "protège",
   "cible": "ACF-011",
   "proprietes": {
    "propriete": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "MES-025",
   "relation": "protège",
   "cible": "ACF-002",
   "proprietes": {
    "propriete": [
     "Confidentialité",
     "Intégrité",
     "Disponibilité"
    ]
   }
  },
  {
   "source": "MES-025",
   "relation": "protège",
   "cible": "ACF-005",
   "proprietes": {
    "propriete": [
     "Confidentialité",
     "Intégrité",
     "Disponibilité"
    ]
   }
  },
  {
   "source": "MES-025",
   "relation": "protège",
   "cible": "ACF-010",
   "proprietes": {
    "propriete": [
     "Confidentialité",
     "Intégrité",
     "Disponibilité"
    ]
   }
  },
  {
   "source": "MES-026",
   "relation": "protège",
   "cible": "ACF-007",
   "proprietes": {
    "propriete": [
     "Intégrité"
    ]
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-005",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-006",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-007",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-008",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-009",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-011",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-013",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-014",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-015",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-016",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-017",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-018",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-019",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-020",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-022",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-023",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-028",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-010",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-013",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-020",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-021",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-023",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-024",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-026",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-027",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-009",
   "relation": "met en œuvre",
   "cible": "MES-016",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-009",
   "relation": "met en œuvre",
   "cible": "MES-020",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-009",
   "relation": "met en œuvre",
   "cible": "MES-025",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-010",
   "relation": "met en œuvre",
   "cible": "MES-003",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-010",
   "relation": "met en œuvre",
   "cible": "MES-012",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-003",
   "relation": "met en œuvre",
   "cible": "MES-009",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-003",
   "relation": "met en œuvre",
   "cible": "MES-025",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-004",
   "relation": "met en œuvre",
   "cible": "MES-024",
   "proprietes": {
    "role": "Consulté"
   }
  },
  {
   "source": "ACT-005",
   "relation": "met en œuvre",
   "cible": "MES-006",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-005",
   "relation": "met en œuvre",
   "cible": "MES-007",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "KPI-001",
   "relation": "évalue",
   "cible": "MES-005",
   "proprietes": {
    "mode": "Score",
    "frequence": "Trimestrielle"
   }
  },
  {
   "source": "KPI-001",
   "relation": "évalue",
   "cible": "MES-018",
   "proprietes": {
    "mode": "Score",
    "frequence": "Trimestrielle"
   }
  },
  {
   "source": "KPI-003",
   "relation": "évalue",
   "cible": "MES-019",
   "proprietes": {
    "mode": "Suivi",
    "frequence": "Mensuelle"
   }
  },
  {
   "source": "KPI-004",
   "relation": "évalue",
   "cible": "MES-020",
   "proprietes": {
    "mode": "Palier",
    "frequence": "Continue"
   }
  },
  {
   "source": "KPI-005",
   "relation": "évalue",
   "cible": "MES-010",
   "proprietes": {
    "mode": "Palier",
    "frequence": "Trimestrielle"
   }
  },
  {
   "source": "KPI-006",
   "relation": "évalue",
   "cible": "MES-013",
   "proprietes": {
    "mode": "Suivi",
    "frequence": "Trimestrielle"
   }
  },
  {
   "source": "KPI-007",
   "relation": "évalue",
   "cible": "MES-016",
   "proprietes": {
    "mode": "Score",
    "frequence": "Trimestrielle"
   }
  },
  {
   "source": "KPI-008",
   "relation": "évalue",
   "cible": "MES-003",
   "proprietes": {
    "mode": "Suivi",
    "frequence": "Mensuelle"
   }
  },
  {
   "source": "KPI-009",
   "relation": "évalue",
   "cible": "MES-014",
   "proprietes": {
    "mode": "Palier",
    "frequence": "Mensuelle"
   }
  },
  {
   "source": "MES-AML-M0000",
   "relation": "atténue",
   "cible": "EVR-AML-T0005",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0000",
   "relation": "atténue",
   "cible": "EVR-AML-T0069",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0000",
   "relation": "atténue",
   "cible": "EVR-AML-T0084",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0000",
   "relation": "atténue",
   "cible": "EVR-AML-T0122",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0001",
   "relation": "atténue",
   "cible": "EVR-AML-T0005",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0001",
   "relation": "atténue",
   "cible": "EVR-AML-T0020",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0001",
   "relation": "atténue",
   "cible": "EVR-AML-T0035",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0001",
   "relation": "atténue",
   "cible": "EVR-AML-T0048",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0002",
   "relation": "atténue",
   "cible": "EVR-AML-T0005",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0002",
   "relation": "atténue",
   "cible": "EVR-AML-T0013",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0002",
   "relation": "atténue",
   "cible": "EVR-AML-T0014",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0002",
   "relation": "atténue",
   "cible": "EVR-AML-T0042",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0002",
   "relation": "atténue",
   "cible": "EVR-AML-T0043",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0002",
   "relation": "atténue",
   "cible": "EVR-AML-T0063",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0002",
   "relation": "atténue",
   "cible": "EVR-AML-T0137",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0002",
   "relation": "atténue",
   "cible": "EVR-AML-T0144",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0003",
   "relation": "atténue",
   "cible": "EVR-AML-T0015",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0003",
   "relation": "atténue",
   "cible": "EVR-AML-T0031",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0003",
   "relation": "atténue",
   "cible": "EVR-AML-T0043",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0005",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0013",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0014",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0024",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0029",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0034",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0042",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0043",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0046",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0048",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0062",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0137",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0140",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0004",
   "relation": "atténue",
   "cible": "EVR-AML-T0144",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0007",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0010",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0012",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0018",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0020",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0025",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0035",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0042",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0043",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0044",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0048",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0069",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0112",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0120",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0126",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0005",
   "relation": "atténue",
   "cible": "EVR-AML-T0147",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0006",
   "relation": "atténue",
   "cible": "EVR-AML-T0014",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0006",
   "relation": "atténue",
   "cible": "EVR-AML-T0015",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0006",
   "relation": "atténue",
   "cible": "EVR-AML-T0031",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0006",
   "relation": "atténue",
   "cible": "EVR-AML-T0043",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0007",
   "relation": "atténue",
   "cible": "EVR-AML-T0010",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0007",
   "relation": "atténue",
   "cible": "EVR-AML-T0020",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0007",
   "relation": "atténue",
   "cible": "EVR-AML-T0059",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0007",
   "relation": "atténue",
   "cible": "EVR-AML-T0145",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0007",
   "relation": "atténue",
   "cible": "EVR-AML-T0147",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0008",
   "relation": "atténue",
   "cible": "EVR-AML-T0010",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0008",
   "relation": "atténue",
   "cible": "EVR-AML-T0015",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0008",
   "relation": "atténue",
   "cible": "EVR-AML-T0018",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0008",
   "relation": "atténue",
   "cible": "EVR-AML-T0020",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0008",
   "relation": "atténue",
   "cible": "EVR-AML-T0043",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0008",
   "relation": "atténue",
   "cible": "EVR-AML-T0051",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0008",
   "relation": "atténue",
   "cible": "EVR-AML-T0054",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0008",
   "relation": "atténue",
   "cible": "EVR-AML-T0085",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0008",
   "relation": "atténue",
   "cible": "EVR-AML-T0129",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0008",
   "relation": "atténue",
   "cible": "EVR-AML-T0137",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0008",
   "relation": "atténue",
   "cible": "EVR-AML-T0145",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0008",
   "relation": "atténue",
   "cible": "EVR-AML-T0147",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0009",
   "relation": "atténue",
   "cible": "EVR-AML-T0015",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0009",
   "relation": "atténue",
   "cible": "EVR-AML-T0041",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0009",
   "relation": "atténue",
   "cible": "EVR-AML-T0088",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0010",
   "relation": "atténue",
   "cible": "EVR-AML-T0015",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0010",
   "relation": "atténue",
   "cible": "EVR-AML-T0031",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0010",
   "relation": "atténue",
   "cible": "EVR-AML-T0043",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0011",
   "relation": "atténue",
   "cible": "EVR-AML-T0011",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0011",
   "relation": "atténue",
   "cible": "EVR-AML-T0050",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0011",
   "relation": "atténue",
   "cible": "EVR-AML-T0074",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0011",
   "relation": "atténue",
   "cible": "EVR-AML-T0090",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0011",
   "relation": "atténue",
   "cible": "EVR-AML-T0119",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0011",
   "relation": "atténue",
   "cible": "EVR-AML-T0142",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0012",
   "relation": "atténue",
   "cible": "EVR-AML-T0007",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0012",
   "relation": "atténue",
   "cible": "EVR-AML-T0035",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0012",
   "relation": "atténue",
   "cible": "EVR-AML-T0048",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0012",
   "relation": "atténue",
   "cible": "EVR-AML-T0063",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0013",
   "relation": "atténue",
   "cible": "EVR-AML-T0010",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0013",
   "relation": "atténue",
   "cible": "EVR-AML-T0011",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0013",
   "relation": "atténue",
   "cible": "EVR-AML-T0018",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0013",
   "relation": "atténue",
   "cible": "EVR-AML-T0103",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0013",
   "relation": "atténue",
   "cible": "EVR-AML-T0142",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0013",
   "relation": "atténue",
   "cible": "EVR-AML-T0148",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0014",
   "relation": "atténue",
   "cible": "EVR-AML-T0010",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0014",
   "relation": "atténue",
   "cible": "EVR-AML-T0011",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0014",
   "relation": "atténue",
   "cible": "EVR-AML-T0018",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0014",
   "relation": "atténue",
   "cible": "EVR-AML-T0020",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0014",
   "relation": "atténue",
   "cible": "EVR-AML-T0109",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0014",
   "relation": "atténue",
   "cible": "EVR-AML-T0148",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0015",
   "relation": "atténue",
   "cible": "EVR-AML-T0015",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0015",
   "relation": "atténue",
   "cible": "EVR-AML-T0029",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0015",
   "relation": "atténue",
   "cible": "EVR-AML-T0031",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0015",
   "relation": "atténue",
   "cible": "EVR-AML-T0043",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0016",
   "relation": "atténue",
   "cible": "EVR-AML-T0011",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0016",
   "relation": "atténue",
   "cible": "EVR-AML-T0106",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0016",
   "relation": "atténue",
   "cible": "EVR-AML-T0107",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0016",
   "relation": "atténue",
   "cible": "EVR-AML-T0119",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0016",
   "relation": "atténue",
   "cible": "EVR-AML-T0122",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0017",
   "relation": "atténue",
   "cible": "EVR-AML-T0010",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0017",
   "relation": "atténue",
   "cible": "EVR-AML-T0035",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0017",
   "relation": "atténue",
   "cible": "EVR-AML-T0043",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0017",
   "relation": "atténue",
   "cible": "EVR-AML-T0044",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0017",
   "relation": "atténue",
   "cible": "EVR-AML-T0048",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0017",
   "relation": "atténue",
   "cible": "EVR-AML-T0063",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0018",
   "relation": "atténue",
   "cible": "EVR-AML-T0011",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0018",
   "relation": "atténue",
   "cible": "EVR-AML-T0052",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0005",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0012",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0024",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0029",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0034",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0040",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0042",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0043",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0046",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0048",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0051",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0063",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0069",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0091",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0096",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0136",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0019",
   "relation": "atténue",
   "cible": "EVR-AML-T0144",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0051",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0054",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0061",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0062",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0067",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0068",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0069",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0070",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0071",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0077",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0078",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0080",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0082",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0085",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0086",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0094",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0099",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0100",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0102",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0108",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0110",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0112",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0129",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0130",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0136",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0137",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0020",
   "relation": "atténue",
   "cible": "EVR-AML-T0145",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0021",
   "relation": "atténue",
   "cible": "EVR-AML-T0051",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0021",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0021",
   "relation": "atténue",
   "cible": "EVR-AML-T0054",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0021",
   "relation": "atténue",
   "cible": "EVR-AML-T0061",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0021",
   "relation": "atténue",
   "cible": "EVR-AML-T0062",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0021",
   "relation": "atténue",
   "cible": "EVR-AML-T0085",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0021",
   "relation": "atténue",
   "cible": "EVR-AML-T0100",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0022",
   "relation": "atténue",
   "cible": "EVR-AML-T0051",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0022",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0022",
   "relation": "atténue",
   "cible": "EVR-AML-T0054",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0022",
   "relation": "atténue",
   "cible": "EVR-AML-T0061",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0022",
   "relation": "atténue",
   "cible": "EVR-AML-T0062",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0022",
   "relation": "atténue",
   "cible": "EVR-AML-T0085",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0022",
   "relation": "atténue",
   "cible": "EVR-AML-T0102",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0022",
   "relation": "atténue",
   "cible": "EVR-AML-T0145",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0023",
   "relation": "atténue",
   "cible": "EVR-AML-T0010",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0023",
   "relation": "atténue",
   "cible": "EVR-AML-T0018",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0023",
   "relation": "atténue",
   "cible": "EVR-AML-T0020",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0023",
   "relation": "atténue",
   "cible": "EVR-AML-T0109",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0023",
   "relation": "atténue",
   "cible": "EVR-AML-T0147",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0005",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0024",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0040",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0047",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0051",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0085",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0086",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0101",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0108",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0112",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0114",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0120",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0137",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0138",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0140",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0024",
   "relation": "atténue",
   "cible": "EVR-AML-T0141",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0025",
   "relation": "atténue",
   "cible": "EVR-AML-T0010",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0025",
   "relation": "atténue",
   "cible": "EVR-AML-T0020",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0025",
   "relation": "atténue",
   "cible": "EVR-AML-T0059",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0025",
   "relation": "atténue",
   "cible": "EVR-AML-T0074",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0025",
   "relation": "atténue",
   "cible": "EVR-AML-T0145",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0025",
   "relation": "atténue",
   "cible": "EVR-AML-T0147",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0026",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0026",
   "relation": "atténue",
   "cible": "EVR-AML-T0082",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0026",
   "relation": "atténue",
   "cible": "EVR-AML-T0085",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0026",
   "relation": "atténue",
   "cible": "EVR-AML-T0086",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0026",
   "relation": "atténue",
   "cible": "EVR-AML-T0101",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0026",
   "relation": "atténue",
   "cible": "EVR-AML-T0118",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0026",
   "relation": "atténue",
   "cible": "EVR-AML-T0121",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0026",
   "relation": "atténue",
   "cible": "EVR-AML-T0138",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0026",
   "relation": "atténue",
   "cible": "EVR-AML-T0143",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0027",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0027",
   "relation": "atténue",
   "cible": "EVR-AML-T0082",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0027",
   "relation": "atténue",
   "cible": "EVR-AML-T0085",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0027",
   "relation": "atténue",
   "cible": "EVR-AML-T0086",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0027",
   "relation": "atténue",
   "cible": "EVR-AML-T0101",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0027",
   "relation": "atténue",
   "cible": "EVR-AML-T0118",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0027",
   "relation": "atténue",
   "cible": "EVR-AML-T0121",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0027",
   "relation": "atténue",
   "cible": "EVR-AML-T0138",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0027",
   "relation": "atténue",
   "cible": "EVR-AML-T0143",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0028",
   "relation": "atténue",
   "cible": "EVR-AML-T0048",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0028",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0028",
   "relation": "atténue",
   "cible": "EVR-AML-T0085",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0028",
   "relation": "atténue",
   "cible": "EVR-AML-T0086",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0028",
   "relation": "atténue",
   "cible": "EVR-AML-T0101",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0028",
   "relation": "atténue",
   "cible": "EVR-AML-T0118",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0028",
   "relation": "atténue",
   "cible": "EVR-AML-T0121",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0028",
   "relation": "atténue",
   "cible": "EVR-AML-T0124",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0028",
   "relation": "atténue",
   "cible": "EVR-AML-T0136",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0028",
   "relation": "atténue",
   "cible": "EVR-AML-T0138",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0028",
   "relation": "atténue",
   "cible": "EVR-AML-T0143",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0029",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0029",
   "relation": "atténue",
   "cible": "EVR-AML-T0086",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0029",
   "relation": "atténue",
   "cible": "EVR-AML-T0101",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0029",
   "relation": "atténue",
   "cible": "EVR-AML-T0124",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0029",
   "relation": "atténue",
   "cible": "EVR-AML-T0138",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0030",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0030",
   "relation": "atténue",
   "cible": "EVR-AML-T0086",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0030",
   "relation": "atténue",
   "cible": "EVR-AML-T0101",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0030",
   "relation": "atténue",
   "cible": "EVR-AML-T0143",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0031",
   "relation": "atténue",
   "cible": "EVR-AML-T0080",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0032",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0032",
   "relation": "atténue",
   "cible": "EVR-AML-T0085",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0032",
   "relation": "atténue",
   "cible": "EVR-AML-T0086",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0032",
   "relation": "atténue",
   "cible": "EVR-AML-T0098",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0032",
   "relation": "atténue",
   "cible": "EVR-AML-T0118",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0032",
   "relation": "atténue",
   "cible": "EVR-AML-T0121",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0032",
   "relation": "atténue",
   "cible": "EVR-AML-T0124",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0032",
   "relation": "atténue",
   "cible": "EVR-AML-T0138",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0032",
   "relation": "atténue",
   "cible": "EVR-AML-T0143",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0033",
   "relation": "atténue",
   "cible": "EVR-AML-T0051",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0033",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0033",
   "relation": "atténue",
   "cible": "EVR-AML-T0086",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0033",
   "relation": "atténue",
   "cible": "EVR-AML-T0143",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0034",
   "relation": "atténue",
   "cible": "EVR-AML-T0015",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0034",
   "relation": "atténue",
   "cible": "EVR-AML-T0052",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0034",
   "relation": "atténue",
   "cible": "EVR-AML-T0088",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0010",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0015",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0018",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0020",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0024",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0029",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0034",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0051",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0054",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0068",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0070",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0080",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0081",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0085",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0137",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0145",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0035",
   "relation": "atténue",
   "cible": "EVR-AML-T0147",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0036",
   "relation": "atténue",
   "cible": "EVR-AML-T0029",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0036",
   "relation": "atténue",
   "cible": "EVR-AML-T0034",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0036",
   "relation": "atténue",
   "cible": "EVR-AML-T0124",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0037",
   "relation": "atténue",
   "cible": "EVR-AML-T0117",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0037",
   "relation": "atténue",
   "cible": "EVR-AML-T0118",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0037",
   "relation": "atténue",
   "cible": "EVR-AML-T0121",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0037",
   "relation": "atténue",
   "cible": "EVR-AML-T0124",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0038",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0038",
   "relation": "atténue",
   "cible": "EVR-AML-T0117",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0038",
   "relation": "atténue",
   "cible": "EVR-AML-T0118",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0038",
   "relation": "atténue",
   "cible": "EVR-AML-T0124",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0039",
   "relation": "atténue",
   "cible": "EVR-AML-T0040",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0039",
   "relation": "atténue",
   "cible": "EVR-AML-T0049",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0039",
   "relation": "atténue",
   "cible": "EVR-AML-T0084",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0039",
   "relation": "atténue",
   "cible": "EVR-AML-T0093",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0039",
   "relation": "atténue",
   "cible": "EVR-AML-T0117",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0039",
   "relation": "atténue",
   "cible": "EVR-AML-T0122",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0039",
   "relation": "atténue",
   "cible": "EVR-AML-T0126",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0039",
   "relation": "atténue",
   "cible": "EVR-AML-T0132",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0039",
   "relation": "atténue",
   "cible": "EVR-AML-T0133",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0040",
   "relation": "atténue",
   "cible": "EVR-AML-T0005",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0040",
   "relation": "atténue",
   "cible": "EVR-AML-T0042",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0040",
   "relation": "atténue",
   "cible": "EVR-AML-T0043",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0040",
   "relation": "atténue",
   "cible": "EVR-AML-T0135",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0040",
   "relation": "atténue",
   "cible": "EVR-AML-T0137",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0040",
   "relation": "atténue",
   "cible": "EVR-AML-T0144",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0041",
   "relation": "atténue",
   "cible": "EVR-AML-T0137",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0042",
   "relation": "atténue",
   "cible": "EVR-AML-T0010",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0042",
   "relation": "atténue",
   "cible": "EVR-AML-T0049",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0042",
   "relation": "atténue",
   "cible": "EVR-AML-T0073",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0042",
   "relation": "atténue",
   "cible": "EVR-AML-T0106",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0042",
   "relation": "atténue",
   "cible": "EVR-AML-T0107",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0042",
   "relation": "atténue",
   "cible": "EVR-AML-T0117",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0042",
   "relation": "atténue",
   "cible": "EVR-AML-T0119",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0042",
   "relation": "atténue",
   "cible": "EVR-AML-T0122",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0042",
   "relation": "atténue",
   "cible": "EVR-AML-T0124",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0042",
   "relation": "atténue",
   "cible": "EVR-AML-T0140",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0042",
   "relation": "atténue",
   "cible": "EVR-AML-T0141",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0043",
   "relation": "atténue",
   "cible": "EVR-AML-T0012",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0043",
   "relation": "atténue",
   "cible": "EVR-AML-T0072",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0043",
   "relation": "atténue",
   "cible": "EVR-AML-T0091",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0043",
   "relation": "atténue",
   "cible": "EVR-AML-T0118",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0043",
   "relation": "atténue",
   "cible": "EVR-AML-T0121",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0043",
   "relation": "atténue",
   "cible": "EVR-AML-T0125",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "MES-AML-M0043",
   "relation": "atténue",
   "cible": "EVR-AML-T0127",
   "proprietes": {
    "origine": "Correspondance officielle"
   }
  },
  {
   "source": "EVR-AML-T0020",
   "relation": "menace",
   "cible": "ACF-001",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0059",
   "relation": "menace",
   "cible": "ACF-001",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0137",
   "relation": "menace",
   "cible": "ACF-001",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0005",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0015",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0018",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0024",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0031",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0035",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0044",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0051",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0054",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0144",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0147",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0149",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0066",
   "relation": "menace",
   "cible": "ACF-003",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0070",
   "relation": "menace",
   "cible": "ACF-003",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0071",
   "relation": "menace",
   "cible": "ACF-003",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0082",
   "relation": "menace",
   "cible": "ACF-003",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0029",
   "relation": "menace",
   "cible": "ACF-004",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0034",
   "relation": "menace",
   "cible": "ACF-004",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0040",
   "relation": "menace",
   "cible": "ACF-004",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0046",
   "relation": "menace",
   "cible": "ACF-004",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0049",
   "relation": "menace",
   "cible": "ACF-004",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0096",
   "relation": "menace",
   "cible": "ACF-004",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0132",
   "relation": "menace",
   "cible": "ACF-004",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0090",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0105",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0112",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0151",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0152",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0153",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0092",
   "relation": "menace",
   "cible": "ACF-007",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0129",
   "relation": "menace",
   "cible": "ACF-007",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0010",
   "relation": "menace",
   "cible": "ACF-009",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0076",
   "relation": "menace",
   "cible": "ACF-009",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0109",
   "relation": "menace",
   "cible": "ACF-009",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0111",
   "relation": "menace",
   "cible": "ACF-009",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0119",
   "relation": "menace",
   "cible": "ACF-009",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0148",
   "relation": "menace",
   "cible": "ACF-009",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0067",
   "relation": "menace",
   "cible": "ACF-011",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0077",
   "relation": "menace",
   "cible": "ACF-011",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0088",
   "relation": "menace",
   "cible": "ACF-011",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0130",
   "relation": "menace",
   "cible": "ACF-011",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0135",
   "relation": "menace",
   "cible": "ACF-011",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0053",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0080",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0081",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0083",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0084",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0086",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0098",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0099",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0100",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0101",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0103",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0110",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0121",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0133",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0145",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "MES-001",
   "relation": "atténue",
   "cible": "EVR-AML-T0051",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-001",
   "relation": "atténue",
   "cible": "EVR-AML-T0054",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-001",
   "relation": "atténue",
   "cible": "EVR-AML-T0068",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-001",
   "relation": "atténue",
   "cible": "EVR-AML-T0093",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-002",
   "relation": "atténue",
   "cible": "EVR-AML-T0020",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-002",
   "relation": "atténue",
   "cible": "EVR-AML-T0059",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-004",
   "relation": "atténue",
   "cible": "EVR-AML-T0024",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-004",
   "relation": "atténue",
   "cible": "EVR-AML-T0029",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-004",
   "relation": "atténue",
   "cible": "EVR-AML-T0034",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-004",
   "relation": "atténue",
   "cible": "EVR-AML-T0046",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-007",
   "relation": "atténue",
   "cible": "EVR-AML-T0020",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-007",
   "relation": "atténue",
   "cible": "EVR-AML-T0059",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-009",
   "relation": "atténue",
   "cible": "EVR-AML-T0138",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-012",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-012",
   "relation": "atténue",
   "cible": "EVR-AML-T0101",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-016",
   "relation": "atténue",
   "cible": "EVR-AML-T0015",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-016",
   "relation": "atténue",
   "cible": "EVR-AML-T0051",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-016",
   "relation": "atténue",
   "cible": "EVR-AML-T0054",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-017",
   "relation": "atténue",
   "cible": "EVR-AML-T0010",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-017",
   "relation": "atténue",
   "cible": "EVR-AML-T0018",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-017",
   "relation": "atténue",
   "cible": "EVR-AML-T0147",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-017",
   "relation": "atténue",
   "cible": "EVR-AML-T0148",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-025",
   "relation": "atténue",
   "cible": "EVR-AML-T0025",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-025",
   "relation": "atténue",
   "cible": "EVR-AML-T0035",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-025",
   "relation": "atténue",
   "cible": "EVR-AML-T0044",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-025",
   "relation": "atténue",
   "cible": "EVR-AML-T0144",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-003",
   "relation": "atténue",
   "cible": "EVR-AML-T0053",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-003",
   "relation": "atténue",
   "cible": "EVR-AML-T0130",
   "proprietes": {
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "EVR-AML-T0065",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0146",
   "relation": "menace",
   "cible": "ACF-002",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0113",
   "relation": "menace",
   "cible": "ACF-004",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0036",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0037",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0055",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0075",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0089",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0097",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0150",
   "relation": "menace",
   "cible": "ACF-005",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0123",
   "relation": "menace",
   "cible": "ACF-009",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0131",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "EVR-AML-T0134",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {}
  },
  {
   "source": "ACT-011",
   "relation": "met en œuvre",
   "cible": "MES-029",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-011",
   "relation": "met en œuvre",
   "cible": "MES-030",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-011",
   "relation": "met en œuvre",
   "cible": "MES-041",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-011",
   "relation": "met en œuvre",
   "cible": "MES-042",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-012",
   "relation": "met en œuvre",
   "cible": "MES-031",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-012",
   "relation": "met en œuvre",
   "cible": "MES-033",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-012",
   "relation": "met en œuvre",
   "cible": "MES-039",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-012",
   "relation": "met en œuvre",
   "cible": "MES-040",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-003",
   "relation": "met en œuvre",
   "cible": "MES-032",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-003",
   "relation": "met en œuvre",
   "cible": "MES-037",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-003",
   "relation": "met en œuvre",
   "cible": "MES-039",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-005",
   "relation": "met en œuvre",
   "cible": "MES-034",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-005",
   "relation": "met en œuvre",
   "cible": "MES-035",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-005",
   "relation": "met en œuvre",
   "cible": "MES-036",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-005",
   "relation": "met en œuvre",
   "cible": "MES-044",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-005",
   "relation": "met en œuvre",
   "cible": "MES-045",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-033",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-035",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-001",
   "relation": "met en œuvre",
   "cible": "MES-038",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-038",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-043",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "MES-033",
   "relation": "atténue",
   "cible": "EVR-008",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-033",
   "relation": "atténue",
   "cible": "EVR-013",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-035",
   "relation": "atténue",
   "cible": "EVR-007",
   "proprietes": {
    "fonction": [
     "Détective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-035",
   "relation": "atténue",
   "cible": "EVR-010",
   "proprietes": {
    "fonction": [
     "Détective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-037",
   "relation": "atténue",
   "cible": "EVR-010",
   "proprietes": {
    "fonction": [
     "Corrective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-038",
   "relation": "atténue",
   "cible": "EVR-013",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-039",
   "relation": "atténue",
   "cible": "EVR-004",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-039",
   "relation": "atténue",
   "cible": "EVR-AML-T0010",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-042",
   "relation": "atténue",
   "cible": "EVR-010",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-044",
   "relation": "atténue",
   "cible": "EVR-010",
   "proprietes": {
    "fonction": [
     "Corrective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-045",
   "relation": "atténue",
   "cible": "EVR-011",
   "proprietes": {
    "fonction": [
     "Préventive",
     "Détective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-045",
   "relation": "atténue",
   "cible": "EVR-012",
   "proprietes": {
    "fonction": [
     "Préventive",
     "Détective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.2.2",
   "relation": "prescrit",
   "cible": "MES-029",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.2.3",
   "relation": "prescrit",
   "cible": "MES-029",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.2.4",
   "relation": "prescrit",
   "cible": "MES-029",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.2.4",
   "relation": "prescrit",
   "cible": "MES-041",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.3.2",
   "relation": "prescrit",
   "cible": "MES-030",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.3.3",
   "relation": "prescrit",
   "cible": "MES-031",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.4.2",
   "relation": "prescrit",
   "cible": "MES-032",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.4.3",
   "relation": "prescrit",
   "cible": "MES-032",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.4.3",
   "relation": "prescrit",
   "cible": "MES-002",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.4.4",
   "relation": "prescrit",
   "cible": "MES-032",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.4.5",
   "relation": "prescrit",
   "cible": "MES-032",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.4.5",
   "relation": "prescrit",
   "cible": "MES-025",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.4.6",
   "relation": "prescrit",
   "cible": "MES-013",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.5.2",
   "relation": "prescrit",
   "cible": "MES-033",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.5.3",
   "relation": "prescrit",
   "cible": "MES-033",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.5.4",
   "relation": "prescrit",
   "cible": "MES-033",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.5.4",
   "relation": "prescrit",
   "cible": "MES-024",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.5.5",
   "relation": "prescrit",
   "cible": "MES-033",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.1.2",
   "relation": "prescrit",
   "cible": "MES-029",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.1.2",
   "relation": "prescrit",
   "cible": "MES-034",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.1.3",
   "relation": "prescrit",
   "cible": "MES-034",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.1.3",
   "relation": "prescrit",
   "cible": "MES-005",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.2.2",
   "relation": "prescrit",
   "cible": "MES-034",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.2.3",
   "relation": "prescrit",
   "cible": "MES-008",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.2.4",
   "relation": "prescrit",
   "cible": "MES-035",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.2.4",
   "relation": "prescrit",
   "cible": "MES-016",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.2.5",
   "relation": "prescrit",
   "cible": "MES-036",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.2.6",
   "relation": "prescrit",
   "cible": "MES-021",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.2.6",
   "relation": "prescrit",
   "cible": "MES-019",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.2.6",
   "relation": "prescrit",
   "cible": "MES-003",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.2.7",
   "relation": "prescrit",
   "cible": "MES-008",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.2.7",
   "relation": "prescrit",
   "cible": "MES-011",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.2.8",
   "relation": "prescrit",
   "cible": "MES-009",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.6.2.8",
   "relation": "prescrit",
   "cible": "MES-010",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.7.2",
   "relation": "prescrit",
   "cible": "MES-007",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.7.3",
   "relation": "prescrit",
   "cible": "MES-002",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.7.3",
   "relation": "prescrit",
   "cible": "MES-007",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.7.4",
   "relation": "prescrit",
   "cible": "MES-007",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.7.4",
   "relation": "prescrit",
   "cible": "MES-006",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.7.5",
   "relation": "prescrit",
   "cible": "MES-002",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.7.5",
   "relation": "prescrit",
   "cible": "MES-AML-M0025",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.7.6",
   "relation": "prescrit",
   "cible": "MES-007",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.8.2",
   "relation": "prescrit",
   "cible": "MES-011",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.8.2",
   "relation": "prescrit",
   "cible": "MES-022",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.8.3",
   "relation": "prescrit",
   "cible": "MES-031",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.8.3",
   "relation": "prescrit",
   "cible": "MES-043",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.8.4",
   "relation": "prescrit",
   "cible": "MES-037",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.8.4",
   "relation": "prescrit",
   "cible": "MES-020",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.8.5",
   "relation": "prescrit",
   "cible": "MES-043",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.8.5",
   "relation": "prescrit",
   "cible": "MES-022",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.9.2",
   "relation": "prescrit",
   "cible": "MES-029",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.9.2",
   "relation": "prescrit",
   "cible": "MES-003",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.9.3",
   "relation": "prescrit",
   "cible": "MES-029",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.9.4",
   "relation": "prescrit",
   "cible": "MES-038",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.10.2",
   "relation": "prescrit",
   "cible": "MES-040",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.10.3",
   "relation": "prescrit",
   "cible": "MES-039",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.10.3",
   "relation": "prescrit",
   "cible": "MES-017",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.10.4",
   "relation": "prescrit",
   "cible": "MES-040",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.10.4",
   "relation": "prescrit",
   "cible": "MES-011",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-1.1",
   "relation": "prescrit",
   "cible": "MES-005",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-1.1",
   "relation": "prescrit",
   "cible": "MES-029",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-1.2",
   "relation": "prescrit",
   "cible": "MES-029",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-1.3",
   "relation": "prescrit",
   "cible": "MES-005",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-1.4",
   "relation": "prescrit",
   "cible": "MES-005",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-1.4",
   "relation": "prescrit",
   "cible": "MES-018",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-1.5",
   "relation": "prescrit",
   "cible": "MES-041",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-1.5",
   "relation": "prescrit",
   "cible": "MES-019",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-1.6",
   "relation": "prescrit",
   "cible": "MES-032",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-1.7",
   "relation": "prescrit",
   "cible": "MES-044",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-2.1",
   "relation": "prescrit",
   "cible": "MES-030",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-2.2",
   "relation": "prescrit",
   "cible": "MES-013",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-2.3",
   "relation": "prescrit",
   "cible": "MES-030",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-2.3",
   "relation": "prescrit",
   "cible": "MES-042",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-3.1",
   "relation": "prescrit",
   "cible": "MES-030",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-3.2",
   "relation": "prescrit",
   "cible": "MES-027",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-3.2",
   "relation": "prescrit",
   "cible": "MES-003",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-4.1",
   "relation": "prescrit",
   "cible": "MES-013",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-4.2",
   "relation": "prescrit",
   "cible": "MES-033",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-4.2",
   "relation": "prescrit",
   "cible": "MES-008",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-4.3",
   "relation": "prescrit",
   "cible": "MES-016",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-4.3",
   "relation": "prescrit",
   "cible": "MES-037",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-5.1",
   "relation": "prescrit",
   "cible": "MES-043",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-5.2",
   "relation": "prescrit",
   "cible": "MES-043",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-6.1",
   "relation": "prescrit",
   "cible": "MES-039",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-6.2",
   "relation": "prescrit",
   "cible": "MES-039",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-GV-6.2",
   "relation": "prescrit",
   "cible": "MES-015",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-1.1",
   "relation": "prescrit",
   "cible": "MES-038",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-1.2",
   "relation": "prescrit",
   "cible": "MES-030",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-1.3",
   "relation": "prescrit",
   "cible": "MES-029",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-1.4",
   "relation": "prescrit",
   "cible": "MES-038",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-1.5",
   "relation": "prescrit",
   "cible": "MES-005",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-1.6",
   "relation": "prescrit",
   "cible": "MES-034",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-2.1",
   "relation": "prescrit",
   "cible": "MES-034",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-2.2",
   "relation": "prescrit",
   "cible": "MES-011",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-2.2",
   "relation": "prescrit",
   "cible": "MES-003",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-2.3",
   "relation": "prescrit",
   "cible": "MES-035",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-2.3",
   "relation": "prescrit",
   "cible": "MES-007",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-3.1",
   "relation": "prescrit",
   "cible": "MES-033",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-3.2",
   "relation": "prescrit",
   "cible": "MES-033",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-3.3",
   "relation": "prescrit",
   "cible": "MES-038",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-3.4",
   "relation": "prescrit",
   "cible": "MES-013",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-3.4",
   "relation": "prescrit",
   "cible": "MES-027",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-3.5",
   "relation": "prescrit",
   "cible": "MES-003",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-4.1",
   "relation": "prescrit",
   "cible": "MES-039",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-4.1",
   "relation": "prescrit",
   "cible": "MES-017",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-4.2",
   "relation": "prescrit",
   "cible": "MES-017",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-4.2",
   "relation": "prescrit",
   "cible": "MES-AML-M0023",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-5.1",
   "relation": "prescrit",
   "cible": "MES-033",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-5.1",
   "relation": "prescrit",
   "cible": "MES-005",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MP-5.2",
   "relation": "prescrit",
   "cible": "MES-043",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-1.1",
   "relation": "prescrit",
   "cible": "MES-005",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-1.1",
   "relation": "prescrit",
   "cible": "MES-014",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-1.2",
   "relation": "prescrit",
   "cible": "MES-041",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-1.3",
   "relation": "prescrit",
   "cible": "MES-035",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-1.3",
   "relation": "prescrit",
   "cible": "MES-016",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.1",
   "relation": "prescrit",
   "cible": "MES-035",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.1",
   "relation": "prescrit",
   "cible": "MES-008",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.2",
   "relation": "prescrit",
   "cible": "MES-035",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.3",
   "relation": "prescrit",
   "cible": "MES-035",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.3",
   "relation": "prescrit",
   "cible": "MES-014",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.4",
   "relation": "prescrit",
   "cible": "MES-021",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.4",
   "relation": "prescrit",
   "cible": "MES-019",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.5",
   "relation": "prescrit",
   "cible": "MES-035",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.6",
   "relation": "prescrit",
   "cible": "MES-016",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.6",
   "relation": "prescrit",
   "cible": "MES-015",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.7",
   "relation": "prescrit",
   "cible": "MES-016",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.7",
   "relation": "prescrit",
   "cible": "MES-025",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.7",
   "relation": "prescrit",
   "cible": "MES-AML-M0035",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.8",
   "relation": "prescrit",
   "cible": "MES-011",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.8",
   "relation": "prescrit",
   "cible": "MES-008",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.9",
   "relation": "prescrit",
   "cible": "MES-045",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.10",
   "relation": "prescrit",
   "cible": "MES-AML-M0041",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.10",
   "relation": "prescrit",
   "cible": "MES-024",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.11",
   "relation": "prescrit",
   "cible": "MES-006",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.12",
   "relation": "prescrit",
   "cible": "MES-033",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-2.13",
   "relation": "prescrit",
   "cible": "MES-041",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-3.1",
   "relation": "prescrit",
   "cible": "MES-019",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-3.1",
   "relation": "prescrit",
   "cible": "MES-AML-M0042",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-3.2",
   "relation": "prescrit",
   "cible": "MES-019",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-3.3",
   "relation": "prescrit",
   "cible": "MES-043",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-3.3",
   "relation": "prescrit",
   "cible": "MES-031",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-4.1",
   "relation": "prescrit",
   "cible": "MES-005",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-4.2",
   "relation": "prescrit",
   "cible": "MES-035",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MS-4.3",
   "relation": "prescrit",
   "cible": "MES-021",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-1.1",
   "relation": "prescrit",
   "cible": "MES-042",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-1.2",
   "relation": "prescrit",
   "cible": "MES-005",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-1.3",
   "relation": "prescrit",
   "cible": "MES-005",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-1.3",
   "relation": "prescrit",
   "cible": "MES-042",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-1.4",
   "relation": "prescrit",
   "cible": "MES-042",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-2.1",
   "relation": "prescrit",
   "cible": "MES-042",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-2.2",
   "relation": "prescrit",
   "cible": "MES-021",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-2.3",
   "relation": "prescrit",
   "cible": "MES-037",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-2.4",
   "relation": "prescrit",
   "cible": "MES-012",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-2.4",
   "relation": "prescrit",
   "cible": "MES-044",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-3.1",
   "relation": "prescrit",
   "cible": "MES-039",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-3.2",
   "relation": "prescrit",
   "cible": "MES-017",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-3.2",
   "relation": "prescrit",
   "cible": "MES-021",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-4.1",
   "relation": "prescrit",
   "cible": "MES-019",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-4.2",
   "relation": "prescrit",
   "cible": "MES-041",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-4.3",
   "relation": "prescrit",
   "cible": "MES-037",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-NIST-MG-4.3",
   "relation": "prescrit",
   "cible": "MES-020",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-6.2",
   "relation": "prescrit",
   "cible": "MES-053",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Fournisseur",
     "Déployeur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-ANX3-4",
   "relation": "prescrit",
   "cible": "MES-053",
   "proprietes": {
    "force": "Obligatoire",
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-ANX3-5b",
   "relation": "prescrit",
   "cible": "MES-053",
   "proprietes": {
    "force": "Obligatoire",
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-25",
   "relation": "prescrit",
   "cible": "MES-053",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Déployeur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-25",
   "relation": "prescrit",
   "cible": "MES-040",
   "proprietes": {
    "force": "Obligatoire",
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-26.7",
   "relation": "prescrit",
   "cible": "MES-051",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Déployeur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-86",
   "relation": "prescrit",
   "cible": "MES-052",
   "proprietes": {
    "force": "Obligatoire",
    "operateur": [
     "Déployeur"
    ],
    "echeance": "2 août 2026",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-AIA-86",
   "relation": "prescrit",
   "cible": "MES-045",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-5",
   "relation": "prescrit",
   "cible": "MES-055",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-6",
   "relation": "prescrit",
   "cible": "MES-055",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-9",
   "relation": "prescrit",
   "cible": "MES-049",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-9",
   "relation": "prescrit",
   "cible": "MES-055",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-13-14",
   "relation": "prescrit",
   "cible": "MES-051",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-13-14",
   "relation": "prescrit",
   "cible": "MES-022",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-22",
   "relation": "prescrit",
   "cible": "MES-052",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-28",
   "relation": "prescrit",
   "cible": "MES-039",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-28",
   "relation": "prescrit",
   "cible": "MES-040",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-32",
   "relation": "prescrit",
   "cible": "MES-025",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-32",
   "relation": "prescrit",
   "cible": "MES-046",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-32",
   "relation": "prescrit",
   "cible": "MES-047",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-35",
   "relation": "prescrit",
   "cible": "MES-049",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-RGPD-44-49",
   "relation": "prescrit",
   "cible": "MES-050",
   "proprietes": {
    "force": "Obligatoire",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-OWASP-LLM02",
   "relation": "prescrit",
   "cible": "MES-046",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-OWASP-LLM02",
   "relation": "prescrit",
   "cible": "MES-001",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-OWASP-LLM06",
   "relation": "prescrit",
   "cible": "MES-AML-M0029",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-OWASP-LLM06",
   "relation": "prescrit",
   "cible": "MES-AML-M0028",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-OWASP-LLM06",
   "relation": "prescrit",
   "cible": "MES-AML-M0037",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-OWASP-LLM08",
   "relation": "prescrit",
   "cible": "MES-047",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.10.3",
   "relation": "prescrit",
   "cible": "MES-050",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "SOC-ISO42001-A.5.4",
   "relation": "prescrit",
   "cible": "MES-049",
   "proprietes": {
    "force": "Recommandée",
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-046",
   "relation": "atténue",
   "cible": "EVR-014",
   "proprietes": {
    "fonction": [
     "Préventive",
     "Détective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-AML-M0021",
   "relation": "atténue",
   "cible": "EVR-014",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-013",
   "relation": "atténue",
   "cible": "EVR-014",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-055",
   "relation": "atténue",
   "cible": "EVR-014",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-039",
   "relation": "atténue",
   "cible": "EVR-015",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-050",
   "relation": "atténue",
   "cible": "EVR-015",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-046",
   "relation": "atténue",
   "cible": "EVR-015",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-AML-M0029",
   "relation": "atténue",
   "cible": "EVR-016",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-AML-M0028",
   "relation": "atténue",
   "cible": "EVR-016",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-AML-M0037",
   "relation": "atténue",
   "cible": "EVR-016",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-001",
   "relation": "atténue",
   "cible": "EVR-016",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-047",
   "relation": "atténue",
   "cible": "EVR-017",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-052",
   "relation": "atténue",
   "cible": "EVR-008",
   "proprietes": {
    "fonction": [
     "Détective",
     "Corrective"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-049",
   "relation": "atténue",
   "cible": "EVR-013",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-053",
   "relation": "atténue",
   "cible": "EVR-013",
   "proprietes": {
    "fonction": [
     "Préventive"
    ],
    "origine": "Proposition à valider"
   }
  },
  {
   "source": "MES-046",
   "relation": "protège",
   "cible": "ACF-013",
   "proprietes": {
    "propriete": [
     "Confidentialité"
    ]
   }
  },
  {
   "source": "MES-055",
   "relation": "protège",
   "cible": "ACF-013",
   "proprietes": {
    "propriete": [
     "Confidentialité"
    ]
   }
  },
  {
   "source": "MES-047",
   "relation": "protège",
   "cible": "ACF-003",
   "proprietes": {
    "propriete": [
     "Confidentialité"
    ]
   }
  },
  {
   "source": "EVR-014",
   "relation": "menace",
   "cible": "ACF-013",
   "proprietes": {
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "source": "EVR-014",
   "relation": "menace",
   "cible": "ACF-007",
   "proprietes": {
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "source": "EVR-015",
   "relation": "menace",
   "cible": "ACF-013",
   "proprietes": {
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "source": "EVR-015",
   "relation": "menace",
   "cible": "ACF-001",
   "proprietes": {
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "source": "EVR-016",
   "relation": "menace",
   "cible": "ACF-012",
   "proprietes": {
    "propriete_atteinte": [
     "Intégrité",
     "Disponibilité"
    ]
   }
  },
  {
   "source": "EVR-017",
   "relation": "menace",
   "cible": "ACF-003",
   "proprietes": {
    "propriete_atteinte": [
     "Confidentialité"
    ]
   }
  },
  {
   "source": "EVR-008",
   "relation": "menace",
   "cible": "ACF-013",
   "proprietes": {}
  },
  {
   "source": "ACT-004",
   "relation": "met en œuvre",
   "cible": "MES-049",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-004",
   "relation": "met en œuvre",
   "cible": "MES-055",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-004",
   "relation": "met en œuvre",
   "cible": "MES-050",
   "proprietes": {
    "role": "Consulté"
   }
  },
  {
   "source": "ACT-004",
   "relation": "met en œuvre",
   "cible": "MES-051",
   "proprietes": {
    "role": "Consulté"
   }
  },
  {
   "source": "ACT-012",
   "relation": "met en œuvre",
   "cible": "MES-053",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-012",
   "relation": "met en œuvre",
   "cible": "MES-050",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-003",
   "relation": "met en œuvre",
   "cible": "MES-046",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-003",
   "relation": "met en œuvre",
   "cible": "MES-047",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-051",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-052",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "ACT-002",
   "relation": "met en œuvre",
   "cible": "MES-053",
   "proprietes": {
    "role": "Responsable"
   }
  },
  {
   "source": "SOC-AIA-25",
   "relation": "définit",
   "cible": "ACT-001",
   "proprietes": {
    "role": [
     "Déployeur",
     "Distributeur",
     "Importateur"
    ],
    "obligations": "Devient fournisseur s'il appose sa marque, modifie substantiellement ou change la destination du système."
   }
  },
  {
   "source": "EVR-014",
   "relation": "enfreint",
   "cible": "SOC-RGPD-32",
   "proprietes": {
    "type": "Obligation d'opérateur",
    "acteur": [
     "Déployeur"
    ]
   }
  }
 ]
};
