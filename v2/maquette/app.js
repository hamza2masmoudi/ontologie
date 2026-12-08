// app.js — Interface de la maquette (vue Chat + artefact graphe, vue Traitement)

const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const couleur = id => FAMILLES[PAR_ID[id].fam].color;

const historique = [];   // résultats d'analyse, un par réponse
let courant = -1;        // résultat affiché dans l'artefact / le traitement
let modeGraphe = 'reponse';
let cy = null;

const PLURIELS = {
  mesure: 'mesure(s)', acteur: 'acteur(s)', pilotage: 'indicateur(s) de pilotage',
  evenement: 'événement(s) redouté(s)', socle: 'référentiel(s) du socle', actif: 'actif(s)',
};
const TITRES = {
  mesure: 'Mesures', acteur: 'Acteurs', pilotage: 'Indicateurs de pilotage',
  evenement: 'Événements redoutés', socle: 'Référentiels', actif: 'Actifs',
};

/* ---------------- Petites aides visuelles ---------------- */
function svgForme(forme, c, t = 12) {
  const h = t / 2;
  const formes = {
    'ellipse': `<circle cx="${h}" cy="${h}" r="${h - 0.5}"/>`,
    'round-rectangle': `<rect x="0.5" y="1.5" width="${t - 1}" height="${t - 3}" rx="3"/>`,
    'cut-rectangle': `<polygon points="3,1.5 ${t - 3},1.5 ${t - 0.5},4.5 ${t - 0.5},${t - 4.5} ${t - 3},${t - 1.5} 3,${t - 1.5} 0.5,${t - 4.5} 0.5,4.5"/>`,
    'hexagon': `<polygon points="${t * .25},1 ${t * .75},1 ${t - 0.5},${h} ${t * .75},${t - 1} ${t * .25},${t - 1} 0.5,${h}"/>`,
    'triangle': `<polygon points="${h},0.5 ${t - 0.5},${t - 1} 0.5,${t - 1}"/>`,
    'diamond': `<polygon points="${h},0.5 ${t - 0.5},${h} ${h},${t - 0.5} 0.5,${h}"/>`,
  };
  return `<svg width="${t}" height="${t}" viewBox="0 0 ${t} ${t}" fill="${c}" aria-hidden="true">${formes[forme] || formes.ellipse}</svg>`;
}
const formeNoeud = (id, t) => { const f = FAMILLES[PAR_ID[id].fam]; return svgForme(f.forme, f.color, t); };

function puce(id, forte = false) {
  return `<span class="puce${forte ? ' forte' : ''}" style="--c:${couleur(id)}" data-noeud="${id}">${esc(PAR_ID[id].label)}</span>`;
}
const listePuces = ids => ids.map(id => puce(id)).join(ids.length > 2 ? ', ' : ' et ');

// Miniature du graphe pour la carte d'artefact
function miniature(res) {
  const g = res.entrees.slice(0, 3).map(e => e.noeud.id), d = res.retenues.slice(0, 4).map(r => r.noeud.id);
  const y = (k, n) => 20 + (k - (n - 1) / 2) * 9;
  let traits = '', points = '';
  g.forEach((a, i) => d.forEach((b, j) => {
    if (res.sousGraphe.aretes.some(([s, , t]) => (s === a && t === b) || (s === b && t === a)) || g.length === 1)
      traits += `<line x1="14" y1="${y(i, g.length)}" x2="38" y2="${y(j, d.length)}" stroke="#394338" stroke-width="1"/>`;
  }));
  g.forEach((a, i) => { points += `<circle cx="14" cy="${y(i, g.length)}" r="3.5" fill="${couleur(a)}"/>`; });
  d.forEach((b, j) => { points += `<circle cx="38" cy="${y(j, d.length)}" r="3" fill="${couleur(b)}"/>`; });
  return `<svg width="52" height="40" viewBox="0 0 52 40" aria-hidden="true">${traits}${points}</svg>`;
}

function titreArtefact(res) {
  if (res.intention && res.retenues.length) return `${TITRES[res.intention]} · ${res.entrees[0].noeud.label}`;
  return res.entrees.length ? res.entrees.map(e => e.noeud.label).slice(0, 2).join(' · ') : 'Aucun résultat';
}

/* ---------------- Légende ---------------- */
$('#legende').innerHTML = Object.values(FAMILLES)
  .map(f => `<span>${svgForme(f.forme, f.color)}${f.label}${f.hint ? ` <em>(${f.hint})</em>` : ''}</span>`).join('')
  + `<span><em>contour = point d'entrée · grand = réponse · pâle = contexte</em></span>`;

/* ---------------- Chat ---------------- */
const messages = $('#messages');
const saisie = $('#saisie');

function ajouterMessage(html, classe) {
  $('#accueil')?.remove();
  const el = document.createElement('div');
  el.className = classe;
  el.innerHTML = html;
  messages.appendChild(el);
  messages.scrollTop = messages.scrollHeight;
  return el;
}

function relationsTexte(id, idsVisibles) {
  const groupes = {};
  VOISINS[id].forEach(v => {
    if (!idsVisibles.has(v.id)) return;
    const verbe = v.sens === 'direct' ? v.rel : RELATION_INVERSE[v.rel];
    (groupes[verbe] = groupes[verbe] || []).push(v.id);
  });
  return Object.entries(groupes).map(([verbe, ids]) => `${verbe} ${ids.map(x => puce(x)).join(' ')}`).join(' · ');
}

/* ---------- Réponse en une phrase ---------- */
const VERBE_PLURIEL = {
  'prescrit': 'prescrivent', 'menace': 'menacent', 'atténue': 'atténuent',
  'met en œuvre': 'mettent en œuvre', 'protège': 'protègent', 'évalue': 'évaluent',
  'définit': 'définissent', 'signale': 'signalent', 'enfreint': 'enfreignent',
};
const GROUPE = {
  mesure:    ['La mesure la plus pertinente', 'Les mesures les plus pertinentes'],
  acteur:    ["L'acteur concerné", 'Les acteurs concernés'],
  pilotage:  ["L'indicateur pertinent", 'Les indicateurs pertinents'],
  evenement: ["L'événement redouté concerné", 'Les événements redoutés concernés'],
  socle:     ['Le référentiel concerné', 'Les référentiels concernés'],
  actif:     ["L'actif concerné", 'Les actifs concernés'],
};
const verbe = (rel, nb) => nb > 1 ? (VERBE_PLURIEL[rel] || rel) : rel;
// Dans une phrase, un nœud du Socle est cité par sa référence courte (« AI Act art. 15§1 »)
const puceCourte = id => PAR_ID[id].fam === 'socle'
  ? `<span class="puce" style="--c:${couleur(id)}" data-noeud="${id}" title="${esc(PAR_ID[id].label)}">${esc(PAR_ID[id].label.split(' — ')[0])}</span>`
  : puce(id);
// Propriétés demandées dans la question (« échéances », « priorité »…) : affichées à côté des nœuds
let proprietesAffichees = [];
const PROPRIETES_DEMANDABLES = [
  [/(échéance|echeance|\bdates?\b|délai|delai|calendrier|\bquand\b)/i, ['application', 'echeance']],
  [/\bpriorit/i, ['priorite']], [/\bgravit/i, ['gravite']], [/\bcriticit/i, ['criticite']], [/\bstatut/i, ['statut']], [/\bcibles?\b/i, ['cible']],
];
function valeurAffichee(id) {
  const n = PAR_ID[id];
  const cle = proprietesAffichees.find(k => n.props[k]);
  return cle ? ` <span class="prop-inline">(${esc([].concat(n.props[cle]).join(', '))})</span>` : '';
}
function enumerer(ids, max = 8) {
  // Deux nœuds au même nom (ex. AI Act et ATLAS) : on ajoute l'identifiant ATLAS ou l'id
  const doublons = new Set(ids.map(id => PAR_ID[id].label).filter((l, k, t) => t.indexOf(l) !== k));
  const affiches = ids.slice(0, max).map(id => doublons.has(PAR_ID[id].label)
    ? puceCourte(id).replace(/<\/span>$/, ` <small>${id.includes('-AML-') ? id.replace(/^\w+-AML-/, 'AML.') : id}</small></span>`)
    : puceCourte(id)).map((html, k) => html + valeurAffichee(ids[k]));
  const reste = ids.length - affiches.length;
  if (reste > 0) affiches.push(`${reste} autre${reste > 1 ? 's' : ''}`);
  return affiches.length > 1 ? `${affiches.slice(0, -1).join(', ')} et ${affiches.at(-1)}` : affiches[0];
}

// Relation partagée par toutes les réponses avec au moins un point d'entrée (même verbe, même sens).
// Renvoie { rel, reponseSujet, entrees } (les points d'entrée concernés) ou null.
function relationCommune(reponses, entrees) {
  let communes = null;
  const concernes = {};
  for (const r of reponses) {
    const cles = new Set();
    entrees.forEach(e => {
      const l = relationEntre(r, e);
      if (!l) return;
      const cle = `${l.rel}|${l.de === r ? 'R' : 'E'}`;
      cles.add(cle);
      (concernes[cle] = concernes[cle] || new Set()).add(e);
    });
    communes = communes ? new Set([...communes].filter(c => cles.has(c))) : cles;
    if (!communes.size) return null;
  }
  const cle = [...communes].sort((a, b) => concernes[a].size - concernes[b].size)[0]; // la plus spécifique
  const [rel, sens] = cle.split('|');
  return { rel, reponseSujet: sens === 'R', entrees: entrees.filter(e => concernes[cle].has(e)) };
}

/* ---------- Phrase calquée sur la question ----------
   On garde les mots de la question et on n'insère que la liste des nœuds trouvés, sans les reformuler. */
const VERBES_IRREGULIERS = {
  met: 'mettent', doit: 'doivent', peut: 'peuvent', fait: 'font', est: 'sont', a: 'ont', va: 'vont',
  prend: 'prennent', suit: 'suivent', prescrit: 'prescrivent', écrit: 'écrivent', décrit: 'décrivent', dit: 'disent',
};
function auPluriel(verbe) {
  const v = verbe.toLowerCase();
  if (VERBES_IRREGULIERS[v]) return VERBES_IRREGULIERS[v];
  if (v.endsWith('e')) return v + 'nt';          // atténue → atténuent
  if (v.endsWith('it')) return v.slice(0, -1) + 'ssent'; // définit → définissent
  return v;
}
const PREPOSITIONS = /^(pour|contre|de|du|des|d'|sur|face|en|dans|à|au|aux|avec|liée?s?|associée?s?|applicables?|nécessaires?|concernant|relatifs?|relatives?)\b/i;
const ADJECTIFS = /^(prioritaires?|principa(?:les?|ux)|clés?|critiques?|urgente?s?|essentielle?s?|majeure?s?|techniques?|organisationnelles?|importante?s?|spécifiques?|concrètes?|adaptée?s?)$/i;
const PRONOMS_OBJET = /^(les|le|la|leur|lui|en|y|se|ne|l'\S*|s'\S*|n'\S*)$/i;
const voyelle = mot => /^[aeiouyhéèêàâîôûœ]/i.test(mot);
const majuscule = t => t.charAt(0).toUpperCase() + t.slice(1);

const CONJ_VOUS = { mets: 'mettez', dois: 'devez', peux: 'pouvez', fais: 'faites', vais: 'allez', veux: 'voulez', sais: 'savez', prends: 'prenez' };
function deuxiemePersonne(t) {
  return t.replace(/\bj'ai\b/gi, 'vous avez').replace(/\bje suis\b/gi, 'vous êtes').replace(/\bnous sommes\b/gi, 'vous êtes').replace(/\bnous avons\b/gi, 'vous avez')
    .replace(/\bje ([a-zàâéèêîôûç]+)/gi, (_, v) => 'vous ' + (CONJ_VOUS[v.toLowerCase()] || (v.endsWith('e') ? v + 'z' : v.endsWith('s') ? v.slice(0, -1) + 'ez' : v + 'ez')))
    .replace(/\bnous ([a-zàâéèêîôûç]+)ons\b/gi, (_, r) => `vous ${r}ez`)
    .replace(/\bnotre\b/gi, 'votre').replace(/\bnos\b/gi, 'vos').replace(/\b(mon|ma)\b/gi, 'votre').replace(/\bmes\b/gi, 'vos');
}
function phraseDepuisQuestion(question, liste, nb) {
  let q = deuxiemePersonne(question.trim().replace(/\s*[?!.]+\s*$/, '').replace(/\s+/g, ' '));
  // Les référentiels cités mais absents de l'ontologie sont signalés à part : on les retire de la phrase
  REFERENTIELS_CONNUS.filter(r => r.re.test(q) && !REFERENTIELS_PRESENTS.has(r.nom))
    .forEach(r => { q = q.replace(new RegExp(r.re.source, 'gi'), ' '); });
  q = q.replace(/\s*\/\s*(?=\s|$)/g, ' ').replace(/\s+/g, ' ').trim();
  if (!q) return null;
  let m;

  // « Quelles sont les mesures pour X » → « Les mesures pour X sont … »
  if ((m = /^quel(?:le)?s?\s+(?:sont|est)\s+(les|la|le|l')\s*(.+)$/i.exec(q))) {
    const pluriel = m[1].toLowerCase() === 'les';
    return `${majuscule(m[1].toLowerCase())}${m[1].endsWith("'") ? '' : ' '}${m[2]} ${pluriel ? (nb > 1 ? 'sont' : 'se résument à') : 'est'} ${liste}.`;
  }
  // « Donne-moi / Liste / Cite les X » → « Les X sont … »
  if ((m = /^(?:donne(?:-moi)?|liste|cite|montre(?:-moi)?|indique(?:-moi)?)\s+(les|la|le|l')\s*(.+)$/i.exec(q))) {
    return `${majuscule(m[1].toLowerCase())}${m[1].endsWith("'") ? '' : ' '}${m[2]} : ${liste}.`;
  }
  // « Quel(le)(s) <nom> <suite> »
  if ((m = /^(quel(?:le)?s?)\s+(\S+)\s*(.*)$/i.exec(q))) {
    const det = m[1].toLowerCase();
    let nom = m[2], suite = m[3];
    while (suite && ADJECTIFS.test(suite.split(' ')[0])) {          // « mesures prioritaires » forme le groupe nominal
      const [adj, ...reste] = suite.split(' ');
      nom += ' ' + adj; suite = reste.join(' ');
    }
    const inversion = /^(\S+?)-(?:t-)?(il|elle|on|ils|elles)\b\s*(.*)$/i.exec(suite);  // « faut-il mettre » → « il faut mettre »
    const pluriel = det.endsWith('s');
    const article = pluriel ? 'Les' : voyelle(nom) ? "L'" : det === 'quelle' ? 'La' : 'Le';
    const groupe = `${article}${article.endsWith("'") ? '' : ' '}${nom}`;
    let relatif = '';
    if (/^\S+(er|ir|re)$/i.test(suite) && !/^(sont|est)$/i.test(suite)) suite = 'à ' + suite;   // « menaces à prioriser »
    else if (suite) {
      const premier = suite.split(' ')[0];
      if (inversion) { suite = `${inversion[2]} ${inversion[1]}${inversion[3] ? ' ' + inversion[3] : ''}`; relatif = "qu'"; }
      else if (/^(sont|est)$/i.test(premier)) suite = suite.slice(premier.length + 1);       // « sont menacés par » → « menacés par »
      else if (PREPOSITIONS.test(suite)) relatif = '';
      else if (PRONOMS_OBJET.test(premier)) relatif = 'qui ';                           // « les prescrivent » : sujet = le groupe nominal
      else if (pluriel && !/ent$/i.test(premier) && !/^(doivent|peuvent)$/i.test(premier)) relatif = voyelle(premier) ? "qu'" : 'que ';
      else relatif = 'qui ';
    }
    if (!relatif && /^\S+(er|ir|re)$/i.test(suite)) suite = 'à ' + suite;            // « menaces prioriser » → « menaces à prioriser »
    const debut = suite ? `${groupe} ${relatif}${suite}` : groupe;
    if (pluriel) return `${debut} ${nb > 1 ? 'sont' : 'se résument à'} ${liste}.`;
    return nb > 1 ? `${debut} : ${liste}.` : `${debut} est ${liste}.`;
  }
  // « Qui <verbe> <suite> » → « C'est X qui … » / « Ce sont X et Y qui … (verbe au pluriel) »
  if ((m = /^qui\s+(.+)$/i.exec(q))) {
    if (nb === 1) return `C'est ${liste} qui ${m[1]}.`;
    const mots = m[1].split(' ');
    let k = 0;
    while (k < mots.length - 1 && /^(en|y|les|le|la|leur|lui|se|ne)$/i.test(mots[k])) k++;   // « qui en est » → verbe = est
    const etait = mots[k].toLowerCase();
    mots[k] = auPluriel(mots[k]);
    if (etait === 'est' && /^(responsable|chargée?|concernée?|impliquée?|tenue?)$/i.test(mots[k + 1] || '')) mots[k + 1] += 's';
    return `Ce sont ${liste} qui ${mots.join(' ')}.`;
  }
  // « Que / Qu'est-ce que / Qu' <suite> » → « Ce que <suite> : … »
  if ((m = /^(?:qu'est-ce (que|qu')\s*|(que)\s+|(qu')\s*)(.+)$/i.exec(q))) {
    const elision = (m[1] || m[2] || m[3]).toLowerCase().endsWith("'");
    return `Ce ${elision ? "qu'" : 'que '}${m[4]} : ${liste}.`;
  }
  // « Comment <infinitif> … » → « Pour <infinitif> … : … »
  if ((m = /^comment\s+((\S+?)(?:er|ir|re)\b.*)$/i.exec(q))) return `Pour ${m[1]} : ${liste}.`;
  return null;
}

const ARTICLE_REF = { 'AI Act': "l'AI Act", 'RGPD': 'le RGPD', 'ISO/IEC 42001': "l'ISO/IEC 42001", 'ISO/IEC 27090': "l'ISO/IEC 27090",
  'NIST AI RMF': 'le NIST AI RMF', 'OWASP LLM Top 10': "l'OWASP LLM Top 10" };
function phraseGroupes(groupes) {
  return `Par référentiel, ce qui s'applique : ` + groupes.map(g => `pour ${ARTICLE_REF[g.referentiel] || g.referentiel}, `
    + (g.ids.length ? enumerer(g.ids, 6) : "aucun élément relié dans l'ontologie")).join(' ; ') + '.';
}
// Acteur nommé dans la question (ex. « livrables DPO ») : mesures qu'il porte parmi celles des réponses
function phraseActeurs(res, retenuesIds) {
  const acteurs = res.entrees.filter(e => !e.herite && e.noeud.fam === 'acteur').map(e => e.noeud.id);
  if (!acteurs.length) return '';
  const socles = new Set([...retenuesIds, ...(res.groupes || []).flatMap(g => g.ids)].filter(id => PAR_ID[id].fam === 'socle'));
  const mesures = new Set([...socles].flatMap(id => VOISINS[id].filter(v => v.rel === 'prescrit').map(v => v.id)));
  retenuesIds.filter(id => PAR_ID[id].fam === 'mesure').forEach(id => mesures.add(id));
  return acteurs.map(a => {
    const portees = VOISINS[a].filter(v => v.rel === 'met en œuvre' && mesures.has(v.id)).map(v => v.id);
    return portees.length ? `Côté ${puce(a)}, cela se traduit par ${enumerer(portees, 6)}.` : '';
  }).join(' ');
}
function phrasesComplements(res) {
  const p = [];
  if (res.lacunes?.length) p.push(`Lacunes signalées : ${res.lacunes.map(l => `« ${esc(l.texte)} » → ${enumerer(l.mesures)}`).join(' ; ')}.`);
  if (res.existants?.length) p.push(`Déjà en place : ${res.existants.map(l => `« ${esc(l.texte)} » (${enumerer(l.mesures)})`).join(' ; ')}.`);
  const abs = res.referentiels?.absents || [];
  if (abs.length) p.push(`${abs.join(' et ')} ${abs.length > 1 ? 'ne sont' : "n'est"} pas encore ${abs.length > 1 ? 'intégrés' : 'intégré'} à l'ontologie : la réponse s'appuie sur les référentiels disponibles.`);
  return p.join(' ');
}

// Question complexe : une phrase par sous-question, reliées par le contexte ou par la partie précédente
const CONNECTEURS = { evenement: 'Face à ces risques', mesure: 'Pour ces mesures', actif: 'Pour ces actifs',
  socle: 'Au regard de ces référentiels', acteur: 'Pour ces acteurs', pilotage: 'Pour ces indicateurs' };
const minusculeDebut = t => (t.startsWith('<') ? t : t.charAt(0).toLowerCase() + t.slice(1));
function phraseComposee(res) {
  const phrases = [];
  let contexteCite = false;
  res.segments.filter(s => s.role === 'question').forEach(s => {
    let p = phraseReponse(s.res, true);
    let prefixe = '';
    if (s.depuis === 'precedent' && s.intentionPrecedente) prefixe = CONNECTEURS[s.intentionPrecedente];
    else if (res.contexte.length && !contexteCite) prefixe = `Dans ce contexte (${enumerer(res.contexte, 4)})`;
    if (res.contexte.length) contexteCite = true;
    phrases.push(prefixe ? `${prefixe}, ${minusculeDebut(p)}` : p);
  });
  if (!phrases.length) phrases.push(`D'après l'ontologie, votre description concerne ${enumerer(res.entrees.map(e => e.noeud.id))}.`);
  const derniere = res.segments.filter(s => s.role === 'question').at(-1);
  if (derniere) phrases.push(phraseActeurs({ ...derniere.res, entrees: res.entrees }, res.retenues.map(r => r.noeud.id)));
  phrases.push(phrasesComplements(res));
  return phrases.filter(Boolean).join(' ');
}

function phraseReponse(res, partie = false) {
  if (!partie) proprietesAffichees = PROPRIETES_DEMANDABLES.filter(([re]) => re.test(res.question)).flatMap(([, cles]) => cles);
  if (res.segments) return phraseComposee(res);
  const base = phraseSimple(res);
  return partie ? base : [base, phraseActeurs(res, res.retenues.map(r => r.noeud.id)), phrasesComplements(res)].filter(Boolean).join(' ');
}
function phraseSimple(res) {
  const entrees = res.entrees.map(e => e.noeud.id);
  const reponses = res.retenues.map(r => r.noeud.id);
  const nb = reponses.length;
  if (!entrees.length) return "Je n'ai trouvé aucun élément de l'ontologie lié à ta question.";
  if (res.groupes?.some(g => g.ids.length)) return phraseGroupes(res.groupes);
  if (nb) {
    const calquee = phraseDepuisQuestion(res.question, enumerer(reponses), nb);
    if (calquee) return calquee;
  }
  if (!res.intention) return `D'après l'ontologie, ${enumerer(reponses)} ${nb > 1 ? 'correspondent' : 'correspond'} à ta question.`;
  if (!nb) return `J'ai repéré ${enumerer(entrees, 2)}, mais aucun élément de la famille ${FAMILLES[res.intention].label} n'y est relié.`;

  const [sing, plur] = GROUPE[res.intention];
  // Points d'entrée qui ne sont pas eux-mêmes des réponses
  const sujets = entrees.filter(id => !reponses.includes(id));
  if (!sujets.length) return `${nb > 1 ? plur : sing} ${nb > 1 ? 'sont' : 'est'} ${enumerer(reponses)}.`;
  const rel = relationCommune(reponses, sujets);
  if (rel && rel.reponseSujet) return `${enumerer(reponses)} ${verbe(rel.rel, nb)} ${enumerer(rel.entrees, 4)}.`;
  if (rel) return `${enumerer(rel.entrees, 4)} ${verbe(rel.rel, rel.entrees.length)} ${enumerer(reponses)}.`;
  return `${nb > 1 ? plur : sing} pour ${enumerer(sujets, 2)} ${nb > 1 ? 'sont' : 'est'} ${enumerer(reponses)}.`;
}

function messageBot(res, index) {
  const carte = res.entrees.length ? `
    <button class="artefact-carte" data-artefact="${index}">
      <span class="art-ico">${miniature(res)}</span>
      <span class="art-txt"><b>${esc(titreArtefact(res))}</b>
        <small>Graphe · ${res.sousGraphe.ids.length} nœuds · ${res.sousGraphe.aretes.length} relations</small></span>
      <span class="art-ouvrir">Ouvrir ↗</span>
    </button>` : '';
  return `<p class="phrase">${phraseReponse(res)}</p>${carte}`;
}

/* ---------- Couche LLM facultative (via serveur.py) ---------- */
let LLM = { actif: false };
fetch('/api/statut').then(r => r.json()).then(s => {
  LLM = { actif: s.llm, fournisseur: s.fournisseur, modele: s.modele };
  majBadgeLLM();
}).catch(() => majBadgeLLM());
function majBadgeLLM(erreur) {
  const b = $('#badge-llm');
  if (!b) return;
  b.textContent = LLM.actif ? `Normalisation : règles + LLM (${LLM.modele})` : 'Normalisation : règles';
  b.title = erreur || (LLM.actif ? `Fournisseur : ${LLM.fournisseur}` : 'Lance un LLM local (Ollama, LM Studio) ou configure une clé dans .env pour activer la couche LLM');
  b.classList.toggle('actif', LLM.actif && !erreur);
}
// Réponse du LLM → équivalents rattachés aux mots de la question (clé = mot sans accents)
function convertirLLM(rep) {
  const equivalents = {};
  (rep.expressions || []).forEach(e => {
    decouper(e.texte || '').map(sansAccents).filter(m => !MOTS_VIDES.has(m)).forEach(m => {
      equivalents[m] = [...new Set([...(equivalents[m] || []), ...(e.equivalents || [])])];
    });
  });
  return { equivalents, famille: rep.famille || null, brut: rep };
}
async function normaliserAvecLLM(question) {
  if (!LLM.actif) return null;
  const ctrl = new AbortController();
  const minuterie = setTimeout(() => ctrl.abort(), LLM.fournisseur === 'local' ? 90000 : 12000);  // un modèle local est plus lent
  try {
    const r = await fetch('/api/normaliser', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }), signal: ctrl.signal });
    const d = await r.json();
    if (!r.ok) throw new Error(d.erreur || r.status);
    majBadgeLLM();
    return convertirLLM(d);
  } catch (e) {
    majBadgeLLM(`LLM indisponible pour cette question (${e.message}) : normalisation par règles seulement.`);
    return null;
  } finally { clearTimeout(minuterie); }
}

function repondre(question, delai = 500) {
  question = question.trim();
  if (!question) return;
  ajouterMessage(esc(question), 'msg-user');
  const attente = ajouterMessage(`<span class="typing">${LLM.actif ? 'Normalisation (LLM) et interrogation de l\'ontologie' : 'Interrogation de l\'ontologie'}</span>`, 'msg-bot');
  setTimeout(async () => {
    const llm = await normaliserAvecLLM(question);
    const res = analyserQuestion(question, llm);
    historique.push(res);
    const index = historique.length - 1;
    attente.innerHTML = messageBot(res, index);
    attente.dataset.index = index;
    messages.scrollTop = messages.scrollHeight;
    courant = index;
    majHistorique();
    // L'artefact se génère avec la réponse
    if (res.entrees.length) ouvrirArtefact(index);
    else if (!$('#vue-traitement').hidden) dessinerSchema();
  }, delai);
}

$('#composer').addEventListener('submit', e => {
  e.preventDefault();
  repondre(saisie.value);
  saisie.value = '';
  ajusterSaisie();
});
saisie.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('#composer').requestSubmit(); }
});
function ajusterSaisie() {
  saisie.style.height = 'auto';
  saisie.style.height = saisie.scrollHeight + 'px';
  $('#envoyer').disabled = !saisie.value.trim();
}
saisie.addEventListener('input', ajusterSaisie);

$('#suggestions').innerHTML = QUESTIONS_EXEMPLES.map(q => `<button class="sugg" data-q="${esc(q)}">${esc(q)}</button>`).join('')
  + QUESTIONS_COMPLEXES.map(c => `<button class="sugg" data-q="${esc(c.texte)}" title="${esc(c.texte)}">${esc(c.titre)}</button>`).join('');
$('#suggestions').addEventListener('click', e => { const b = e.target.closest('.sugg'); if (b) repondre(b.dataset.q); });

messages.addEventListener('click', e => {
  const p = e.target.closest('[data-noeud]');
  if (p) {
    const msg = p.closest('.msg-bot');
    if (msg && (msg.dataset.index != courant || $('#artefact').hidden)) ouvrirArtefact(+msg.dataset.index);
    selectionnerNoeud(p.dataset.noeud);
    return;
  }
  const a = e.target.closest('[data-artefact]');
  if (a) { ouvrirArtefact(+a.dataset.artefact); return; }
  const t = e.target.closest('[data-traitement]');
  if (t) { courant = +t.dataset.traitement; changerVue('traitement'); }
});

/* ---------------- Artefact graphe ---------------- */
function ouvrirArtefact(index) {
  courant = index;
  const res = historique[index];
  $('#vue-chat').classList.add('split');
  $('#artefact').hidden = false;
  $('#art-titre').textContent = titreArtefact(res);
  $('#art-sous').textContent = `« ${res.question} » · ${res.sousGraphe.ids.length} nœuds · ${res.sousGraphe.aretes.length} relations`;
  document.querySelectorAll('.artefact-carte').forEach(c => c.classList.toggle('ouvert', +c.dataset.artefact === index));
  requestAnimationFrame(dessinerGraphe);
}
function fermerArtefact() {
  $('#artefact').hidden = true;
  $('#vue-chat').classList.remove('split');
  document.querySelectorAll('.artefact-carte').forEach(c => c.classList.remove('ouvert'));
}
$('#art-fermer').addEventListener('click', fermerArtefact);

function roleDans(res, id) {
  if (res.entrees.some(e => e.noeud.id === id)) return 'entree';
  if (res.retenues.some(r => r.noeud.id === id)) return 'reponse';
  if (res.sousGraphe.ids.includes(id)) return 'contexte';
  return 'hors';
}

function dessinerGraphe() {
  const res = historique[courant];
  if (!res || $('#artefact').hidden) return;
  const visibles = new Set(res.sousGraphe.ids);
  const complet = modeGraphe === 'complet';
  const noeuds = complet ? NOEUDS : NOEUDS.filter(n => visibles.has(n.id));
  const ids = new Set(noeuds.map(n => n.id));
  const role = id => { const r = roleDans(res, id); return r === 'hors' ? 'contexte' : r; };

  const elements = [
    ...noeuds.map(n => ({ data: { id: n.id, label: n.label, color: FAMILLES[n.fam].color, forme: FAMILLES[n.fam].forme },
      classes: `${role(n.id)}${complet && !visibles.has(n.id) ? ' pale' : ''}` })),
    ...RELATIONS.filter(([s, , t]) => ids.has(s) && ids.has(t)).map(([s, r, t], k) => ({
      data: { id: `e${k}-${s}-${t}`, source: s, target: t, label: r },
      classes: complet && !(visibles.has(s) && visibles.has(t)) ? 'pale' : '' })),
  ];

  if (cy) cy.destroy();
  $('#fiche').hidden = true;
  cy = cytoscape({
    container: $('#cy'),
    elements,
    wheelSensitivity: 0.25,
    style: [
      { selector: 'node', style: {
        'shape': 'data(forme)', 'background-color': 'data(color)', 'label': 'data(label)', 'width': 22, 'height': 22,
        'font-family': 'Ubuntu, sans-serif', 'font-size': 11, 'color': '#CCCCCC', 'text-valign': 'bottom', 'text-margin-y': 6,
        'text-wrap': 'wrap', 'text-max-width': 120, 'border-width': 0,
        'text-outline-color': '#111611', 'text-outline-width': 2 } },
      { selector: 'node.contexte', style: { 'width': 16, 'height': 16, 'background-opacity': 0.5, 'font-size': 10, 'color': '#999999' } },
      { selector: 'node.reponse', style: { 'width': 34, 'height': 34, 'font-weight': 700, 'font-size': 12, 'color': '#FFFFFF' } },
      { selector: 'node.entree', style: { 'width': 28, 'height': 28, 'border-width': 3, 'border-color': '#FFFFFF', 'font-weight': 700, 'color': '#FFFFFF' } },
      { selector: 'node.pale', style: { 'opacity': 0.15 } },
      { selector: 'node:selected', style: { 'underlay-color': 'data(color)', 'underlay-opacity': 0.25, 'underlay-padding': 9, 'underlay-shape': 'ellipse' } },
      { selector: 'edge', style: {
        'width': 1.2, 'line-color': '#394338', 'target-arrow-color': '#394338', 'target-arrow-shape': 'triangle',
        'arrow-scale': 0.8, 'curve-style': 'bezier', 'label': 'data(label)', 'font-family': 'Ubuntu, sans-serif', 'font-size': 9, 'color': '#666666',
        'text-background-color': '#111611', 'text-background-opacity': 1, 'text-background-padding': 2, 'text-rotation': 'autorotate' } },
      { selector: 'edge.pale', style: { 'opacity': 0.1, 'label': '' } },
      { selector: 'edge.hl', style: { 'line-color': '#89BD57', 'target-arrow-color': '#89BD57', 'width': 2, 'color': '#CCCCCC' } },
    ],
    layout: complet
      ? { name: 'cose', animate: false, nodeRepulsion: 9000, idealEdgeLength: 90, padding: 30, randomize: false }
      : { name: 'preset', positions: res.segments ? positionsParties(res, noeuds) : positionsColonnes(noeuds, role), padding: 40 },
  });
  cy.on('tap', 'node', e => selectionnerNoeud(e.target.id(), false));
  cy.on('tap', e => { if (e.target === cy) fermerFiche(); });
  cy.on('mouseover', 'node', () => { $('#cy').style.cursor = 'pointer'; });
  cy.on('mouseout', 'node', () => { $('#cy').style.cursor = ''; });
}

// 3 colonnes : points d'entrée → réponses → contexte (regroupé par famille)
function positionsColonnes(noeuds, role) {
  const ordreFam = Object.keys(FAMILLES);
  const cols = { entree: [], reponse: [], contexte: [] };
  noeuds.forEach(n => cols[role(n.id)].push(n));
  cols.contexte.sort((a, b) => ordreFam.indexOf(a.fam) - ordreFam.indexOf(b.fam));
  const el = $('#cy');
  const W = Math.max(el.clientWidth, 600), H = Math.max(el.clientHeight, 420);
  const X = { entree: W * 0.12, reponse: W * 0.47, contexte: W * 0.8 };
  const pos = {};
  Object.entries(cols).forEach(([c, liste]) => {
    const pas = Math.min(90, H / (liste.length + 1));
    const haut = (H - pas * (liste.length - 1)) / 2;
    liste.forEach((n, k) => { pos[n.id] = { x: X[c], y: haut + k * pas }; });
  });
  return pos;
}

// Question composée : points d'entrée et contexte → réponses de chaque partie → contexte
function positionsParties(res, noeuds) {
  const parties = res.segments.filter(s => s.role === 'question');
  const colonneDe = {};
  res.entrees.forEach(e => { colonneDe[e.noeud.id] = 0; });
  res.contexte.forEach(id => { colonneDe[id] = 0; });
  parties.forEach((s, k) => s.res.retenues.forEach(r => { colonneDe[r.noeud.id] ??= k + 1; }));
  const nbCol = parties.length + 2;
  const colonnes = Array.from({ length: nbCol }, () => []);
  noeuds.forEach(n => colonnes[colonneDe[n.id] ?? nbCol - 1].push(n));
  const pleines = colonnes.filter(c => c.length);
  const el = $('#cy');
  const W = Math.max(el.clientWidth, 600), H = Math.max(el.clientHeight, 420);
  const pos = {};
  pleines.forEach((liste, c) => {
    const x = W * (0.1 + 0.8 * (pleines.length === 1 ? 0.5 : c / (pleines.length - 1)));
    const pas = Math.min(80, H / (liste.length + 1));
    const haut = (H - pas * (liste.length - 1)) / 2;
    liste.forEach((n, k) => { pos[n.id] = { x, y: haut + k * pas }; });
  });
  return pos;
}

/* ---------------- Fiche d'un nœud ---------------- */
const LIBELLES_ROLE = { entree: "Point d'entrée", reponse: 'Réponse', contexte: 'Contexte', hors: 'Hors de cette réponse' };

function ficheHtml(id) {
  const res = historique[courant];
  const n = PAR_ID[id];
  const fam = FAMILLES[n.fam];
  const role = roleDans(res, id);
  const cand = res.candidats.find(c => c.noeud.id === id);
  const rep = res.reponses.find(r => r.noeud.id === id);

  let analyse = `<span class="role ${role}">${LIBELLES_ROLE[role]}</span>`;
  if (cand) {
    analyse += `<dl class="kv"><dt>Correspondance</dt><dd><span class="score-big">${cand.score}</span></dd>
      <dt>Termes</dt><dd>${cand.details.map(d => `${esc(d.t)} (poids ${d.poids} × rareté ${d.rarete})`).join(', ')}</dd>
      <dt>Décision</dt><dd>${esc(cand.raison)}</dd></dl>`;
  }
  if (rep && res.intention) {
    const chemins = rep.chemins.map(ch => {
      const src = PAR_ID[ch.depuis].label;
      if (ch.d === 0) return `<div class="chemin">= point d'entrée (+${ch.apport})</div>`;
      if (ch.d === 1) {
        const rel = relationEntre(id, ch.depuis);
        return `<div class="chemin">${rel.de === id ? rel.rel : RELATION_INVERSE[rel.rel]} ${esc(src)} · 1 saut (+${ch.apport})</div>`;
      }
      return `<div class="chemin">via ${esc(PAR_ID[ch.chemin[1]].label)} ← ${esc(src)} · 2 sauts (+${ch.apport})</div>`;
    }).join('');
    analyse += `<dl class="kv" style="margin-top:8px"><dt>Score réponse</dt><dd><span class="score-big">${rep.score}</span></dd>
      <dt>Décision</dt><dd>${esc(rep.raison)}</dd></dl>${chemins}`;
  }
  if (!cand && !rep) analyse += `<div class="chemin">${role === 'contexte' ? 'Affiché car relié à une réponse retenue.' : "Ce nœud n'a pas été utilisé pour cette question."}</div>`;

  // Propriétés du nœud, dans l'ordre du schéma
  const defsNoeud = ONTOLOGIE.schema.familles.find(f => f.cle === n.fam).proprietes;
  const valeur = v => (Array.isArray(v) ? v : [v]).map(x => `<span class="val">${esc(PAR_ID[x] ? PAR_ID[x].label : x)}</span>`).join('');
  const props = defsNoeud.filter(p => n.props[p.cle]).map(p => `<dt>${esc(p.label)}</dt><dd>${valeur(n.props[p.cle])}</dd>`).join('');

  // Relations groupées par verbe, avec leurs propriétés
  const defsRel = Object.fromEntries(ONTOLOGIE.schema.relations.map(r => [r.nom, r.proprietes]));
  const groupes = {};
  VOISINS[id].forEach(v => {
    const verbe = v.sens === 'direct' ? v.rel : RELATION_INVERSE[v.rel];
    const cle = v.sens === 'direct' ? `${id}|${v.rel}|${v.id}` : `${v.id}|${v.rel}|${id}`;
    const pr = PROPS_REL[cle] || {};
    const details = (defsRel[v.rel] || []).filter(p => pr[p.cle]).map(p => [].concat(pr[p.cle]).join(', ')).join(' · ');
    (groupes[verbe] = groupes[verbe] || []).push(`<div class="rel-item">${puce(v.id)}${details ? `<span class="rel-props">${esc(details)}</span>` : ''}</div>`);
  });
  const rels = Object.entries(groupes).map(([verbe, items]) =>
    `<div class="rel-groupe"><span class="verbe">${esc(verbe)} (${items.length})</span>${items.slice(0, 12).join('')}${items.length > 12 ? `<div class="chemin">… et ${items.length - 12} autre(s)</div>` : ''}</div>`).join('');

  return `<button class="icone-btn fermer" aria-label="Fermer la fiche">×</button>
    <div class="fam-tag" style="--c:${fam.color}">${formeNoeud(id, 12)} ${fam.label}${fam.hint ? ` · ${fam.hint}` : ''}</div>
    <h3>${esc(n.label)}</h3>
    <p class="desc">${esc(n.desc)}</p>
    <dl class="kv"><dt>Identifiant</dt><dd>${n.id}</dd>
      ${n.source ? `<dt>Source</dt><dd>${esc(n.source)}</dd>` : ''}
      <dt>Relations</dt><dd>${VOISINS[id].length}</dd></dl>
    ${props ? `<h4>Propriétés</h4><dl class="kv props">${props}</dl>` : ''}
    <h4>Dans cette réponse</h4>${analyse}
    <h4>Relations</h4>${rels || '<div class="chemin">Aucune</div>'}`;
}

function selectionnerNoeud(id, centrer = true) {
  const fiche = $('#fiche');
  fiche.innerHTML = ficheHtml(id);
  fiche.hidden = false;
  fiche.scrollTop = 0;
  if (!cy) return;
  requestAnimationFrame(() => {
    cy.resize();
    cy.elements().unselect();
    cy.edges().removeClass('hl');
    const n = cy.getElementById(id);
    if (!n.length) return;
    n.select();
    n.connectedEdges().addClass('hl');
    if (centrer) cy.animate({ center: { eles: n }, duration: 250 });
  });
}
function fermerFiche() {
  $('#fiche').hidden = true;
  if (cy) { cy.elements().unselect(); cy.edges().removeClass('hl'); requestAnimationFrame(() => cy.resize()); }
}
$('#fiche').addEventListener('click', e => {
  if (e.target.closest('.fermer')) { fermerFiche(); return; }
  const p = e.target.closest('[data-noeud]');
  if (p) selectionnerNoeud(p.dataset.noeud);
});

document.querySelectorAll('.seg-btn').forEach(b => b.addEventListener('click', () => {
  document.querySelectorAll('.seg-btn').forEach(x => x.classList.toggle('active', x === b));
  modeGraphe = b.dataset.mode;
  dessinerGraphe();
}));

/* ---------------- Onglets ---------------- */
function changerVue(vue) {
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t.dataset.vue === vue));
  $('#vue-chat').hidden = vue !== 'chat';
  $('#vue-traitement').hidden = vue !== 'traitement';
  if (vue === 'traitement') dessinerSchema();
  else if (!$('#artefact').hidden) ouvrirArtefact(courant);
}
document.querySelectorAll('.tab').forEach(t => t.addEventListener('click', () => changerVue(t.dataset.vue)));

function majHistorique() {
  $('#historique').innerHTML = historique.map((r, i) => `<option value="${i}"${i === courant ? ' selected' : ''}>${esc(r.question)}</option>`).join('');
}
$('#historique').addEventListener('change', e => { courant = +e.target.value; dessinerSchema(); });

/* ---------------- Vue Traitement : schéma ---------------- */
let liens = [];
const GRIS = '#4a5449', GRIS_DROP = '#3a4239';

function colonne(num, titre, desc, contenu) {
  return `<div class="col"><div class="col-head"><div class="col-num">${num}</div><div class="col-titre">${titre}</div>
    <div class="col-desc">${desc}</div></div>${contenu}</div>`;
}

function carteNoeud(cle, noeud, score, max, lignes, garde, raison) {
  const c = FAMILLES[noeud.fam].color;
  return `<div class="carte c-noeud ${garde ? 'garde' : 'elimine'}" id="${cle}" data-k="${cle}" style="--c:${c}">
    <div><b>${esc(noeud.label)}</b> <span class="sous">${FAMILLES[noeud.fam].label}</span></div>
    <div class="barre"><i style="width:${max ? Math.round(score / max * 100) : 0}%"></i></div>
    <div class="score">score ${score}</div>${lignes}
    <div class="raison">${garde ? '✓' : '✕'} ${esc(raison)}</div></div>`;
}

let partieCourante = {};
function dessinerSchema() {
  const base = historique[courant];
  if (!base) { $('#schema').innerHTML = '<div class="vide-etat">Pose une question dans le chat pour voir son traitement.</div>'; return; }
  let res = base;
  const barre = $('#tr-parties');
  if (base.segments) {
    const k = partieCourante[courant] ?? base.segments.length - 1;
    res = base.segments[k].res;
    barre.innerHTML = `<span class="tr-label">Question découpée en ${base.segments.length} parties :</span>` + base.segments.map((s, i) =>
      `<button class="partie${i === k ? ' active' : ''}" data-partie="${i}"><b>${i + 1} · ${s.role === 'contexte' ? 'contexte' : s.virtuelle ? 'question déduite' : 'question'}${s.herite ? ' (enchaînée)' : ''}</b> ${esc(s.texte)}</button>`).join('');
    barre.hidden = false;
  } else {
    barre.hidden = true;
  }
  majHistorique();
  liens = [];
  const lien = (de, vers, classe, coul) => liens.push({ de, vers, classe, coul });

  $('#tr-stats').innerHTML = [
    [res.jetons.length, 'mots'], [res.termes.length, 'termes'], [res.candidats.length, 'candidats'],
    [res.entrees.length, "points d'entrée"], [res.retenues.length, 'réponses'],
  ].map(([n, l]) => `<span class="stat"><b>${n}</b>${l}</span>`).join('')
    + `<span class="stat">${res.llm ? 'LLM utilisé' : 'règles seules'}${res.intentionLLM ? ' · famille donnée par le LLM' : ''}</span>`;

  // 1. Découpage
  const c1 = res.jetons.map(j => `<div class="carte jeton ${j.statut === 'vide' ? 'vide' : ''}" id="j${j.i}" data-k="j${j.i}"
      title="${j.note || ''}">${esc(j.mot)}</div>`).join('');

  // 2. Normalisation
  const c2 = res.jetons.filter(j => j.statut !== 'vide').map(j => {
    const ecarte = j.statut === 'inconnu' || j.statut === 'frequent';
    lien(`j${j.i}`, `n${j.i}`, ecarte ? 'drop' : '', ecarte ? GRIS_DROP : GRIS);
    if (ecarte) {
      return `<div class="carte elimine" id="n${j.i}" data-k="n${j.i}"><span class="score">${esc(j.cle)}</span>
        <div class="raison">✕ ignoré · ${esc(j.note)}</div></div>`;
    }
    const morceaux = [];
    if (j.reference) morceaux.push(`référence <b>${esc(j.mot)}</b>`);
    else if (j.termes?.length) morceaux.push(j.termes.map(x => `<b>${esc(x.t)}</b> <span class="origine o-${x.origine.replace(/ /g, '-')}">${esc(x.origine)}${x.facteur < 1 ? ' ×' + x.facteur : ''}</span>`).join(' '));
    if (j.intention) morceaux.push(`<span class="int">intention ${j.force} → ${FAMILLES[j.intention].label}${j.decisif ? ' ✓' : ''}</span>`);
    return `<div class="carte ${j.intention && !j.terme ? 'intention' : ''}" id="n${j.i}" data-k="n${j.i}">
      <span class="score">${esc(j.cle)}${j.racine && j.racine !== j.cle ? ` → ${esc(j.racine)}` : ''}</span><div>${morceaux.join(' · ')}</div></div>`;
  }).join('') || '<div class="vide-etat">Aucun mot exploitable.</div>';

  // 3. Correspondance
  const maxC = res.candidats[0]?.score || 0;
  const c3 = res.candidats.map(c => {
    res.jetons.filter(j => (j.termes || []).some(x => c.trouves.includes(x.t)))
      .forEach(j => lien(`n${j.i}`, `c-${c.noeud.id}`, c.garde ? '' : 'drop', c.garde ? FAMILLES[c.noeud.fam].color : GRIS_DROP));
    const det = `<div class="sous">${(c.details || []).map(d => `${esc(d.t)} ${d.poids}×${d.rarete}${d.facteur < 1 ? '×' + d.facteur : ''}`).join(' · ')}</div>`;
    return carteNoeud(`c-${c.noeud.id}`, c.noeud, c.score, maxC, det, c.garde, c.raison);
  }).join('') || '<div class="vide-etat">Aucun nœud ne correspond aux termes.</div>';

  // 4. Parcours du graphe
  let c4 = '';
  if (res.intention) {
    c4 += `<div class="carte intention" id="intent" data-k="intent">Famille recherchée :
      <b style="color:${FAMILLES[res.intention].color}">${FAMILLES[res.intention].label}</b>
      <div class="sous">donnée par le premier mot fort · parcours ≤ 2 sauts depuis les points d'entrée</div></div>`;
    res.jetons.filter(j => j.intention).forEach(j => lien(`n${j.i}`, 'intent', j.decisif ? '' : 'drop', j.decisif ? '#9882B9' : GRIS_DROP));
  } else {
    c4 += `<div class="carte intention" id="intent" data-k="intent">Aucune intention détectée
      <div class="sous">les points d'entrée sont directement la réponse</div></div>`;
  }
  const maxR = res.reponses[0]?.score || 0;
  c4 += res.reponses.map(r => {
    const chemins = r.chemins.map(ch => {
      lien(`c-${ch.depuis}`, `r-${r.noeud.id}`, r.garde ? (ch.d === 2 ? 'loin' : '') : 'drop', r.garde ? FAMILLES[r.noeud.fam].color : GRIS_DROP);
      const src = PAR_ID[ch.depuis].label;
      if (ch.d === 0) return `<div class="sous">= point d'entrée (+${ch.apport})</div>`;
      if (ch.d === 1) {
        const rel = relationEntre(r.noeud.id, ch.depuis);
        return `<div class="sous">${rel.de === r.noeud.id ? rel.rel : RELATION_INVERSE[rel.rel]} ${esc(src)} · 1 saut (+${ch.apport})</div>`;
      }
      return `<div class="sous">via ${esc(PAR_ID[ch.chemin[1]].label)} ← ${esc(src)} · 2 sauts (+${ch.apport})</div>`;
    }).join('');
    return carteNoeud(`r-${r.noeud.id}`, r.noeud, r.score, maxR, chemins, r.garde, r.raison);
  }).join('');
  if (!res.reponses.length) c4 += '<div class="vide-etat">Aucun nœud atteint.</div>';

  // 5. Réponse
  res.retenues.forEach(r => lien(`r-${r.noeud.id}`, 'final', '', '#89BD57'));
  const c5 = `<div class="carte reponse-finale" id="final" data-k="final"><b>Réponse envoyée au chat</b>
    ${res.retenues.length ? `<ul>${res.retenues.map(r => `<li>${esc(r.noeud.label)}</li>`).join('')}</ul>` : '<div class="sous">aucun résultat</div>'}
    <div class="sous" style="margin-top:6px">Artefact graphe : ${res.sousGraphe.ids.length} nœuds · ${res.sousGraphe.aretes.length} relations</div></div>`;

  $('#schema').innerHTML = '<svg id="liens" class="liens"></svg>'
    + colonne('01', 'Découpage', 'La question est coupée en mots ; les mots vides sont écartés.', c1)
    + colonne('02', 'Normalisation', 'Chaque mot est ramené à un terme du vocabulaire ou à une intention.', c2)
    + colonne('03', 'Correspondance', 'Les termes sont cherchés dans les nœuds ; seuls les meilleurs deviennent points d\'entrée.', c3)
    + colonne('04', 'Parcours du graphe', 'Depuis les points d\'entrée, on suit les relations vers la famille recherchée.', c4)
    + colonne('05', 'Réponse', 'Les nœuds retenus forment le texte du chat et l\'artefact graphe.', c5);
  requestAnimationFrame(tracerLiens);
}

function tracerLiens() {
  const schema = $('#schema');
  const svg = $('#liens');
  if (!svg || !schema.offsetParent) return;
  const box = schema.getBoundingClientRect();
  svg.innerHTML = liens.map(l => {
    const a = document.getElementById(l.de), b = document.getElementById(l.vers);
    if (!a || !b) return '';
    const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
    const x1 = ra.right - box.left, y1 = ra.top + ra.height / 2 - box.top;
    const x2 = rb.left - box.left, y2 = rb.top + rb.height / 2 - box.top;
    const dx = Math.max(24, (x2 - x1) / 2);
    return `<path d="M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}" stroke="${l.coul}"
      class="${l.classe}" data-de="${l.de}" data-vers="${l.vers}" ${l.classe === 'loin' ? 'stroke-opacity="0.5"' : ''}/>`;
  }).join('');
}
window.addEventListener('resize', () => { if (!$('#vue-traitement').hidden) tracerLiens(); });

$('#schema').addEventListener('mouseover', e => {
  const carte = e.target.closest('[data-k]');
  const schema = $('#schema');
  schema.querySelectorAll('.hl').forEach(x => x.classList.remove('hl'));
  if (!carte) { schema.classList.remove('focus'); return; }
  const k = carte.dataset.k;
  schema.classList.add('focus');
  carte.classList.add('hl');
  schema.querySelectorAll(`path[data-de="${k}"], path[data-vers="${k}"]`).forEach(p => {
    p.classList.add('hl');
    document.getElementById(p.dataset.de === k ? p.dataset.vers : p.dataset.de)?.classList.add('hl');
  });
});
$('#schema').addEventListener('mouseleave', () => {
  $('#schema').classList.remove('focus');
  $('#schema').querySelectorAll('.hl').forEach(x => x.classList.remove('hl'));
});

/* ---------------- Démarrage ---------------- */
ajusterSaisie();
dessinerSchema();

$('#tr-parties').addEventListener('click', e => {
  const b = e.target.closest('[data-partie]');
  if (!b) return;
  partieCourante[courant] = +b.dataset.partie;
  dessinerSchema();
});
