# Analyse terminologique des référentiels IA × Cyber : décisions pour l'ontologie v4

*Document de travail v0.1 · 26 novembre 2026 · à valider avec un juriste et le RSSI avant toute modification du schéma*

## 1. Objet et méthode

On ne projette plus les référentiels sur les 6 familles (Element, Acteur, SystemeIA, VoletAttaque, VoletDefense, Pilotage) avant d'avoir fixé le vocabulaire. Pour chaque concept, cette analyse relève comment chaque référentiel le nomme et le définit, à quel niveau d'abstraction, où les mots divergent, puis quel libellé canonique l'ontologie retient, avec le motif.

Règles de décision :

- **R1** Un concept = un libellé canonique ; les autres termes sont des alias.
- **R2** Un mot qui recouvre plusieurs concepts est éclaté en concepts qualifiés.
- **R3** Le libellé vient de la source la plus normative du concept (loi > norme internationale > autorité publique > communauté), en français pour les textes européens.
- **R4** Le niveau d'abstraction retenu est celui où les référentiels convergent ; les écarts de granularité se modélisent par des relations typées (equal, subset, superset, intersects), pas par des fusions.
- **R5** Un identifiant de source n'est pas un concept.

Les définitions sont paraphrasées. Le statut de vérification de chaque source est en section 8.

## 2. Les référentiels et leur lentille

| Référentiel | Nature | Question posée | Unité d'analyse | Force |
| --- | --- | --- | --- | --- |
| AI Act (UE 2024/1689, modifié par l'Omnibus 2026) | Loi | Qui doit faire quoi pour mettre sur le marché ou utiliser un système d'IA dans l'UE ? | Rôle de l'opérateur × classe du système | Obligatoire, sanctionné |
| NIST AI RMF 1.0, AI 600-1 | Cadre volontaire | Comment gérer les risques de l'IA sur tout le cycle de vie ? | Organisation, processus, résultats attendus | Volontaire (révision en cours) |
| NIST AI 100-2 | Taxonomie | Comment classer attaques et mitigations de l'apprentissage adverse ? | L'attaque, par objectif, capacité, phase | Informatif |
| MITRE ATLAS | Base de connaissances | Que font les adversaires contre les systèmes d'IA ? | Technique, rattachée à une tactique, illustrée par des études de cas | Informatif |
| OWASP LLM Top 10, Agentic | Guide communautaire | Quelles failles prioriser quand on construit ? | Entrée de classement | Informatif |
| ISO/IEC 22989, 23894, 42001 | Normes | Quel vocabulaire, quel système de management ? | Organisation, rôles | 42001 certifiable |
| NIST SP 800-53, CSF 2.0 | Catalogues cyber génériques | Quelles mesures de sécurité ? | Système, organisation | Selon contexte |
| EBIOS RM (ANSSI) | Méthode d'analyse de risque | Quels risques numériques pour cet objet d'étude ? | Scénario de risque | Recommandé |
| Excel interne | Exigences internes | Que doivent respecter nos systèmes d'IA agentique ? | Exigence + moyen de contrôle + exception | Interne |

**Lecture qualitative.** Chaque lentille impose son vocabulaire. L'AI Act raisonne en responsabilité de produit (rôles, mise sur le marché, usage prévu). Le NIST AI RMF raisonne en gestion de risque socio-technique et admet des impacts positifs. ATLAS et NIST AI 100-2 partent de l'adversaire. OWASP part du développeur et mélange faille, attaque et conséquence dans une même liste. ISO raisonne en système de management. EBIOS part de la valeur métier et de l'événement redouté, et se limite aux menaces intentionnelles et ciblées. Les divergences de mots viennent donc de questions différentes, pas d'accidents. L'ontologie doit expliciter ces questions plutôt que les fusionner.

## 3. Analyse par concept

### C1. Système, modèle, application, agent

**Constat.** L'AI Act et le NIST définissent le système d'IA de façon quasi identique : un système à base de machine qui, pour des objectifs donnés, produit des sorties influençant un environnement, avec une autonomie variable. L'AI Act ajoute les "contenus" aux sorties (prédictions, recommandations, décisions), ce qui couvre l'IA générative, et distingue le modèle d'IA à usage général du système qui l'intègre. OWASP prend pour objet l'application LLM, où le modèle n'est qu'un composant ; quand le modèle agit via des outils et une mémoire, OWASP renvoie à sa liste agentique. ISO 22989 définit l'agent comme une entité qui perçoit son environnement et agit pour atteindre des buts.

**Problème.** "Système", "modèle", "application" et "agent" désignent des échelles différentes ; seul le système est l'objet que la loi qualifie.

**Décision.** Quatre kinds dans SystemeIA : AISystem (unité de qualification juridique), Model (composant), Application (assemblage logiciel, dont chatbot et assistant), Agent (application qui planifie et appelle des outils ; l'autonomie est un attribut, pas un type). "GPAI" et "haut risque" ne sont pas des types mais des qualifications (P1).

### C2. Acteurs et rôles

**Constat.** L'AI Act définit les rôles par ce qu'on fait : le fournisseur développe ou fait développer, et met sur le marché ou en service sous son nom ; le déployeur utilise sous son autorité, hors usage personnel non professionnel ; "opérateur" est le parapluie (fournisseur, fabricant de produit, déployeur, mandataire, importateur, distributeur). Le NIST reprend de l'OCDE l'"acteur de l'IA" : quiconque joue un rôle actif dans le cycle de vie, y compris pour déployer ou exploiter. ISO 22989 découpe autrement : fournisseur, producteur, client, partenaire, personne concernée, autorités. ATLAS et EBIOS parlent d'adversaire et de source de risque ; EBIOS ne traite que les menaces intentionnelles.

**Problème.** "Provider" n'a probablement pas le même périmètre chez ISO et dans l'AI Act (à confirmer, ISO est payant). "Acteur" désigne chez le NIST des humains et organisations, alors qu'"agent" désigne un logiciel. "Opérateur" est un parapluie juridique ici, une personne qui exploite un système ailleurs.

**Décision.** Acteur = personnes physiques et morales uniquement, en deux niveaux : Entity (instance) et Role (type, relatif à un système). Libellés canoniques de l'AI Act en français. Les rôles ISO sont des alias reliés par intersects, jamais equal. "Source de risque" est un rôle cyber qui doit pouvoir être non malveillant, sinon on perd les défaillances accidentelles (biais, dérive). L'identité d'un agent logiciel est un cas ouvert (section 7).

### C3. Risque

**Constat.** Au moins cinq usages. (1) AI Act : combinaison de la probabilité d'un dommage et de sa gravité ; "haut risque" y est une classification et "risque systémique" une notion propre aux modèles à usage général. (2) NIST : mesure composite de la probabilité d'un événement et de l'ampleur de ses conséquences, qui peuvent être positives ou négatives. (3) ISO 27000 : effet de l'incertitude sur les objectifs. (4) EBIOS RM : possibilité qu'un événement redouté survienne et affecte les missions ; un scénario de risque associe un chemin d'attaque et un scénario opérationnel, et son niveau combine gravité et vraisemblance. (5) OWASP : une ligne de classement, appelée tantôt risque, tantôt vulnérabilité.

**Problème.** Le même mot désigne un scénario, une grandeur, une classe réglementaire et une entrée de liste.

**Décision.** "Risque" n'est jamais un nœud nu : scénario de risque (VoletAttaque › RiskScenario, calqué sur EBIOS), niveau de risque (attribut calculé), classe de risque réglementaire (SystemeIA › RiskClass, libellé "classe haut risque"). Les opportunités du NIST sont hors périmètre v4. Les entrées OWASP sont re-typées (C4).

### C4. Menace, attaque, vulnérabilité, dommage, incident

**Constat.** ATLAS, comme ATT&CK, sépare la tactique (objectif de l'adversaire, le pourquoi), la technique (le comment) et l'étude de cas (démonstration documentée, réelle ou en red team). NIST AI 100-2 classe les attaques selon la phase du cycle, l'objectif (rupture de disponibilité, atteinte à l'intégrité, atteinte à la confidentialité, facilitation d'abus), la capacité et la connaissance de l'attaquant ; son vocabulaire dérive ("abuse" en 2023, "misuse" en 2025). OWASP appelle tout "vulnérabilité" : Excessive Agency est une faiblesse de conception (fonctionnalités, permissions ou autonomie excessives), Prompt Injection est une technique, Misinformation est une conséquence. EBIOS sépare source de risque, objectif visé, chemin d'attaque et événement redouté. L'AI Act définit l'incident grave par ses conséquences (décès, atteinte grave à la santé, etc.).

**Problème.** Une même liste mélange pourquoi, comment, quelle faille et quel mal, ce qui rend les mappings ambigus. "Misuse" recouvre aussi deux notions : l'usage détourné raisonnablement prévisible (AI Act, lié à l'usage prévu ; à vérifier) et l'attaque d'abus (NIST).

**Décision.** VoletAttaque : Tactic, Technique (sous-techniques par SOUS_CLASSE_DE), Vulnerability, Harm, RiskScenario, ProhibitedUse, Incident (instance observée, dont les études de cas ATLAS ; "grave" est un attribut). Règle de classement : on type chaque entrée selon la question à laquelle elle répond (pourquoi, comment, quelle faille, quel mal), avec un kind primaire et des kinds secondaires (ex. LLM01 : Technique primaire, Vulnerability secondaire). "Abus" (attaque) et "usage détourné prévisible" (légal) sont deux concepts.

### C5. Obligation, exigence, objectif, mesure, contrôle

**Constat.** Le glossaire du NIST donne au seul mot "control" au moins quatre sens : sauvegarde ou contre-mesure prescrite pour protéger confidentialité, intégrité et disponibilité ; mesure qui modifie un risque (héritée d'ISO) ; moyen de gérer le risque incluant politiques et organisation ; et, en OT, la partie du système qui pilote le procédé physique. Le NIST AI RMF exprime ses sous-catégories en résultats attendus, avec des actions suggérées dans le Playbook. ATLAS parle de mitigation, OWASP de stratégies de prévention, EBIOS de mesures de sécurité inscrites au plan de traitement, avec un "socle de sécurité" côté conformité. L'AI Act formule des obligations et des exigences, et demande des "mesures appropriées" sans les spécifier. L'Excel interne distingue exigence, moyen de contrôle et exception.

**Problème.** Le même mot couvre trois niveaux d'abstraction : l'énoncé normatif (il faut), l'objectif (résultat à atteindre) et l'implémentation (technique précise). Une mitigation ATLAS est bien plus fine qu'un résultat NIST : les deux ne sont pas equal. En français, "contrôle" prête de plus à confusion avec l'audit ou l'inspection.

**Décision.** Quatre concepts : Norm (Element ; ce qui est exigé), ControlObjective (résultat visé, indépendant de la technologie ; reçoit les sous-catégories NIST, résultats CSF, objectifs ISO), ControlImplementation (reçoit mitigations ATLAS, stratégies OWASP, mesures EBIOS, contre-mesures D3FEND, sauvegardes NIST 800-53), EvidenceType (preuve). Libellés : "objectif de contrôle" et "mesure". "Contrôle" seul est proscrit, sauf "point de contrôle" (PEP) et "contrôle d'accès", termes établis. Relations typées entre niveaux (subset, superset).

### C6. Force normative

**Constat.** AI Act : contraignant et sanctionné. NIST AI RMF : ressource volontaire. ISO 42001 : norme certifiable. OWASP et EBIOS : guides et méthodes. Excel interne : colonne "Réglementaire : Non" pour séparer le légal de la bonne pratique.

**Problème.** "Directive" est utilisé comme synonyme de consigne, alors qu'en droit de l'UE c'est un type d'acte (NIS2 en est une). Obligation, exigence, recommandation et bonne pratique se mélangent selon les sources.

**Décision.** La force est un attribut de la Norm, pas un type de nœud : Obligation légale, Exigence certifiable, Exigence interne, Recommandation, Information, plus l'autorité émettrice. "Directive" est réservé à l'acte juridique de l'UE. Dans l'interface : obligation, exigence, recommandation.

### C7. Sûreté, sécurité, robustesse, résilience

**Constat.** L'AI Act qualifie de "composant de sécurité" (safety component) un composant qui remplit une fonction de sûreté ou dont la défaillance met en danger la santé et la sécurité des personnes ou les biens (art. 3(14)). Son article 15 traite d'exactitude, de robustesse et de cybersécurité. Le NIST distingue "sûr" (safe) et "sécurisé et résilient" (secure and resilient) ; NIST AI 100-2 reprend sécurité, résilience et robustesse de l'AI RMF.

**Problème.** Le français emploie "sécurité" pour safety comme pour security. "Composant de sécurité" est un faux ami : c'est un composant de sûreté.

**Décision.** Deux libellés canoniques, toujours qualifiés : "sûreté (safety)" et "cybersécurité (security)". "Composant de sécurité" reste le libellé légal, avec l'alias "safety component" et la mention sûreté. Robustesse (maintien de la performance sous perturbation ou attaque) et résilience (continuité et reprise) restent deux concepts (définitions à valider).

### C8. Cycle de vie et jalons juridiques

**Constat.** L'AI Act définit la mise sur le marché (première mise à disposition dans l'UE), la mise en service (fourniture pour un premier usage ou usage propre) et l'usage prévu. Le NIST s'appuie sur un cycle de vie modifié de l'OCDE ; ISO 22989 propose : conception de départ, conception et développement, vérification et validation, déploiement, exploitation et surveillance, validation continue, retrait. NIST AI 100-2 situe les attaques par phase : l'évasion et les atteintes à la confidentialité surviennent après le déploiement.

**Problème.** "Déploiement" désigne une phase technique, "déployeur" un rôle juridique, "mise en service" un acte juridique : trois choses, un mot.

**Décision.** Attribut phase du cycle de vie (vocabulaire ISO 22989, alias NIST/OCDE) sur les nœuds, et nœud Pilotage › Milestone pour les jalons juridiques datés (mise sur le marché, mise en service, début d'application). "Déploiement" ne désigne jamais l'acte juridique.

### C9. Données

**Constat.** Le poisoning vise les données d'entraînement (NIST AI 100-2). ISO/IEC 8183 définit un cycle de vie des données au sein du cycle de vie du système d'IA. L'Excel classe les données de C1 à C4 selon un référentiel interne (ANSSI-PG-075 et POL-0075 y sont cités).

**Problème.** Les schémas de sensibilité dépendent de l'organisation et ne se partagent pas.

**Décision.** Les données sont des Components classés par rôle dans le cycle (entraînement, fine-tuning, évaluation, corpus de récupération, entrée d'inférence, sortie). La sensibilité est un attribut renvoyant à un schéma interchangeable (C1–C4, catégories RGPD), jamais un ensemble de nœuds figés.

### C10. Identifiants, versions et chiffres

**Constat.** L'identifiant OWASP "LLM06" a désigné la divulgation d'informations sensibles (liste 2024), Excessive Agency (2025), puis Unbounded Consumption (2026). Excessive Agency est passé de LLM08 à LLM06 puis LLM03. Dans l'édition 2026 (août), System Prompt Leakage est élargi en Hidden Context Exposure. NIST AI 100-2 E2025 a un successeur en projet sous un autre numéro (SP 2400-102e2026), l'AI RMF 1.0 est en révision, le Cyber AI Profile n'est qu'un projet préliminaire, et les décomptes ATLAS divergent selon les sources.

**Problème.** Un identifiant n'est pas un concept, et un chiffre n'a de sens qu'avec sa version et sa règle de comptage.

**Décision.** L'identité d'un nœud source est le triplet (référentiel, version, identifiant). Le concept est un nœud distinct, relié aux versions par des arêtes REMPLACE, RENOMMÉ_EN, ÉQUIVAUT_À. Aucun décompte stocké sans version ni règle de comptage.

## 4. Glossaire canonique (décisions)

| Libellé canonique | Famille › kind | Définition retenue | Alias absorbés | Autorité | Motif |
| --- | --- | --- | --- | --- | --- |
| Système d'IA | SystemeIA › AISystem | Système à base de machine qui produit des sorties influençant un environnement, autonomie variable | AI system | AI Act 3(1) ; NIST | Unité de qualification juridique |
| Modèle d'IA | SystemeIA › Model | Composant qui calcule les inférences ; prédictif, génératif | AI model, LLM, modèle de fondation | AI Act ; NIST | Le modèle n'est pas l'objet réglementé |
| Application d'IA | SystemeIA › Application | Assemblage logiciel : modèle, données, outils, interface | chatbot, assistant, LLM app | OWASP | Échelle des menaces OWASP |
| Agent | SystemeIA › Agent | Application qui planifie et appelle des outils ; autonomie en attribut | AI agent, agentic system | OWASP ; ISO 22989 | Frontière modèle-composant / modèle-acteur |
| Composant | SystemeIA › Component | Donnée, index vectoriel, outil, serveur MCP, entrée non fiable, pipeline MLOps | n/a | NIST ; ISO 22989 | Granularité d'applicabilité |
| Usage prévu | SystemeIA › UseCase | Utilisation voulue par le fournisseur, contexte inclus | intended purpose, finalité | AI Act 3(12) | Pivot de la classification |
| Qualification réglementaire | SystemeIA › RiskClass | Statut attribué par règle (classe haut risque, modèle à usage général) | haut risque, GPAI | AI Act | Ce qu'est le système ≠ comment le droit le qualifie |
| Entité | Acteur › Entity | Personne physique ou morale | organisation | AI Act ; ISO | Acteur = humain ou organisation |
| Fournisseur | Acteur › Role | Développe ou fait développer, met sur le marché ou en service sous son nom | provider | AI Act 3(3) | ISO "provider" : intersects |
| Déployeur | Acteur › Role | Utilise un système sous son autorité, hors usage personnel non professionnel | deployer | AI Act 3(4) | "Déploiement" reste technique |
| Opérateur | Acteur › Role (parapluie) | Fournisseur, fabricant, déployeur, mandataire, importateur, distributeur | operator | AI Act 3(8) | Distinct de l'opérateur technique |
| Source de risque | Acteur › Role | Acteur dont les actions peuvent causer un événement redouté, intentionnel ou non | adversary, threat actor | EBIOS RM ; ATLAS | Rôle contextuel |
| Tactique | VoletAttaque › Tactic | Objectif de l'adversaire (pourquoi) | objectif visé | ATLAS ; EBIOS | Sépare pourquoi et comment |
| Technique | VoletAttaque › Technique | Manière d'atteindre une tactique ; sous-techniques par SOUS_CLASSE_DE | attack technique, attaque | ATLAS ; NIST 100-2 | Niveau commun aux catalogues d'attaques |
| Vulnérabilité | VoletAttaque › Vulnerability | Faiblesse rendant un dommage possible | weakness, Excessive Agency | OWASP | Les "risques" OWASP y trouvent leur type |
| Dommage | VoletAttaque › Harm | Conséquence négative sur personne, organisation, valeur métier | impact, événement redouté | AI Act ; EBIOS | Sépare cause et conséquence |
| Scénario de risque | VoletAttaque › RiskScenario | Source de risque, chemin d'attaque, événement redouté, avec gravité et vraisemblance | risk | EBIOS RM | "Risque" jamais nu |
| Pratique interdite | VoletAttaque › ProhibitedUse | Usage prohibé par la loi | prohibited practice | AI Act art. 5 | Contrainte, non atténuable |
| Incident | VoletAttaque › Incident | Occurrence observée ; "grave" en attribut | case study, serious incident | AI Act 3(49) ; ATLAS | Instance ≠ concept |
| Objectif de contrôle | VoletDefense › ControlObjective | Résultat à atteindre, indépendant de la technologie | outcome, subcategory | NIST ; ISO | Niveau où les référentiels convergent |
| Mesure | VoletDefense › ControlImplementation | Dispositif précis réduisant un risque | mitigation, countermeasure, safeguard, mesure de sécurité | ATLAS ; OWASP ; EBIOS ; NIST 800-53 | "Contrôle" évité |
| Preuve | VoletDefense › EvidenceType | Artefact démontrant qu'une mesure opère | evidence | ISO 42001 ; audit | Distingue conforme et démontré |
| Disposition | Element › Provision | Texte source adressable (article, clause) | article, clause | AI Act ; NIST | Texte ≠ norme |
| Norme | Element › Norm | Énoncé déontique : sujet, objet, condition, exception, force | obligation, exigence, requirement | AI Act ; ISO | Porte la relation n-aire |
| Exigence interne | Element › InternalRequirement | Exigence de l'organisation issue d'une analyse de risques | exigence, politique | Excel interne | Couche organisation |
| Sanction | Pilotage › Sanction | Conséquence administrative attachée à la violation d'une norme | amende | AI Act art. 99 | Attachée à la norme, pas au système |
| Jalon juridique | Pilotage › Milestone | Événement juridique daté | mise sur le marché, mise en service | AI Act 3(9), 3(11) | ≠ phase technique |
| Exception | Pilotage › Exception | Dérogation conditionnelle à une norme | dérogation | Excel (onglet 3) ; AI Act 6(3) | Modèle défaisable |

## 5. Principes de conception qui en découlent

- **P1** Ce qu'est un objet (type technique) est distinct de la façon dont le droit le qualifie (haut risque, GPAI).
- **P2** Un rôle n'est pas une entité ; un agent logiciel n'est pas un acteur.
- **P3** "Risque" n'est jamais un nœud nu : scénario, niveau, classe.
- **P4** La défense a trois étages (norme, objectif, mesure) plus la preuve ; les mappings entre étages ou référentiels sont typés, car les granularités diffèrent.
- **P5** Un concept n'est pas l'identifiant d'une source ; les versions sont reliées par des arêtes explicites.
- **P6** Les instances (incidents, études de cas) ne sont pas des concepts.
- **P7** Lexique bilingue FR/EN avec faux amis déclarés (sécurité/sûreté, contrôle/control, directive, déploiement).
- **P8** Tout décompte de couverture se rapporte à (version, règle de comptage).

## 6. Conséquences pour l'ontologie v4 (les 6 familles sont conservées)

| Famille | Évolution proposée | Motif |
| --- | --- | --- |
| Element | Provision, Norm (nouvel usage), Method, Guidance, InternalRequirement, AmendingAct ; attribut force | C5, C6 |
| Acteur | Entity, Role ; rôles cyber dont source de risque | C2 |
| SystemeIA | AISystem, Model, Application (Agent), Component, UseCase, RiskClass | C1, C9 |
| VoletAttaque | Tactic, Technique, Vulnerability, Harm, RiskScenario, ProhibitedUse, Incident (remplace AdversarialThreat et Risk) | C3, C4 |
| VoletDefense | ControlObjective, ControlImplementation, EvidenceType (remappage des sources) | C5 |
| Pilotage | Sanction, Exception, Milestone (nouveau), KRI, RiskAcceptance, Finding | C8 |

Ces kinds sont ceux du schéma v3 tel que spécifié ; ils sont à confronter au dépôt avant tout changement.

## 7. Points ouverts à trancher

1. **Tactique** : nœud dédié (utile pour ATLAS et EBIOS, absent de l'AI Act et du NIST) ou simple attribut de la Technique ? Recommandation : nœud, en option.
2. **Identité d'un agent** (exigence IA-CYB-005 de l'Excel) : SystemeIA ou Acteur › Entity de type identité non humaine reliée à l'agent ? Recommandation : la seconde.
3. **Incident** : l'événement en VoletAttaque, l'obligation de notification (art. 73) en Norm ?
4. **"Mesure" ou "contrôle"** dans l'interface, à arbitrer avec le RSSI (l'Excel dit "moyens de contrôle").
5. **Granularité des Provision** de l'AI Act : article, paragraphe ou point.
6. **Langue de référence** : français pour les textes UE, anglais pour NIST, ATLAS, OWASP, avec alias croisés.
7. **Concepts du prochain lot** : transparence, explicabilité, supervision humaine, évaluation (conformité, TEVV, impact), risque systémique des modèles à usage général.

## 8. Statut de vérification et sources

**Lu à la source (site officiel ou texte) :** AI Act art. 3 (risque, fournisseur, déployeur, opérateur, mise sur le marché, mise en service, usage prévu, composant de sécurité, incident grave) ; NIST AI RMF (risque, système d'IA, acteurs de l'IA) ; glossaire NIST (control, security control) ; page NIST AI 100-2 ; OWASP LLM06:2025 ; guides EBIOS RM de l'ANSSI.

**Lu via sources secondaires :** ATLAS (tactique et technique, par analogie avec ATT&CK ; compteurs divergents) ; OWASP 2026 (CSA, SC Media, Akamai, Help Net Security) ; ISO 22989 (table des matières et glossaire d'un gouvernement).

**Non vérifié, à confirmer :** définitions ISO 22989 et 42001 (normes payantes) ; définition de "provider" chez ISO ; ISO 31000 ; CSF 2.0 ; libellé français officiel de "composant de sécurité" ; "usage détourné raisonnablement prévisible" (art. 3(13)) ; définitions de robustesse et de résilience.

**Signaux de version à suivre :** OWASP LLM Top 10 2026 (août 2026) renumérote ; NIST AI 100-2 devient SP 2400-102 en projet ; AI RMF en révision ; Cyber AI Profile en projet préliminaire ; AI Act modifié par l'Omnibus.

**Sources consultées :**

- [AI Act, art. 3](https://artificialintelligenceact.eu/article/3/) · [Bundesnetzagentur, définitions](https://bundesnetzagentur.de/EN/Areas/Digitalisation/AI/06_Definitions/start.html) · [AI Act Service Desk](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-3) · [AESIA, incident grave](https://aesia.digital.gob.es/storage/media/14-serious-incident-guideline.pdf)
- [NIST AI RMF, risque](https://airc.nist.gov/AI_RMF_Knowledge_Base/AI_RMF/Foundational_Information/1-sec-risk) · [NIST AI RMF 1.0](https://airc.nist.gov/airmf-resources/airmf/0-ai-rmf-1-0) · [NIST glossaire, control](https://csrc.nist.gov/glossary/term/control) · [NIST glossaire, security control](https://csrc.nist.gov/glossary/term/security_control)
- [NIST AI 100-2 E2025](https://csrc.nist.gov/pubs/ai/100/2/e2025/final) · [NIST SP 2400-102e2026 (projet)](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.2400-102e2026.ipd.pdf) · [NIST Cyber AI Profile](https://csrc.nist.gov/news/2025/nist-releases-prelim-draft-cyber-ai-profile)
- [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm06:2025-excessive-agency/) · [HackerOne, comparatif 2024/2025](https://www.hackerone.com/ai/owasp-top-10-llms-2025) · [CSA, OWASP 2026](https://cloudsecurityalliance.org/articles/the-owasp-top-10-for-llm-applications-2026-what-changed-and-why-it-matters) · [Help Net Security, OWASP 2026](https://www.helpnetsecurity.com/2026/08/06/owasp-2026-llm-top-10-released/) · [SC Media, OWASP 2026](https://www.scworld.com/analysis/owasp-updates-top-10-security-risks-for-llm-applications)
- [ANSSI, EBIOS RM](https://cyber.gouv.fr/la-methode-ebios-risk-manager) · [Guide EBIOS RM v1.5](https://cyber.gouv.fr/sites/default/files/document/20240901_Guide-EBIOS-RM-V1.5.pdf)
- [ATLAS, tactiques (InformIT)](https://www.informit.com/articles/article.aspx?p=3192422&seqNum=2) · [ATLAS, composants (EC-Council)](https://www.eccouncil.org/cybersecurity-exchange/offensive-ai-security/what-is-mitre-atlas/) · [ISO/IEC 22989, sommaire](https://standards.iteh.ai/catalog/standards/iso/c86ee148-a050-4bec-b1eb-7300c53a275b/iso-iec-22989-2022)

## 9. Prochaines étapes

1. Arbitrer les points ouverts (section 7) avec un juriste et le RSSI.
2. Geler ce glossaire en v0.2, puis en dériver le schéma v4 (kinds, types d'arêtes, attributs).
3. Écrire, avant tout code, une table de correspondance par référentiel : type d'entrée source → kind v4 (par exemple : sous-catégorie NIST → ControlObjective, mitigation ATLAS → ControlImplementation, entrée OWASP → kind primaire et secondaires).
4. Seulement ensuite, reprojeter les référentiels.