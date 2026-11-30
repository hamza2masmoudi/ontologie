# Note de conception — Cartographe (Ontologie IA × Cyber)

> **Aide à l'analyse, pas un avis juridique.**  
> **Version du modèle** : Ontologie v4 (`terminologie-v0.1`) · **État du graphe** : 4 737 nœuds, 5 012 arêtes, 12 référentiels officiels chargés (`verify --strict` : 0 écart).

---

## 1. Pourquoi Cartographe ? (Le problème métier)

Les équipes cybersécurité, architecture, conformité et juridique doivent aujourd'hui croiser en permanence des référentiels qui **ne parlent pas la même langue** :
- Le **droit européen** (AI Act) raisonne en *systèmes d'IA*, *rôles* (fournisseur / déployeur), *classes de risque réglementaire*, *obligations légales* et *sanctions*.
- Les **cadres cyber IA** (MITRE ATLAS, OWASP LLM / Agentic, NIST AI 100-2) raisonnent en *tactiques*, *techniques d'attaque*, *vulnérabilités*, *dommages* et *mitigations*.
- Les **cadres de gouvernance & défense** (NIST AI RMF, NIST AI 600-1, NIST CSF 2.0, NIST 800-53, MITRE D3FEND) raisonnent en *fonctions*, *objectifs de contrôle* et *mesures*.

**Le problème sans ontologie** : un simple moteur de recherche ou un LLM générique mélange les niveaux (confond un *risque* avec une *classe réglementaire*, une *obligation légale* avec une *mesure technique*, un *agent logiciel* avec un *acteur juridique*) et invente des liens sans source.

**La réponse de Cartographe** : projeter toute description libre (architecture, question, cas précis) sur une **ontologie formelle à 6 familles** stockée dans un graphe (Neo4j / mémoire), puis restituer **par référentiel** et **par graphe d'interactions** des résultats **traçables**, **déterministes** et **adossés aux textes officiels**.

---

## 2. Pourquoi cette ontologie à 6 familles ?

L'ontologie est structurée en **6 familles figées** qui séparent strictement les responsabilités métier :

| Famille | Question métier à laquelle elle répond | Exemples concrets |
|---|---|---|
| **1. `Acteur`** | *Qui* porte la responsabilité juridique ou opérationnelle ? | Fournisseur, Déployeur, Importateur, Distributeur, Source de risque |
| **2. `SystemeIA`** | *Quoi* est conçu, déployé ou ciblé, et comment le droit le qualifie ? | Système d'IA, Modèle, Application (RAG/Chatbot), Agent, Composant (MCP, base vectorielle), Cas d'usage (Annexe III), Classe de risque |
| **3. `VoletAttaque`** | *Qu'est-ce qui peut mal tourner* ou être interdit ? | Tactique, Technique (Prompt Injection), Vulnérabilité, Dommage, Scénario de risque, Pratique interdite (Art. 5), Incident |
| **4. `VoletDefense`** | *Quel résultat viser*, *quelle mesure appliquer* et *comment le prouver* ? | Objectif de contrôle (NIST AI RMF / CSF), Mesure concrète (ATLAS, OWASP, 800-53, D3FEND), Type de preuve |
| **5. `Element`** | *Quel texte officiel* impose, recommande ou cadre ? | Provision (Art. 9(1)), Norme (Obligation légale), Méthode, Guide, Exigence interne, Acte modificatif (Omnibus) |
| **6. `Pilotage`** | *Quelles conséquences*, *échéances* et *décisions de gouvernance* ? | Sanction (Art. 99/101), Jalon juridique (Art. 113), Exception, KRI, Acceptation de risque, Constat d'audit |

### Les 5 décisions structurantes qui évitent les confusions classiques
1. **Ce qu'est le système ≠ comment le droit le qualifie** : un *système de tri de CV* est un `SystemeIA:UseCase` ; son statut *Haut Risque* est un nœud `SystemeIA:RiskClass` attribué par règle (`QUALIFIES_AS`), révisable si le droit change.
2. **Acteur humain/organisation ≠ Agent logiciel** : un `Agent` IA appartient à `SystemeIA` (pas à `Acteur`). Il ne porte pas de responsabilité juridique ; la responsabilité reste sur le `Fournisseur` ou le `Déployeur` (`Acteur:Role`).
3. **« Risque » n'est jamais un nœud nu** : ce mot recouvre 5 réalités différentes dans les normes. L'ontologie sépare explicitement *Tactique* (pourquoi), *Technique* (comment), *Vulnérabilité* (quelle faille), *Dommage* (quel mal), *Scénario de risque* (EBIOS) et *Classe de risque réglementaire* (`RiskClass`).
4. **3 niveaux distincts côté défense** : l'**Obligation** (`Element:Norm`) exige un **Objectif de contrôle** (`VoletDefense:ControlObjective`, ex. *GOVERN 1.1*), atteint par une **Mesure** technique ou organisationnelle (`VoletDefense:ControlImplementation`, ex. *NIST 800-53 SI-10* ou *D3FEND*), démontrée par une **Preuve** (`EvidenceType`).
5. **Vocabulaire rigoureux (R13)** : distinction stricte entre *sûreté (safety)* et *cybersécurité (security)* ; usage de *objectif de contrôle* et *mesure* (le mot *contrôle* seul est évité hors *contrôle d'accès* et *point de contrôle*).

---

## 3. Socle de propriétés commun à TOUT nœud et TOUTE arête (Traçabilité R3 & R4)

Chaque nœud et chaque arête du graphe porte obligatoirement un bloc de **provenance** contrôlé par le validateur bloquant (`ontology/validate.py`) :

| Propriété | Type | Rôle |
|---|---|---|
| `id` | `string` | Identifiant unique : `{source_id}:{version}:{id_local}` ou `concept:{Famille}:{Slug}` |
| `label_fr` / `label_en` | `string` | Libellés canoniques français et anglais + `aliases` |
| `family` / `kind` | `enum` | Famille (parmi 6) et type exact (parmi 31) |
| `text` | `string (≤ 1200 car.)` | Extrait officiel affichable (plafonné par R9 ; jamais de texte ISO payant) |
| `provenance.source_id` | `string` | Référentiel d'origine (ex. `ai-act`, `mitre-atlas`, `nist-ai-rmf`) |
| `provenance.source_version` | `string` | Version exacte (ex. `2024-1689+2026-1744`, `2026.10`, `1.0`) |
| `provenance.source_ref` | `string` | Localisateur précis (ex. `Art. 26(1)`, `GOVERN 1.1`, `AML.T0051`) |
| `provenance.source_url` | `string` | URL officielle de l'éditeur (R2) |
| `provenance.retrieved_at` | `datetime` | Horodatage UTC de récupération |
| `provenance.asserted_by` | `enum` | `source` · `rule` · `llm` · `human` · `spec` |
| `provenance.confidence` | `float [0..1]` | Niveau de confiance de l'assertion |
| `provenance.review_status` | `enum` | `unreviewed` · `needs_human_review` · `validated` *(uniquement par action humaine, R6)* |
| `provenance.valid_from` / `valid_to` | `date` | Fenêtre de validité temporelle (filtrage `as_of`) |
| `provenance.evidence` | `list[Evidence]` | Pour toute assertion `rule`/`llm` : `{source_id, version, locator, quote ≤ 25 mots}` retrouvée littéralement dans le fichier brut (R4) |

---

## 4. Catalogue complet des 31 types de nœuds et leurs propriétés spécifiques

*(Légende : **`*`** = propriété obligatoire contrôlée par `ontology/validate.py`)*

### 4.1 Famille `Element` (6 types — textes & cadres normatifs)
| Kind | Rôle | Propriétés spécifiques |
|---|---|---|
| `Provision` | Texte source adressable (article, paragraphe, annexe) | `number*`, `text*`, `title`, `lifecycle_phase`, `platforms` |
| `Norm` | Énoncé déontique portant une obligation/interdiction | `force*` *(Obligation légale, Exigence certifiable, Exigence interne, Recommandation, Information)*, `authority*`, `text*`, `subject`, `object`, `condition`, `exception` |
| `Method` | Cadre méthodologique (ex. NIST AI RMF, CSF 2.0, 800-53) | `text*`, `lifecycle_phase`, `platforms` |
| `Guidance` | Guide / recommandation sans force contraignante (ex. NIST IR 8596) | `text*`, `lifecycle_phase`, `platforms` |
| `InternalRequirement` | Exigence propre à l'organisation (import Excel) | `text*`, `source_ref`, `lifecycle_phase` |
| `AmendingAct` | Acte modificatif (ex. Règlement Omnibus 2026/1744) | `text*`, `valid_from*`, `valid_to` |

### 4.2 Famille `Acteur` (2 types — responsabilités humaines & organisationnelles)
| Kind | Rôle | Propriétés spécifiques |
|---|---|---|
| `Entity` | Personne physique ou morale (ou identité non humaine rattachée) | `name*`, `legal_form`, `identifier`, `type` *(human / non_human_identity)* |
| `Role` | Rôle relatif à un système (Fournisseur, Déployeur, Importateur…) | `label*`, `description*`, `source_authority*`, `lifecycle_phase` |

### 4.3 Famille `SystemeIA` (7 types — architecture, composants & qualification)
| Kind | Rôle | Propriétés spécifiques |
|---|---|---|
| `AISystem` | Unité de qualification juridique (AI Act Art. 3(1)) | `name*`, `description`, `intended_use`, `autonomy_level` |
| `Model` | Composant d'inférence (prédictif, génératif, fondation/GPAI) | `name*`, `type*`, `modality` |
| `Application` | Assemblage logiciel (chatbot, RAG, assistant) | `name*`, `type*`, `description` |
| `Agent` | Application planifiant et appelant des outils | `name*`, `planning_capability`, `tool_use`, `memory` |
| `Component` | Donnée, base vectorielle, serveur MCP, pipeline MLOps, API | `name*`, `role_in_lifecycle*`, `sensitivity_schema`, `sensitivity_level` |
| `UseCase` | Usage prévu & secteur (dont les 8 domaines Annexe III) | `name*`, `description`, `context`, `sector` |
| `RiskClass` | Qualification réglementaire attribuée par règle | `label*`, `article*`, `condition`, `defeasible` |

### 4.4 Famille `VoletAttaque` (7 types — menaces, failles, dommages & interdits)
| Kind | Rôle | Propriétés spécifiques |
|---|---|---|
| `Tactic` | Objectif de l'adversaire (*pourquoi* — ATLAS, NIST 100-2) | `name*`, `source*`, `description` |
| `Technique` | Mode opératoire (*comment* — sous-techniques via `PART_OF`) | `name*`, `description`, `platform`, `is_subtechnique`, `lifecycle_phase` |
| `Vulnerability` | Faiblesse exploitable (ex. OWASP, CWE) | `name*`, `description`, `cwe_id` |
| `Harm` | Conséquence négative (ex. 12 risques NIST AI 600-1) | `name*`, `description`, `severity` |
| `RiskScenario` | Scénario de risque structuré (calqué EBIOS RM) | `name*`, `description`, `gravity`, `likelihood`, `risk_level` |
| `ProhibitedUse` | Pratique prohibée par la loi (AI Act Art. 5) | `name*`, `article*`, `description` |
| `Incident` | Occurrence observée (ex. 77 études de cas MITRE ATLAS) | `name*`, `description`, `gravity`, `date`, `source_case_study` |

### 4.5 Famille `VoletDefense` (3 types — objectifs, mesures & preuves)
| Kind | Rôle | Propriétés spécifiques |
|---|---|---|
| `ControlObjective` | Résultat à atteindre, indépendant de la techno (NIST AI RMF, CSF 2.0) | `name*`, `description`, `framework` |
| `ControlImplementation` | Mesure concrète réduisant un risque (ATLAS, OWASP, 800-53, D3FEND, 600-1) | `name*`, `description`, `type`, `framework` |
| `EvidenceType` | Artefact démontrant qu'une mesure opère (log, rapport, certificat) | `name*`, `description`, `format` |

### 4.6 Famille `Pilotage` (6 types — sanctions, jalons & gouvernance)
| Kind | Rôle | Propriétés spécifiques |
|---|---|---|
| `Sanction` | Amende administrative attachée à une `Norm` (AI Act Art. 99/101) | `name*`, `target*`, `article*`, `max_amount_eur`, `max_turnover_percent` |
| `Milestone` | Échéance juridique datée (AI Act Art. 113) | `name*`, `date*`, `regulation*`, `valid_from`, `valid_to` |
| `Exception` | Dérogation conditionnelle à une norme (AI Act Art. 6(3), Excel) | `name*`, `condition*`, `defeasible` |
| `KRI` | Indicateur clé de risque | `name*`, `metric`, `threshold` |
| `RiskAcceptance` | Décision d'acceptation de risque résiduel | `name*`, `residual_risk_level`, `approver`, `date` |
| `Finding` | Constat d'audit ou de revue | `name*`, `severity`, `status` |

---

## 5. Catalogue des 24 types d'arêtes et contraintes dures

| Catégorie | Arêtes (`Domaine → Portée`) | Sens métier |
|---|---|---|
| **Structure & Taxonomie** | `PART_OF`, `SUBCLASS_OF` | Hiérarchies (Fonction→Catégorie→Sous-catégorie, Sous-technique→Technique) et héritage de concepts |
| **Chaîne normative** | `EXPRESSES` (`Provision→Norm`), `IMPOSES_ON` (`Norm→Role`), `APPLIES_TO` (`Norm/Défense→SystemeIA`), `REQUIRES` (`Norm→ControlObjective`), `DERIVED_FROM`, `MODIFIES` (`AmendingAct→Provision/Norm`) | Relie le texte de loi à l'obligation, à son destinataire, au système concerné et aux objectifs attendus |
| **Chaîne attaque** | `TARGETS` (`Attaque→SystemeIA`), `EXPLOITS` (`Technique→Vulnerability`), `ACHIEVES_TACTIC` (`Technique→Tactic`), `CAUSES` (`Technique/Vuln→Harm`), `INSTANCE_OF` (`Incident→Technique`) | Relie une attaque au composant visé, à la faille exploitée, au dommage et aux incidents réels |
| **Chaîne défense** | `ACHIEVES` (`ControlImplementation→ControlObjective`), `MITIGATES` (`Défense→Attaque`), `EVIDENCED_BY` (`Défense→EvidenceType`) | Relie une mesure concrète à son objectif, aux menaces qu'elle atténue et à sa preuve |
| **Qualification & Pilotage** | `QUALIFIES_AS` (`UseCase/App→RiskClass`), `SANCTIONED_BY` (`Norm→Sanction`), `EXCEPTION_TO` (`Exception→Norm`), `MILESTONE_FOR` (`Milestone→Norm/RiskClass`) | Qualification Annexe III, sanctions Art. 99/101 et échéances Art. 113 |
| **Inter-référentiels & Versions** | `MAPS_TO` *(cross-source uniquement)*, `SUPERSEDES`, `RENAMED_TO`, `EQUIVALENT_TO` | Ponts entre référentiels distincts et suivi d'éditions (ex. OWASP 2025 ↔ 2026) |

### Contraintes dures bloquantes (`ontology/validate.py`)
- **Jamais de `MITIGATES` vers `ProhibitedUse`** : une pratique interdite (AI Act Art. 5) ne se « mitige » pas, elle s'interdit.
- **Jamais de `MAPS_TO` intra-référentiel** : `MAPS_TO` relie exclusivement deux référentiels distincts.
- **Jamais de `Sanction` attachée directement à `SystemeIA`** : une sanction porte toujours sur la violation d'une `Norm` (`SANCTIONED_BY`).
- **Absence de cycle `SUBCLASS_OF`** et **preuve littérale R4** obligatoire pour toute assertion `rule`/`llm`.

---

## 6. Fonctionnement du moteur d'analyse (de la saisie au graphe)

```
Saisie libre (FR/EN, ≤ 8000 car., jamais journalisée — R8)
  │
  ├─ 1. Extraction de situation (nlu/situation.py)
  │     • Détection hors-périmètre (renvoie vide si ni IA ni Cyber)
  │     • Défense anti-injection (balisage <user_input>, retrait des motifs d'injection)
  │     • Enrichissement LLM local (Ollama qwen2.5:7b, T=0, JSON strict) : rôle, secteur, indice qualification, termes EN
  │
  ├─ 2. Ancrage ontologique (nlu/anchor.py)
  │     • Correspondance exacte / approximée / non couverte sur les concepts canoniques
  │
  ├─ 3. Traversée multi-sauts (retrieve/traverse.py)
  │     • Héritage SUBCLASS_OF + recherche fulltext bilingue (FR→EN + normalisation "Article N" → "Art. N")
  │     • Expansion BFS jusqu'à profondeur 1–3 avec conservation du chemin explicatif ("Pourquoi ?")
  │
  ├─ 4. Score déterministe (retrieve/score.py — docs/SCORING.md)
  │     • Décroissance par distance + poids d'arête + chevauchement lexical + priorité obligations/rôle
  │     • Bris d'égalité sur node.id (classement reproductible)
  │
  └─ 5. Assemblage & Visualisation (retrieve/assemble.py + web/)
        • Synthèse exécutive (rôle, indice qualification, Top 3 obligations/risques/mesures/sanctions)
        • Graphe agrégé à 6 familles (compteurs cliquables → détail coloré par référentiel)
        • Vue Par référentiel (synthétique par défaut, dépliable, filtrable, exportable MD/JSON)
```

---

## 7. Sources chargées & Gouvernance (R1–R13)

| Périmètre | Sources officielles chargées | Nœuds | Contrôle indépendant (`verify --strict`) |
|---|---|---|---|
| **Réglementation UE** | AI Act (UE) 2024/1689 (EN + FR officiel) + Omnibus 2026/1744 + Annexe III | 2 049 | `OK` |
| **Gouvernance & Risques IA** | NIST AI RMF 1.0 (701), NIST AI 600-1 (224), NIST AI 100-2 E2025 (43), NIST Cyber AI Profile IR 8596 (109) | 1 077 | `OK` |
| **Menaces & Attaques IA** | MITRE ATLAS v2026.10 (358), OWASP LLM 2025 (36), OWASP LLM 2026 (43), OWASP Agentic 2026 (16) | 453 | `OK` |
| **Cybersécurité (Tier 2)** | NIST CSF 2.0 (225), NIST SP 800-53 r5 (344), MITRE D3FEND (466) | 1 035 | `OK` |
| **Concepts canoniques** | Ontologie `terminologie-v0.1` (6 familles) | 123 | `OK` |
| **Normes ISO ciblées (R9)** | ISO/IEC 42001, ISO/IEC 27090, ISO/IEC 27001 (périmètre IA) | 0 *(payantes : aucun texte embarqué)* | Conforme R9 |
| **Exigences internes** | Import Excel (`cartographe ingest-internal --xlsx`) | Selon fichier client | Prêt |

### Garanties clés pour la direction
- **Zéro donnée inventée (R1/R2)** : tous les contenus proviennent des sites officiels des éditeurs, hachés en SHA-256 (`data/raw/`).
- **Reproductibilité (R10)** : `make rebuild` reconstruit le même graphe à partir des fichiers bruts et curés.
- **Confidentialité (R8)** : le texte saisi n'est jamais écrit sur disque ni dans les logs ; le LLM (`qwen2.5:7b`) tourne en local sur la machine.
- **Honnêteté & Revue humaine (R6/R7)** : l'outil ne rend jamais de verdict juridique et n'affiche « validé » qu'après une action humaine explicite persistée dans `human_reviews.yaml`.
