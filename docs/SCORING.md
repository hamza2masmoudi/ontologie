# SCORING.md — Fonction de score et seuils de Cartographe

## 1. Principe

Le classement des nœuds restitués par Cartographe est **entièrement déterministe** (`src/cartographe/retrieve/score.py`), paramétré par `config/thresholds.yaml`, avec bris d'égalité systématique sur `node.id`.

## 2. Formule de score

Pour chaque nœud $v$ atteint à une distance $d \ge 0$ d'une ancre de score $a \in [0, 1]$ le long d'un chemin d'arêtes $E = (e_1, \dots, e_d)$ :

$$\text{score}(v) = \text{clip}_{[0, 1]}\Big( a \cdot \frac{1}{1 + \lambda \cdot d} \cdot \bar{w}(E) + 0.25 \cdot \text{lex}(q, v) + b_{\text{rev}}(v) + b_{\text{force}}(v) \Big)$$

où :
- $\lambda = 0.45$ (`distance_decay`) : décroissance monotone avec le nombre de sauts.
- $\bar{w}(E)$ : moyenne des poids d'arêtes traversées (`IMPOSES_ON`/`APPLIES_TO` = 1.00, `SANCTIONED_BY` = 0.95, `MITIGATES` = 0.92, `TARGETS` = 0.90, `ACHIEVES` = 0.85, `MAPS_TO` = 0.72, `PART_OF` = 0.65).
- $\text{lex}(q, v) \in [0, 1]$ : chevauchement lexical entre la requête et le nœud.
- $b_{\text{rev}}(v)$ : bonus/malus de provenance (`validated`: +0.12, `asserted_by=source`: +0.08, `needs_human_review`: -0.05).
- $b_{\text{force}}(v)$ : pondération de la force normative (`Obligation légale`: +0.15, `Exigence certifiable`: +0.10, `Recommandation`: +0.05).

## 3. Seuils d'ancrage (`config/thresholds.yaml`)

- `exact_threshold`: **0.72** — au-delà, l'entité est classée « reconnue ».
- `approx_threshold`: **0.35** — entre 0.35 et 0.72, l'entité est classée « approximée » avec le concept le plus proche affiché.
- En dessous de 0.35 : « non couverte ».

## 4. Hors-périmètre et défense contre l'injection

- Une saisie ne contenant aucun signal IA ou Cyber (`src/cartographe/nlu/cues.yaml`) renvoie une réponse vide et un message explicite.
- Les motifs d'injection de prompt sont détectés, signalés dans `warnings`, et retirés du texte analysé sans effet sur le classement.
