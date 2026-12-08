// config.js — Réglages d'affichage et de compréhension des questions.
// Le contenu de l'ontologie vient de ontologie.js (généré depuis l'Excel par outils/importer.py).

// Apparence de chaque famille (charte VONA : vert dominant, violet pour l'Événement redouté)
const APPARENCE = {
  socle:     { color: '#5D9A54', forme: 'cut-rectangle' },
  evenement: { color: '#9882B9', forme: 'triangle' },
  mesure:    { color: '#89BD57', forme: 'round-rectangle' },
  acteur:    { color: '#CCCCCC', forme: 'ellipse' },
  actif:     { color: '#B6D1A7', forme: 'hexagon' },
  pilotage:  { color: '#E2EDD0', forme: 'diamond' },
};

// Mots qui indiquent la famille recherchée dans une question.
// « fort » = nom de famille (mesures, référentiels…) ; « faible » = verbe (prescrit, atténue…).
// Le premier mot fort de la question l'emporte ; à défaut, le premier mot faible.
const INTENTIONS = {
  mesure:    { fort: 'mesure mesures controle controles parade parades exigence exigences measure measures control controls mitigation mitigations safeguard safeguards countermeasure countermeasures',
               faible: 'proteger protege protegent protection securiser attenuer attenue attenuent reduire mitigate mitigates prevent prevents protect protects' },
  acteur:    { fort: 'qui acteur acteurs role roles responsable responsables who owner owners responsible',
               faible: 'porte portent applique appliquent' },
  pilotage:  { fort: 'kpi kpis indicateur indicateurs metrique metriques pilotage metric metrics indicator indicators',
               faible: 'piloter suivre suivi evaluer evalue evaluent' },
  evenement: { fort: 'risque risques menace menaces redoute redoutes evenement evenements attaque attaques risk risks threat threats attack attacks',
               faible: 'craindre crainte menacent technique techniques tactique tactiques' },
  socle:     { fort: 'referentiel referentiels socle norme normes loi lois reglementation article articles art clause clauses obligation obligations standard standards framework frameworks regulation requirement requirements',
               faible: 'prescrit prescrivent impose imposent exige exigent' },
  actif:     { fort: 'actif actifs composant composants asset assets component components', faible: '' },
};

const MOTS_VIDES = new Set(('le la les l un une des de du d et ou a au aux en dans pour par sur avec contre notre nos votre vos ' +
  'mon ma mes ce ces cet cette quel quels quelle quelles est sont que qu quoi comment il elle on nous vous ils je j y se s ' +
  'sa son ses leur leurs plus tres faut doit doivent avons ont lie lies liee liees ia peut etre sous ' +
  'mettre met mis mise place oeuvre prendre faire fait avoir quoi il elle on y en ' +
  'non pas which what the an of to for and or in on with by is are how does do can should our my this that these those from').split(' '));

const QUESTIONS_EXEMPLES = [
  "Quelles mesures atténuent l'injection de prompt ?",
  "Quelles mesures prescrit l'article 15 de l'AI Act ?",
  "Quelles parades contre l'empoisonnement du RAG ?",
  "Que demande l'ISO 42001 A.7 sur les données ?",
  "Quelles mesures pour GOVERN 1.6 ?",
  "Quels risques menacent l'agent IA ?",
  "Qui met en œuvre le plan de réponse aux incidents ?",
];

// Synonymes et équivalents français ↔ anglais (les descriptions ATLAS et NIST sont en anglais).
// Chaque groupe est symétrique : un mot de la question fait aussi chercher les autres mots du groupe.
const GROUPES_SYNONYMES = [
  'chatbot assistant conversationnel llm generative genai chatgpt copilot copilote gemini mistral claude',
  'llm langage language',
  'fuite exfiltration leak leakage divulgation disclosure',
  'empoisonnement poisoning poison contamination',
  'injection injecter inject',
  'jailbreak contournement bypass debridage evasion',
  'vol theft steal extraction',
  'donnee donnees data dataset datasets',
  'entrainement training apprentissage finetuning finetune finetunons fine tuning ajustement',
  'modele model weights poids weight open opensource autoheberge',
  'fournisseur supplier vendor provider prestataire tiers third',
  'chaine supply approvisionnement dependance dependency',
  'journal journalisation log logs logging trace tracabilite audit',
  'surveillance monitoring telemetrie telemetry siem soc alerte alertes edr xdr detection',
  'acces access autorisation authorization permission habilitation privilege acl cloisonnement compartimentage droits sso authentification mfa',
  'identifiant identifiants credential credentials secret secrets token password',
  'chiffrement encryption chiffrer encrypt cryptographie',
  'biais bias discrimination equite fairness',
  'confidentialite privacy personnel personnelles rgpd gdpr',
  'robustesse robustness resilience fiabilite reliability',
  'explicabilite explainability interpretabilite interpretability',
  'transparence transparency',
  'hallucination hallucinations confabulation inexactitude',
  'humain human operateur oversight superviseur',
  'incident incidents breach violation compromission compromise',
  'deni denial saturation disponibilite availability dos',
  'outil outils tool tools plugin plugins extension mcp connecteur connecteurs erp',
  'agent agents agentique agentic autonome autonomous',
  'rag retrieval documentaire knowledge connaissance pgvector vectoriel vectorielle embedding embeddings index indexation',
  'prompt prompts invite instruction instructions requete query',
  'test tests redteam adversarial adverse pentest',
  'deepfake deepfakes hypertrucage synthetique synthetic',
  'gouvernance governance politique policy',
  'impact impacts consequence effet',
  'inventaire inventory registre cartographie',
  'documentation document notice manuel',
  'formation sensibilisation awareness literacy maitrise',
  'marquage watermark watermarking filigrane tatouage',
  'api endpoint interface service',
  'infrastructure serveur server cloud hebergement gpu accelerateur hardware materiel',
  'sortie sorties output outputs reponse',
  'entree entrees input inputs',
  'provenance origine lignage lineage',
  'validation verification evaluation tevv',
  'deploiement deployment production',
  'arret stop desactivation shutdown interruption',
  'code malware malveillant malicious',
  'cookie session web navigateur browser',
  'rh ressources humaines recrutement candidat candidats candidature candidatures cv emploi travailleur travailleurs salarie salaries embauche preselection selection',
  'scoring score notation evaluation classement profilage',
  'personnel personnelle personnelles confidentialite privacy rgpd gdpr dcp',
  'americain americains usa etats unis transfert transferts international hors',
  'sso authentification identification mfa identite',
  'remboursement remboursements paiement paiements virement financier transaction',
  'email emails mail courriel courriels message messages',
  'contrat contrats juridique clause',
  'marque filiale filiales revente commercialise distribue',
  'playbook playbooks confinement automatisation automatique soar reponse',
  'cti renseignement threat intelligence menace',
  'source code developpeur developpeurs',
  'copier coller copie colle saisie saisir',
];

// Cas complexes pour tester le moteur (boutons sous la zone de saisie)
const QUESTIONS_COMPLEXES = [
  { titre: 'Données RH dans ChatGPT', texte: "Qu'est-ce que je risque si je mets des données RH dans une conversation ChatGPT ?" },
  { titre: 'Banque : assistant RAG + agent MCP', texte: "Nous sommes une banque française (déployeur). Nous déployons un assistant IA interne connecté à notre base documentaire RAG (pgvector) contenant nos contrats clients et données personnelles, ainsi qu'un agent autonome relié via un serveur MCP en écriture à notre ERP pour traiter les emails clients entrants et initier des remboursements. L'authentification SSO est déjà en place, mais il n'y a pas de cloisonnement ACL dans l'index RAG et une validation humaine n'est demandée qu'au-delà de 10 000 €." },
  { titre: 'Scoring de CV en SaaS', texte: "Nous sommes un groupe européen déployant un outil SaaS américain de pré-sélection et scoring de CV pour nos équipes RH, que nous fine-tunons sur nos données historiques internes et proposons sous notre propre marque à nos filiales. Quelles obligations AI Act (échéances, livrables DPO), articulations RGPD et repères ISO 42001 s'appliquent ?" },
  { titre: 'SOC : LLM + playbooks EDR', texte: "Notre SOC déploie un assistant LLM auto-hébergé (open-weights) connecté au SIEM pour trier les alertes, enrichir avec de la CTI et déclencher automatiquement des playbooks de confinement EDR sur les postes suspects. En parallèle, nous constatons que nos développeurs copient-collent du code source et des contrats dans ChatGPT grand public. Quelles menaces et mesures D3FEND / NIST 800-53 prioriser ?" },
];
