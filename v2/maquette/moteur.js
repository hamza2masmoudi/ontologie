// moteur.js — Traitement déterministe d'une question sur l'ontologie.
// Chaque étape garde sa trace pour la vue « Traitement ».

/* ---------- Normalisation des mots ---------- */
const sansAccents = s => s.replace(/œ/g, 'oe').replace(/æ/g, 'ae').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
// Racine simple : sans accents, sans pluriel, sans « e » final (données → donne, modèle → model)
function racine(mot) {
  let r = sansAccents(mot);
  if (r.length > 3 && /[sx]$/.test(r)) r = r.slice(0, -1);
  if (r.length > 4 && r.endsWith('e')) r = r.slice(0, -1);
  return r;
}
// Motifs de référence : « art. 15 », « A.7.5 », « GOVERN 1.6 », « AML.T0051 ».
// Côté nœud on indexe aussi les niveaux parents (A.7 pour A.7.5, GOVERN 1 pour GOVERN 1.6).
const parents = (prefixe, chemin) => {
  const morceaux = chemin.split('.');
  const debut = prefixe === 'iso' ? 2 : 1;
  return morceaux.slice(debut - 1).map((_, k) => prefixe + morceaux.slice(0, debut + k).join('.'));
};
const MOTIFS_REF = [
  { re: /\bart(?:icle)?s?\.?\s*(\d+)/gi, cles: m => [`art${m[1]}`] },
  { re: /\b(A\.\d+(?:\.\d+)*)/g, cles: m => parents('iso', m[1].toLowerCase()) },
  { re: /\b(GOVERN|MAP|MEASURE|MANAGE)\s+(\d+(?:\.\d+)?)/gi, cles: m => parents(m[1].toLowerCase(), m[2]) },
  { re: /\bAML\.([TM]\d{4})/gi, cles: m => [`aml${m[1].toLowerCase()}`] },
];
function extraireReferences(texte, avecParents) {
  const cles = [];
  MOTIFS_REF.forEach(({ re, cles: f }) => {
    for (const m of texte.matchAll(re)) { const c = f(m); cles.push(...(avecParents ? c : [c.at(-1)])); }
  });
  return cles;
}
const decouper = texte => texte.match(/[\p{L}\p{N}]+/gu) || [];
const arrondi = x => Math.round(x * 100) / 100;

/* ---------- Ontologie chargée depuis ontologie.js ---------- */
const FAMILLES = Object.fromEntries(ONTOLOGIE.schema.familles.map(f => [f.cle, {
  label: f.label, hint: f.precision, contenu: f.contenu, prefixe: f.prefixe, ...APPARENCE[f.cle] }]));
const RELATION_INVERSE = Object.fromEntries(ONTOLOGIE.schema.relations.map(r => [r.nom, r.inverse]));

// Poids des termes : mot du nom = 1, de la description = 0,4, de la source = 0,6 pour le Socle
// (c'est sa référence) et 0,3 ailleurs (simple renvoi vers un article)
const POIDS = { nom: 1, source: 0.6, description: 0.4 };
const POIDS_REFERENCE = 2; // une référence explicite (art. 15, A.7.5, GOVERN 1.6, AML.T0051) compte double
function indexer(n) {
  const kw = {};
  const poidsChamps = { ...POIDS, source: n.famille === 'socle' ? POIDS.source : 0.3 };
  for (const [champ, poids] of Object.entries(poidsChamps)) {
    decouper(n[champ] || '').forEach(m => {
      if (MOTS_VIDES.has(sansAccents(m)) || m.length < 2) return;
      const r = racine(m);
      kw[r] = Math.max(kw[r] || 0, poids);
    });
    // Références (article, clause ISO, sous-catégorie NIST, technique ATLAS) : nom et source seulement
    if (champ !== 'description') {
      extraireReferences(n[champ] || '', true).forEach(cle => { kw[cle] = Math.max(kw[cle] || 0, poids * POIDS_REFERENCE); });
    }
  }
  return kw;
}
const NOEUDS = ONTOLOGIE.noeuds.map(n => ({
  id: n.id, fam: n.famille, label: n.nom, desc: n.description, source: n.source, props: n.proprietes || {}, kw: indexer(n) }));
const RELATIONS = ONTOLOGIE.relations.map(r => [r.source, r.relation, r.cible]);
const PROPS_REL = Object.fromEntries(ONTOLOGIE.relations.map(r => [`${r.source}|${r.relation}|${r.cible}`, r.proprietes || {}]));
const PAR_ID = Object.fromEntries(NOEUDS.map(n => [n.id, n]));
const VOCABULAIRE = new Set(NOEUDS.flatMap(n => Object.keys(n.kw)));
// Rareté d'un terme (0 à 1) : un terme présent dans presque tous les nœuds compte peu
const NB_NOEUDS_TERME = {};
NOEUDS.forEach(n => Object.keys(n.kw).forEach(t => { NB_NOEUDS_TERME[t] = (NB_NOEUDS_TERME[t] || 0) + 1; }));
const rarete = t => arrondi(Math.log(1 + NOEUDS.length / NB_NOEUDS_TERME[t]) / Math.log(1 + NOEUDS.length));
const INTENTION_DE = {};
Object.entries(INTENTIONS).forEach(([fam, niveaux]) => Object.entries(niveaux).forEach(([force, mots]) =>
  mots.split(' ').filter(Boolean).forEach(m => { INTENTION_DE[racine(m)] = { fam, force }; })));

/* ---------- Normalisation élargie : synonymes, famille de mots, orthographe, LLM ---------- */
const FACTEURS = { exact: 1, 'référence': 1, synonyme: 0.9, 'famille de mots': 0.8, orthographe: 0.7, LLM: 0.7 };
const VOCAB_LISTE = [...VOCABULAIRE].filter(t => !/^(art|iso|govern|map|measure|manage|aml)/.test(t) || !/\d/.test(t));
const SYNONYMES = {};
GROUPES_SYNONYMES.forEach(g => {
  const racines = [...new Set(g.split(' ').map(racine))];
  racines.forEach(r => { SYNONYMES[r] = [...new Set([...(SYNONYMES[r] || []), ...racines.filter(x => x !== r)])]; });
});
const motUtile = t => VOCABULAIRE.has(t) && !INTENTION_DE[t] && !MOTS_VIDES.has(t);
const parFrequence = (a, b) => (NB_NOEUDS_TERME[b] || 0) - (NB_NOEUDS_TERME[a] || 0);
function distance(a, b, max) {          // Levenshtein avec arrêt anticipé
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let prec = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const cour = [i];
    let minLigne = i;
    for (let j = 1; j <= b.length; j++) {
      cour[j] = Math.min(prec[j] + 1, cour[j - 1] + 1, prec[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      minLigne = Math.min(minLigne, cour[j]);
    }
    if (minLigne > max) return max + 1;
    prec = cour;
  }
  return prec[b.length];
}
// Renvoie les termes de l'ontologie que capte un mot de la question, avec leur origine
function normaliserMot(r, equivalentsLLM = []) {
  const trouves = new Map();
  const ajouter = (t, origine, via) => {
    if (!motUtile(t)) return;
    const f = FACTEURS[origine];
    if (!trouves.has(t) || trouves.get(t).facteur < f) trouves.set(t, { t, origine, facteur: f, via });
  };
  if (VOCABULAIRE.has(r)) ajouter(r, 'exact');
  (SYNONYMES[r] || []).forEach(x => ajouter(x, 'synonyme', x));
  if (r.length >= 6) {                    // même famille : préfixe commun d'au moins 6 lettres
    const n = 6;
    VOCAB_LISTE.filter(t => t !== r && t.length >= 5 && t.slice(0, n) === r.slice(0, n)).sort(parFrequence).slice(0, 3)
      .forEach(t => ajouter(t, 'famille de mots', t));
  }
  if (!trouves.size && r.length >= 4) {   // faute de frappe : 1 lettre d'écart (2 pour les mots longs)
    const max = r.length >= 8 ? 2 : 1;
    VOCAB_LISTE.filter(t => t.length >= 4 && distance(r, t, max) <= max).sort(parFrequence).slice(0, 2)
      .forEach(t => ajouter(t, 'orthographe', t));
  }
  equivalentsLLM.forEach(eq => decouper(eq).forEach(m => {
    const x = racine(m);
    if (!MOTS_VIDES.has(sansAccents(m))) ajouter(x, 'LLM', eq);
  }));
  return [...trouves.values()].sort((a, b) => b.facteur - a.facteur);
}

const VOISINS = {};
NOEUDS.forEach(n => { VOISINS[n.id] = []; });
RELATIONS.forEach(([s, r, t]) => {
  VOISINS[s].push({ id: t, rel: r, sens: 'direct' });
  VOISINS[t].push({ id: s, rel: r, sens: 'inverse' });
});

/* ---------- Réglages du traitement ---------- */
const SEUIL_ENTREE = 0.45;   // un nœud candidat est retenu s'il atteint 45 % du meilleur score
const SEUIL_REPONSE = 0.5;   // une réponse est retenue si elle atteint 50 % de la meilleure
const MAX_REPONSES = 8;
const MAX_CONTEXTE = 12;     // nœuds de contexte affichés au plus dans l'artefact
const SEUIL_FREQUENT = 0.3;   // un terme présent dans plus de 30 % des nœuds est jugé trop fréquent
const PROPAGATION = [1, 0.8, 0.3]; // poids selon la distance (0, 1 ou 2 sauts)

function relationEntre(a, b) {
  const v = VOISINS[a].find(x => x.id === b);
  if (!v) return null;
  return v.sens === 'direct' ? { de: a, rel: v.rel, vers: b } : { de: b, rel: v.rel, vers: a };
}

// Parcours en largeur jusqu'à maxD sauts : id → { d, chemin }
function parcours(depart, maxD) {
  const vus = new Map([[depart, { d: 0, chemin: [depart] }]]);
  let front = [depart];
  for (let d = 1; d <= maxD; d++) {
    const suivant = [];
    front.forEach(id => VOISINS[id].forEach(v => {
      if (!vus.has(v.id)) {
        vus.set(v.id, { d, chemin: [...vus.get(id).chemin, v.id] });
        suivant.push(v.id);
      }
    }));
    front = suivant;
  }
  return vus;
}

function analyser(question, options = {}) {
  // 1. Découpage + 2. Normalisation
  // Les références (« article 15 », « A.7.5 », « GOVERN 1.6 », « AML.T0051 ») deviennent un seul jeton
  const refs = [];
  let texte = question;
  MOTIFS_REF.forEach(({ re, cles }) => {
    texte = texte.replace(re, (...m) => {
      const cle = cles(m).at(-1);
      if (!VOCABULAIRE.has(cle)) return m[0];
      refs.push({ texte: m[0], cle });
      return ` zzref${refs.length - 1}zz `;
    });
  });
  const mots = decouper(texte);
  const DEMONSTRATIFS = new Set(['ce', 'cet', 'cette', 'ces', 'son', 'sa', 'ses', 'leur', 'leurs']);
  const jetons = mots.map((mot, i) => {
    const ref = /^zzref(\d+)zz$/.exec(mot);
    if (ref) {
      const { texte: t, cle: c } = refs[+ref[1]];
      return { i, mot: t, cle: t, racine: c, statut: 'garde', terme: c, termes: [{ t: c, origine: 'référence', facteur: 1 }], intention: null, reference: true };
    }
    const cle = sansAccents(mot);
    if (MOTS_VIDES.has(cle)) return { i, mot, cle, statut: 'vide', note: 'mot vide' };
    const r = racine(mot);
    // Un mot d'intention indique la famille recherchée ; il n'est pas utilisé comme terme de recherche
    const intention = INTENTION_DE[r]?.fam || null;
    const force = INTENTION_DE[r]?.force || null;
    // « ce système », « ses risques » : renvoie à la partie précédente ou au contexte, pas un terme à chercher
    const anaphore = options.anaphore && i > 0 && DEMONSTRATIFS.has(sansAccents(mots[i - 1]));
    if (anaphore && !intention) return { i, mot, cle, statut: 'vide', note: 'renvoie au contexte' };
    const termes = intention ? [] : normaliserMot(r, options.llm?.equivalents?.[cle] || []);
    if (!termes.length && !intention) return { i, mot, cle, racine: r, statut: 'inconnu', note: 'absent de l\'ontologie' };
    return { i, mot, cle, racine: r, statut: 'garde', terme: termes[0]?.t || null, termes, intention, force };
  });

  // Intention (famille recherchée) : premier mot fort, à défaut premier mot faible
  const votes = {};
  jetons.forEach(j => { if (j.intention) votes[j.intention] = (votes[j.intention] || 0) + 1; });
  const decisif = jetons.find(j => j.force === 'fort') || jetons.find(j => j.force === 'faible') || null;
  let intention = decisif?.intention || null;
  if (decisif) decisif.decisif = true;
  const intentionLLM = !intention && options.llm?.famille && FAMILLES[options.llm.famille] ? options.llm.famille : null;
  if (intentionLLM) intention = intentionLLM;
  // Termes trop fréquents (> 30 % des nœuds) ignorés si la question contient des termes plus rares
  const frequent = t => NB_NOEUDS_TERME[t] / NOEUDS.length > SEUIL_FREQUENT;
  if (jetons.some(j => (j.termes || []).some(x => !frequent(x.t)))) {
    jetons.forEach(j => {
      if (!j.termes?.length) return;
      const avant = j.termes;
      j.termes = avant.filter(x => !frequent(x.t));
      if (!j.termes.length && !j.intention) {
        Object.assign(j, { statut: 'frequent', note: `trop fréquent (${NB_NOEUDS_TERME[avant[0].t]} nœuds sur ${NOEUDS.length})`, terme: null });
      } else j.terme = j.termes[0]?.t || null;
    });
  }
  const facteurs = {};
  jetons.forEach(j => (j.termes || []).forEach(x => { facteurs[x.t] = Math.max(facteurs[x.t] || 0, x.facteur); }));
  const termes = Object.keys(facteurs);

  // 3. Correspondance termes → nœuds
  // Chaque mot de la question compte une seule fois : avec le meilleur de ses termes pour ce nœud
  const groupesTermes = jetons.filter(j => j.termes?.length).map(j => j.termes);
  const candidats = NOEUDS.map(n => {
    const details = [];
    groupesTermes.forEach(g => {
      let meilleur = null;
      g.forEach(x => {
        if (!n.kw[x.t]) return;
        const apport = n.kw[x.t] * rarete(x.t) * x.facteur;
        if (!meilleur || apport > meilleur.apport) meilleur = { t: x.t, poids: n.kw[x.t], rarete: rarete(x.t), facteur: x.facteur, apport };
      });
      if (meilleur && !details.some(d => d.t === meilleur.t)) details.push(meilleur);
    });
    return { noeud: n, trouves: details.map(d => d.t), details, score: arrondi(details.reduce((s, d) => s + d.apport, 0)) };
  }).filter(c => c.score > 0).sort((a, b) => b.score - a.score);
  const max = candidats[0]?.score || 0;
  const seuilEntree = arrondi(max * SEUIL_ENTREE);
  candidats.forEach(c => {
    c.garde = c.score >= seuilEntree;
    c.raison = c.garde ? "point d'entrée" : `${c.score} < seuil ${seuilEntree}`;
  });
  const entrees = candidats.filter(c => c.garde);
  // Question enchaînée : sans point d'entrée propre, on part des réponses précédentes (ou du contexte décrit)
  const herites = !entrees.length && options.heritage?.length ? options.heritage : [];
  const contexte = options.contexte || [];
  [...herites.map(h => ({ ...h, raison: options.raisonHeritage || 'hérité de la partie précédente' })),
   ...contexte.map(h => ({ ...h, score: arrondi(h.score * 0.5), raison: 'contexte décrit dans la question' }))]
    .forEach(h => {
      if (entrees.some(e => e.noeud.id === h.id)) return;
      // entrées héritées à poids égal : aucune ne doit écraser les autres
      const e = { noeud: PAR_ID[h.id], trouves: [], details: [], score: h.raison === 'contexte décrit dans la question' && contexte.includes(h) ? 0.5 : 1, garde: true, raison: h.raison, herite: true };
      entrees.push(e);
      candidats.push(e);
    });

  // 4. Parcours du graphe vers la famille recherchée
  let reponses = [], seuilReponse = null;
  if (intention) {
    const acc = new Map();
    entrees.forEach(e => {
      parcours(e.noeud.id, 2).forEach((info, id) => {
        if (PAR_ID[id].fam !== intention) return;
        const apport = e.score * PROPAGATION[info.d];
        if (!acc.has(id)) acc.set(id, { noeud: PAR_ID[id], score: 0, chemins: [] });
        const a = acc.get(id);
        a.score += apport;
        a.chemins.push({ depuis: e.noeud.id, d: info.d, chemin: info.chemin, apport: arrondi(apport) });
      });
    });
    // Classement par score total ; retenue si son meilleur chemin atteint 50 % du meilleur chemin trouvé
    reponses = [...acc.values()].map(a => ({ ...a, score: arrondi(a.score),
      meilleurChemin: arrondi(Math.max(...a.chemins.map(c => c.apport))) })).sort((a, b) => b.score - a.score);
    seuilReponse = arrondi(Math.max(0, ...reponses.map(r => r.meilleurChemin)) * SEUIL_REPONSE);
    reponses.forEach((r, k) => {
      if (r.meilleurChemin < seuilReponse) { r.garde = false; r.raison = `meilleur chemin ${r.meilleurChemin} < seuil ${seuilReponse}`; }
      else if (k >= MAX_REPONSES) { r.garde = false; r.raison = `au-delà des ${MAX_REPONSES} premiers`; }
      else { r.garde = true; r.raison = 'retenu'; }
    });
  } else {
    seuilReponse = arrondi((entrees[0]?.score || 0) * SEUIL_REPONSE);
    reponses = entrees.map((e, k) => {
      const garde = e.score >= seuilReponse && k < MAX_REPONSES;
      return { noeud: e.noeud, score: e.score, garde,
        raison: garde ? 'retenu' : e.score < seuilReponse ? `${e.score} < seuil ${seuilReponse}` : `au-delà des ${MAX_REPONSES} premiers`,
        chemins: [{ depuis: e.noeud.id, d: 0, chemin: [e.noeud.id], apport: e.score }] };
    });
  }

  // 5. Sous-graphe de l'artefact : entrées + réponses retenues + leur contexte direct
  // « mesures prioritaires / urgentes / critiques » : on ne garde que les mesures P1 (s'il y en a)
  if (intention === 'mesure' && /prioritair|prioris|urgent|critique|en priorit/i.test(question)) {
    reponses.forEach(r => {
      const p = r.noeud.props.priorite;
      if (r.garde && p && !p.startsWith('P1')) { r.garde = false; r.raison = `non prioritaire (${p.split(' ')[0]})`; }
    });
  }
  const retenues = reponses.filter(r => r.garde);
  const ids = new Set(entrees.map(e => e.noeud.id));
  retenues.forEach(r => {
    ids.add(r.noeud.id);
    r.chemins.forEach(c => c.chemin.forEach(x => ids.add(x)));
  });
  // Contexte : les voisins les plus reliés aux réponses, limité pour garder un graphe lisible
  const liensContexte = {};
  retenues.forEach(r => VOISINS[r.noeud.id].forEach(v => {
    if (!ids.has(v.id)) liensContexte[v.id] = (liensContexte[v.id] || 0) + 1;
  }));
  Object.entries(liensContexte).sort((a, b) => b[1] - a[1]).slice(0, MAX_CONTEXTE).forEach(([id]) => ids.add(id));
  const aretes = RELATIONS.filter(([s, , t]) => ids.has(s) && ids.has(t));

  return { question, jetons, votes, intention, intentionLLM, llm: !!options.llm, termes, candidats, seuilEntree, entrees, reponses, seuilReponse,
    retenues, sousGraphe: { ids: [...ids], aretes } };
}

/* ---------- Questions complexes : découpage et enchaînement ---------- */
const MOT_INTENTION = m => INTENTION_DE[racine(m)]?.force === 'fort';
// Coupe aux fins de phrase, puis avant un mot interrogatif précédé de « et », « , » ou « puis ».
// « Quelles menaces et mesures … » (deux familles demandées) devient deux sous-questions.
function decouperQuestion(q) {
  const segments = [];
  q.split(/(?<=[?.!;])\s+/).map(p => p.trim()).filter(Boolean).forEach(p => {
    p.split(/\s*(?:,\s*(?:et\s+)?|\s+et\s+|\s+puis\s+)(?=(?:quel(?:le)?s?|qui|comment|combien|lesquel(?:le)?s?|que|qu')\b)/i)
      .map(s => s.trim()).filter(Boolean).forEach(s => {
        const m = /^(quel(?:le)?s?)\s+(\S+)\s+et\s+(\S+)\s+(.*)$/i.exec(s);
        if (m && MOT_INTENTION(m[2]) && MOT_INTENTION(m[3]) && INTENTION_DE[racine(m[2])].fam !== INTENTION_DE[racine(m[3])].fam) {
          segments.push(`${m[1]} ${m[2]} ${m[4]}`, `${m[1]} ${m[3]} ${m[4]}`);
        } else segments.push(s);
      });
  });
  return segments;
}

// Lacunes (« pas de … », « … n'est demandée qu'au-delà de … ») et existant (« … est déjà en place »)
function extraireLacunes(texte) {
  const nettoyer = t => t.replace(/^(?:mais|et|or|alors que|car)\s+/i, '').replace(/^(?:une?|des|les?|la|l')\s*/i, '').trim();
  const dernierePartie = t => nettoyer(t.split(/\s+(?:et|mais|alors que)\s+|,\s*/).pop());
  const lacunes = [], existants = [];
  for (const m of texte.matchAll(/\b(?:il n'y a pas de|il n'y a pas d'|pas de|pas d'|aucune?|sans|absence de|manque de|n'avons pas de|ne disposons pas de)\s*([^,.;:?!]+)/gi)) {
    const t = nettoyer(m[1].split(/\s+(?:et|mais|alors que)\s+(?=(?:une?|la|le|les|l'|des|aucun)\b)/i)[0]);
    if (t.split(' ').length <= 10) lacunes.push(t);
  }
  for (const m of texte.matchAll(/([^.;:?!]+?)\s+n'(?:est|sont)\s+(?:demandée?s?|requise?s?|exigée?s?|prévue?s?|faite?s?|réalisée?s?|activée?s?)\s+qu'(?:au-delà|à partir|au-dessus|au dessus)\s+(?:de\s+|d')([^,.;:?!]+)/gi)) {
    lacunes.push(`${dernierePartie(m[1])} (seulement au-delà de ${m[2].trim()})`);
  }
  for (const m of texte.matchAll(/([^.;:?!]+?)\s+(?:est|sont)\s+déjà\s+(?:en place|déployée?s?|active?s?|mise?s? en place|opérationnelle?s?)/gi)) {
    existants.push(dernierePartie(m[1]));
  }
  return { lacunes, existants };
}
// Mesures qui correspondent le mieux à une courte phrase (lacune ou existant)
function mesuresPour(phrase, risques = new Set()) {
  const groupes = decouper(phrase).filter(m => !MOTS_VIDES.has(sansAccents(m))).map(m => normaliserMot(racine(m)));
  const scores = NOEUDS.filter(n => n.fam === 'mesure').map(n => ({ id: n.id,
    s: groupes.reduce((a, g) => a + Math.max(0, ...g.filter(x => n.kw[x.t]).map(x => n.kw[x.t] * rarete(x.t) * x.facteur)), 0)
       * (VOISINS[n.id].some(v => v.rel === 'atténue' && risques.has(v.id)) ? 2 : 1) })).filter(x => x.s > 0).sort((a, b) => b.s - a.s);
  return scores.filter(x => x.s >= (scores[0]?.s || 0) * 0.6).slice(0, 2).map(x => x.id);
}

// Référentiels cités dans la question, intégrés ou non à l'ontologie
const REFERENTIELS_CONNUS = [
  { re: /\b(AI Act|IA Act|RIA|règlement (?:européen )?sur l'IA)\b/i, nom: 'AI Act' },
  { re: /\bISO(?:\/IEC)?\s*42001\b/i, nom: 'ISO/IEC 42001' },
  { re: /\bISO(?:\/IEC)?\s*27090\b/i, nom: 'ISO/IEC 27090' },
  { re: /\bISO(?:\/IEC)?\s*27001\b/i, nom: 'ISO/IEC 27001' },
  { re: /\bISO(?:\/IEC)?\s*23894\b/i, nom: 'ISO/IEC 23894' },
  { re: /\b(NIST\s*)?AI\s*RMF\b/i, nom: 'NIST AI RMF' },
  { re: /\b(NIST\s*)?(SP\s*)?800-53\b/i, nom: 'NIST SP 800-53' },
  { re: /\bD3FEND\b/i, nom: 'MITRE D3FEND' },
  { re: /\bATLAS\b/, nom: 'MITRE ATLAS' },
  { re: /\bOWASP\b/i, nom: 'OWASP LLM Top 10' },
  { re: /\b(RGPD|GDPR)\b/i, nom: 'RGPD' },
  { re: /\bNIS\s*2\b/i, nom: 'NIS 2' },
  { re: /\bDORA\b/, nom: 'DORA' },
  { re: /\b(CRA|Cyber Resilience Act)\b/, nom: 'Cyber Resilience Act' },
];
const REFERENTIELS_PRESENTS = new Set(NOEUDS.filter(n => n.fam === 'socle' && n.props.referentiel).map(n => n.props.referentiel));
if (NOEUDS.some(n => n.id.includes('-AML-'))) REFERENTIELS_PRESENTS.add('MITRE ATLAS');
function referentielsCites(q) {
  const cites = REFERENTIELS_CONNUS.filter(r => r.re.test(q)).map(r => r.nom);
  return { presents: cites.filter(n => REFERENTIELS_PRESENTS.has(n)), absents: cites.filter(n => !REFERENTIELS_PRESENTS.has(n)) };
}

// Réponses « socle » regroupées par référentiel cité ; un référentiel sans réponse directe est complété
// par ses nœuds qui prescrivent les mêmes mesures que les autres réponses
function grouperParReferentiel(res, presents, contexteIds = []) {
  const socles = presents.filter(r => r !== 'MITRE ATLAS');
  if (res.intention !== 'socle' || !socles.length) return null;
  const scoreDe = {};
  [...res.reponses, ...res.candidats].forEach(r => { scoreDe[r.noeud.id] = Math.max(scoreDe[r.noeud.id] || 0, r.score || 0); });
  const mesuresLiees = new Set(res.reponses.slice(0, 15).flatMap(r => VOISINS[r.noeud.id].filter(v => v.rel === 'prescrit').map(v => v.id)));
  return socles.map(ref => {
    const duContexte = contexteIds.filter(id => PAR_ID[id].props.referentiel === ref);
    const atteints = Object.keys(scoreDe).filter(id => PAR_ID[id].fam === 'socle' && PAR_ID[id].props.referentiel === ref)
      .sort((a, b) => scoreDe[b] - scoreDe[a]);
    let ids = [...new Set([...duContexte, ...atteints])].slice(0, 6);
    if (ids.length < 3) {           // complété par les nœuds du référentiel qui prescrivent les mêmes mesures
      const compte = {};
      mesuresLiees.forEach(m => VOISINS[m].forEach(v => {
        if (v.rel === 'prescrit' && PAR_ID[v.id].props.referentiel === ref) compte[v.id] = (compte[v.id] || 0) + 1;
      }));
      ids = [...new Set([...ids, ...Object.entries(compte).sort((a, b) => b[1] - a[1]).map(([id]) => id)])].slice(0, 4);
    }
    return { referentiel: ref, ids };
  });
}

function analyserQuestion(question, llm = null) {
  const morceaux = decouperQuestion(question);
  const cites = referentielsCites(question);
  const { lacunes, existants } = extraireLacunes(question);
  const simple = morceaux.length < 2 && !lacunes.length && !existants.length;
  if (simple) {
    const res = analyser(question, { llm });
    const descriptif = !res.intention && !/\?\s*$/.test(question) && decouper(question).length >= 12;
    if (!descriptif) {
      res.referentiels = cites;
      res.groupes = grouperParReferentiel(res, cites.presents);
      return res;
    }
  }

  const llmSeg = llm && { equivalents: llm.equivalents };
  const segments = [];
  let contexte = [], precedent = null;
  const analyserPartie = (texte, opts = {}) => {
    const heritage = precedent ? precedent.retenues.map(r => ({ id: r.noeud.id, score: r.score })) : contexte;
    return analyser(texte, { heritage, contexte, anaphore: heritage.length > 0, llm: llmSeg,
      raisonHeritage: precedent ? 'hérité de la partie précédente' : 'contexte décrit dans la question', ...opts });
  };
  const ajouterQuestion = (texte, res, virtuelle = false) => {
    const herite = res.entrees.some(e => e.herite) && !res.entrees.some(e => !e.herite);
    segments.push({ texte, res, role: 'question', herite, virtuelle, depuis: herite ? (precedent ? 'precedent' : 'contexte') : null,
                    intentionPrecedente: precedent?.intention || null });
    precedent = res;
  };
  morceaux.forEach(texte => {
    const res = analyserPartie(texte);
    if (!res.intention && !/\?\s*$/.test(texte)) {   // phrase descriptive → contexte
      // actifs et acteurs évoqués (4 au plus) + nœuds d'autres familles très bien reconnus (4 au plus)
      const propres = res.candidats.filter(c => !c.herite);
      const cibles = propres.filter(c => ['actif', 'acteur'].includes(c.noeud.fam));
      const choisis = cibles.filter(c => c.score >= (cibles[0]?.score || 0) * SEUIL_ENTREE).slice(0, 4);
      const forts = propres.filter(c => ['socle', 'evenement'].includes(c.noeud.fam) && c.score >= (propres[0]?.score || 0) * 0.6).slice(0, 4);
      const retenus = [...choisis, ...forts];
      contexte = contexte.concat((retenus.length ? retenus : res.entrees.filter(e => !e.herite))
        .filter(e => !contexte.some(c => c.id === e.noeud.id)).map(e => ({ id: e.noeud.id, score: e.score })));
      segments.push({ texte, res, role: 'contexte' });
      return;
    }
    ajouterQuestion(texte, res);
  });

  // Description sans question : on en déduit les risques puis les mesures prioritaires
  if (!segments.some(s => s.role === 'question') && contexte.length) {
    const q1 = 'Quels risques menacent ce système ?';
    ajouterQuestion(q1, analyserPartie(q1), true);
    const q2 = 'Quelles mesures prioritaires ?';
    ajouterQuestion(q2, analyserPartie(q2), true);
  }

  // Lacunes signalées → mesures à ajouter ; existant → mesures déjà en place
  const risques = new Set(segments.filter(s => s.role === 'question' && s.res.intention === 'evenement').flatMap(s => s.res.retenues.map(r => r.noeud.id)));
  const lacunesM = lacunes.map(t => ({ texte: t, mesures: mesuresPour(t, risques) })).filter(l => l.mesures.length);
  const idsLacunes = new Set(lacunesM.flatMap(l => l.mesures));
  const existantsM = existants.map(t => ({ texte: t, mesures: mesuresPour(t, risques).filter(id => !idsLacunes.has(id)) })).filter(l => l.mesures.length);
  const dejaEnPlace = new Set(existantsM.flatMap(e => e.mesures));
  segments.filter(s => s.role === 'question' && s.res.intention === 'mesure').forEach(s => {
    s.res.retenues = s.res.retenues.filter(r => !dejaEnPlace.has(r.noeud.id));
    lacunesM.flatMap(l => l.mesures).reverse().forEach(id => {
      if (!s.res.retenues.some(r => r.noeud.id === id)) {
        s.res.retenues.unshift({ noeud: PAR_ID[id], score: 0, garde: true, raison: 'lacune signalée dans la question', chemins: [] });
      }
    });
  });
  segments.forEach(s => { if (s.role === 'question') s.res.groupes = grouperParReferentiel(s.res, cites.presents, contexte.map(c => c.id)); });

  // Résultat fusionné pour le graphe et la fiche
  const questions = segments.filter(s => s.role === 'question');
  const unique = liste => [...new Map(liste.map(x => [x.noeud.id, x])).values()];
  const entrees = unique(segments.flatMap(s => s.res.entrees.filter(e => !e.herite)));
  const retenues = unique(questions.flatMap(s => s.res.retenues));
  const coeur = new Set([...entrees, ...retenues].map(x => x.noeud.id));
  contexte.forEach(c => coeur.add(c.id));
  questions.forEach(s => (s.res.groupes || []).forEach(g => g.ids.forEach(id => coeur.add(id))));
  [...lacunesM, ...existantsM].forEach(l => l.mesures.forEach(id => coeur.add(id)));
  questions.forEach(s => s.res.retenues.forEach(r => r.chemins.forEach(c => c.chemin.forEach(id => coeur.add(id)))));
  const autour = {};
  segments.forEach(s => s.res.sousGraphe.ids.forEach(id => { if (!coeur.has(id)) autour[id] = (autour[id] || 0) + 1; }));
  Object.entries(autour).sort((a, b) => b[1] - a[1]).slice(0, MAX_CONTEXTE).forEach(([id]) => coeur.add(id));
  const ids = [...coeur];
  return {
    question, segments, contexte: contexte.map(c => c.id), referentiels: cites, lacunes: lacunesM, existants: existantsM,
    intention: questions.at(-1)?.res.intention || null,
    entrees, retenues,
    candidats: segments.flatMap(s => s.res.candidats),
    reponses: segments.flatMap(s => s.res.reponses),
    sousGraphe: { ids, aretes: RELATIONS.filter(([a, , b]) => coeur.has(a) && coeur.has(b)) },
  };
}
