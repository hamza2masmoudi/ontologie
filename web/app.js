// web/app.js — Cartographe v3 : expérience minimaliste v2 du collègue
// propulsée sous le capot par le moteur Graph-Driven (4 802 nœuds), VLM/OCR RAM & Qwen3.5 + filet R1–R7.

const API_BASE = '/v1';
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

const FAMILIES = {
  socle:     { label: 'Socle',             hint: 'Lois & exigences',          color: '#5D9A54', forme: 'cut-rectangle' },
  evenement: { label: 'Événement redouté', hint: 'Risques & vulnérabilités',  color: '#9882B9', forme: 'triangle' },
  mesure:    { label: 'Mesure',            hint: 'Parades & contrôles',       color: '#89BD57', forme: 'round-rectangle' },
  acteur:    { label: 'Acteur',            hint: 'Rôles & responsabilités',   color: '#CCCCCC', forme: 'ellipse' },
  actif:     { label: 'Actif',             hint: 'Systèmes IA & données',     color: '#B6D1A7', forme: 'hexagon' },
  pilotage:  { label: 'Pilotage',          hint: 'Sanctions & échéances',     color: '#E2EDD0', forme: 'diamond' },
};

const LIBELLES_ROLE = {
  entree: 'Votre architecture',
  reponse: 'Obligation / Menace',
  contexte: 'Parade / Mesure',
  hors: 'Hors de cette réponse',
};

const SUGGESTIONS = [
  {
    titre: 'Données RH dans ChatGPT',
    texte: "Qu'est-ce que je risque si je mets des données RH dans une conversation ChatGPT ?",
  },
  {
    titre: 'Banque : assistant RAG + agent MCP',
    texte: "Nous sommes une banque française (déployeur). Nous déployons un assistant IA interne connecté à notre base documentaire RAG (pgvector) contenant nos contrats clients et données personnelles, ainsi qu'un agent autonome relié via un serveur MCP en écriture à notre ERP pour traiter les emails clients entrants et initier des remboursements. L'authentification SSO est déjà en place, mais il n'y a pas de cloisonnement ACL dans l'index RAG et une validation humaine n'est demandée qu'au-delà de 10 000 €.",
  },
  {
    titre: 'Scoring de CV en SaaS',
    texte: "Nous sommes un groupe européen déployant un outil SaaS américain de pré-sélection et scoring de CV pour nos équipes RH, que nous fine-tunons sur nos données historiques internes et proposons sous notre propre marque à nos filiales. Quelles obligations AI Act (échéances, livrables DPO), articulations RGPD et repères ISO 42001 s'appliquent ?",
  },
  {
    titre: 'SOC : LLM + playbooks EDR',
    texte: "Notre SOC déploie un assistant LLM auto-hébergé (open-weights) connecté au SIEM pour trier les alertes, enrichir avec de la CTI et déclencher automatiquement des playbooks de confinement EDR sur les postes suspects. En parallèle, nos développeurs copient-collent du code source et des contrats dans ChatGPT grand public. Quelles menaces et mesures D3FEND / NIST 800-53 prioriser ?",
  },
];

const historique = [];
let courant = -1;
let modeGraphe = 'reponse';
let cy = null;
let ontologyCache = null;
let attachedDoc = null;
let busy = false;
let chatHistory = [];
const nodeSummaryCache = new Map();
const nodeSummaryInflight = new Map();
let preloadRunId = 0;

const messagesEl = $('#messages');
const saisieEl = $('#saisie');
const envoyerBtn = $('#envoyer');
const attachBtn = $('#btn-attach-doc');
const fileInput = $('#doc-file-input');
const attachedPill = $('#attached-doc-pill');
const attachedLabel = $('#attached-doc-label');
const inputErrorEl = $('#input-error');
const btnNewChat = $('#btn-new-chat');
const badgeLlm = $('#badge-llm');

/* ---------------- Aides visuelles ---------------- */
function svgForme(forme, c, t = 12) {
  const s = {
    'round-rectangle': `<rect x="1.5" y="2.5" width="9" height="7" rx="2.5" fill="${c}"/>`,
    'ellipse':         `<circle cx="6" cy="6" r="4.5" fill="${c}"/>`,
    'diamond':         `<polygon points="6,1 11,6 6,11 1,6" fill="${c}"/>`,
    'triangle':        `<polygon points="6,1.5 11,10.5 1,10.5" fill="${c}"/>`,
    'cut-rectangle':   `<polygon points="3.2,1.5 8.8,1.5 10.8,3.5 10.8,8.5 8.8,10.5 3.2,10.5 1.2,8.5 1.2,3.5" fill="${c}"/>`,
    'hexagon':         `<polygon points="3.5,1.5 8.5,1.5 11,6 8.5,10.5 3.5,10.5 1,6" fill="${c}"/>`,
  }[forme] || `<circle cx="6" cy="6" r="4.5" fill="${c}"/>`;
  return `<svg width="${t}" height="${t}" viewBox="0 0 12 12" aria-hidden="true">${s}</svg>`;
}

function renderSafeMarkdown(md) {
  const lines = String(md || '').split('\n');
  let html = '';
  let inUl = false;
  const fmt = t => esc(t)
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`([^`]+)`/g, '<code>$1</code>');

  for (const raw of lines) {
    const line = raw.trim();
    if (!line) { if (inUl) { html += '</ul>'; inUl = false; } continue; }
    if (line.startsWith('### ') || line.startsWith('## ')) {
      if (inUl) { html += '</ul>'; inUl = false; }
      html += `<h3>${fmt(line.replace(/^#{2,3}\s+/, ''))}</h3>`;
    } else if (/^[-*•]\s+/.test(line)) {
      if (!inUl) { html += '<ul>'; inUl = true; }
      html += `<li>${fmt(line.replace(/^[-*•]\s+/, ''))}</li>`;
    } else {
      if (inUl) { html += '</ul>'; inUl = false; }
      html += `<p>${fmt(line)}</p>`;
    }
  }
  if (inUl) html += '</ul>';
  return html || '<p class="typing">Rédaction de la réponse</p>';
}

function miniatureSvg(g) {
  const nodes = (g?.nodes || []).slice(0, 12);
  const edges = g?.edges || [];
  if (!nodes.length) return '<svg viewBox="0 0 52 40"></svg>';
  const pos = {};
  nodes.forEach((n, i) => {
    const a = (i / nodes.length) * Math.PI * 2 - Math.PI / 2;
    const r = n.role === 'entree' ? 6 : 13;
    pos[n.id] = [26 + Math.cos(a) * r, 20 + Math.sin(a) * r * 0.85];
  });
  const eHtml = edges.filter(e => pos[e.source] && pos[e.target]).slice(0, 16)
    .map(e => `<line x1="${pos[e.source][0]}" y1="${pos[e.source][1]}" x2="${pos[e.target][0]}" y2="${pos[e.target][1]}" stroke="#394338" stroke-width="0.9"/>`)
    .join('');
  const nHtml = nodes.map(n => `<circle cx="${pos[n.id][0]}" cy="${pos[n.id][1]}" r="${n.role === 'reponse' ? 2.8 : 2}" fill="${(FAMILIES[n.fam] || FAMILIES.socle).color}"/>`).join('');
  return `<svg viewBox="0 0 52 40" aria-hidden="true">${eHtml}${nHtml}</svg>`;
}

function showError(msg) {
  inputErrorEl.textContent = msg;
  inputErrorEl.hidden = !msg;
}

function updateSendState() {
  envoyerBtn.disabled = busy || !(saisieEl.value.trim().length > 0 || Boolean(attachedDoc));
}

function ajusterSaisie() {
  saisieEl.style.height = 'auto';
  saisieEl.style.height = Math.min(saisieEl.scrollHeight, 140) + 'px';
  updateSendState();
}

/* ---------------- Statut local (/v1/health) ---------------- */
async function checkHealth() {
  try {
    const r = await fetch(`${API_BASE}/health`);
    if (!r.ok) return;
    const h = await r.json();
    const bits = [h.mlx_available ? 'MLX local' : (h.ollama_available ? 'Ollama local' : 'Règles seules')];
    if (h.vlm_available) bits.push('VLM RAM');
    badgeLlm.textContent = bits.join(' · ');
    badgeLlm.classList.toggle('actif', Boolean(h.mlx_available || h.ollama_available));
  } catch {
    badgeLlm.textContent = 'Règles seules';
  }
}

/* ---------------- Pièce jointe RAM (VLM + OCR) ---------------- */
attachBtn.addEventListener('click', () => fileInput.click());
$('#btn-remove-doc').addEventListener('click', () => {
  attachedDoc = null;
  attachedPill.hidden = true;
  updateSendState();
});

fileInput.addEventListener('change', async () => {
  const file = fileInput.files?.[0];
  if (!file) return;
  showError('');
  if (file.size > 16 * 1024 * 1024) {
    showError('Fichier trop volumineux (limite 16 Mo).');
    fileInput.value = '';
    return;
  }
  attachBtn.disabled = true;
  attachBtn.textContent = '…';
  try {
    const b64 = await new Promise((resolve, reject) => {
      const rd = new FileReader();
      rd.onload = () => {
        const res = String(rd.result || '');
        resolve(res.includes(',') ? res.split(',')[1] : res);
      };
      rd.onerror = () => reject(new Error('Impossible de lire le fichier.'));
      rd.readAsDataURL(file);
    });
    const resp = await fetch(`${API_BASE}/extract-doc`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filename: file.name, content_base64: b64 }),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) throw new Error(data.detail || 'Format non pris en charge.');
    attachedDoc = data;
    attachedLabel.textContent = `📎 ${data.filename} · ${data.kind}${data.used_vlm ? ' · VLM RAM' : ''}`;
    attachedPill.hidden = false;
    updateSendState();
  } catch (err) {
    attachedDoc = null;
    attachedPill.hidden = true;
    showError(err.message);
  } finally {
    attachBtn.disabled = false;
    attachBtn.textContent = '+';
    fileInput.value = '';
  }
});

/* ---------------- Streaming SSE (/v1/synthesize/stream) ---------------- */
async function streamSynthesis(fullText, targetEl, noteEl, followupQuestion = null) {
  let acc = '';
  let model = 'déterministe';
  try {
    const resp = await fetch(`${API_BASE}/synthesize/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: fullText,
        followup_question: followupQuestion,
        history: chatHistory.slice(-4),
        options: { include_brief: false },
      }),
    });
    if (!resp.ok || !resp.body) throw new Error('stream error');
    const reader = resp.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buf = '';
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const frames = buf.split('\n\n');
      buf = frames.pop() || '';
      for (const frame of frames) {
        const line = frame.split('\n').find(l => l.startsWith('data: '));
        if (!line) continue;
        try {
          const evt = JSON.parse(line.slice(6));
          if (evt.delta) {
            acc += evt.delta;
            if (evt.model) model = evt.model;
            targetEl.innerHTML = renderSafeMarkdown(acc);
            messagesEl.scrollTop = messagesEl.scrollHeight;
          }
          if (evt.done) {
            if (evt.final_markdown) acc = evt.final_markdown;
            if (evt.model) model = evt.model;
            targetEl.innerHTML = renderSafeMarkdown(acc);
          }
        } catch {}
      }
    }
    if (noteEl) noteEl.textContent = `${model} · contrôlé sur le graphe`;
    return acc;
  } catch {
    if (noteEl) noteEl.textContent = 'déterministe · ancré sur le graphe';
    return acc;
  }
}

/* ---------------- Message bot minimaliste (exact esprit v2) ---------------- */
function renderBotTurn(turn, index) {
  const v3 = turn.v3;
  const g = v3.graph;
  const chips = v3.key_chips || [];

  const el = document.createElement('div');
  el.className = 'msg-bot';
  el.innerHTML = `
    ${turn.deltaHeadline ? `<p class="delta-line">${esc(turn.deltaHeadline)}</p>` : ''}
    <div class="phrase"><p class="typing">Rédaction de la réponse</p></div>
    ${chips.length ? `
      <div class="chips-row">
        ${chips.map(ch => `<button type="button" class="puce" style="--c:${ch.color}" data-open-turn="${index}" data-focus-node="${esc(ch.id)}">${esc(ch.label)}</button>`).join('')}
      </div>
    ` : ''}
    ${(v3.blind_spots_all?.length ? v3.blind_spots_all : (v3.blind_spot_note ? [v3.blind_spot_note] : []))
      .map(bs => `<p class="blind-note">Angle mort : ${esc(bs)}</p>`).join('')}
    ${v3.boundary_note ? `<p class="boundary-note">${esc(v3.boundary_note)}</p>` : ''}
    ${v3.excluded_note ? `<p class="excl-note">Écarté : ${esc(v3.excluded_note)}</p>` : ''}
    ${g.nodes.length ? `
      <button type="button" class="artefact-carte" data-artefact="${index}">
        <span class="art-ico">${miniatureSvg(g)}</span>
        <span class="art-txt">
          <b>${esc(g.title)}</b>
          <small>Graphe · ${g.nodes.length} nœuds · ${g.edges.length} relations</small>
        </span>
        <span class="art-ouvrir">Ouvrir ↗</span>
      </button>
    ` : ''}
    <div class="actions">
      <button type="button" class="lien-btn" data-traitement="${index}">Voir le traitement →</button>
      <span class="ground-note"></span>
    </div>
  `;
  messagesEl.appendChild(el);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return el;
}

function appendUserMessage(displayText, docBadge = null) {
  $('#accueil')?.remove();
  const div = document.createElement('div');
  div.className = 'msg-user';
  div.innerHTML = esc(displayText) + (docBadge ? `<div><span class="msg-user-doc">📎 ${esc(docBadge)}</span></div>` : '');
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

/* ---------------- Soumission (Analyse / What-If / Question de suivi) ---------------- */
async function soumettre(rawPrompt) {
  const cleanPrompt = (rawPrompt || '').trim();
  if (!cleanPrompt && !attachedDoc) return;
  if (busy) return;

  busy = true;
  preloadRunId++;
  showError('');
  btnNewChat.hidden = false;
  updateSendState();

  const docSnapshot = attachedDoc;
  attachedDoc = null;
  attachedPill.hidden = true;

  const fullText = docSnapshot
    ? (cleanPrompt
        ? `${cleanPrompt}\n\n[Support d'architecture joint : ${docSnapshot.filename} — ${docSnapshot.kind}]\n${docSnapshot.extracted_text}`
        : `[Support d'architecture joint : ${docSnapshot.filename} — ${docSnapshot.kind}]\n${docSnapshot.extracted_text}`)
    : cleanPrompt;

  const displayLabel = cleanPrompt || `Analyse du schéma joint : ${docSnapshot.filename}`;
  appendUserMessage(displayLabel, docSnapshot ? `${docSnapshot.filename} (${docSnapshot.kind})` : null);

  const loading = document.createElement('div');
  loading.className = 'msg-bot';
  loading.innerHTML = '<div class="typing">Analyse sur l’ontologie</div>';
  messagesEl.appendChild(loading);
  messagesEl.scrollTop = messagesEl.scrollHeight;

  try {
    if (historique.length > 0 && !docSnapshot) {
      const prev = historique[historique.length - 1];
      const refResp = await fetch(`${API_BASE}/refine-v3`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          base_text: prev.fullText,
          refinement: cleanPrompt,
          current_fact_sheet: prev.analysis?.reasoning_report?.fact_sheet || null,
          options: { include_brief: false },
        }),
      });
      const refData = await refResp.json();
      if (refResp.ok && refData.is_architecture_update && refData.analysis && refData.v3) {
        loading.remove();
        const turn = {
          question: displayLabel,
          fullText: refData.updated_text,
          analysis: refData.analysis,
          v3: refData.v3,
          deltaHeadline: refData.delta_headline,
        };
        const idx = historique.push(turn) - 1;
        const botEl = renderBotTurn(turn, idx);
        ouvrirArtefact(idx);
        const md = await streamSynthesis(turn.fullText, botEl.querySelector('.phrase'), botEl.querySelector('.ground-note'));
        chatHistory.push({ role: 'user', content: displayLabel }, { role: 'assistant', content: md.slice(0, 400) });
        preloadGraphSummaries(turn.v3.graph);
        return;
      }

      // Question de suivi pure
      loading.remove();
      const qaEl = document.createElement('div');
      qaEl.className = 'msg-bot';
      qaEl.innerHTML = '<div class="phrase"><p class="typing">Réponse en cours</p></div><div class="actions"><span class="ground-note"></span></div>';
      messagesEl.appendChild(qaEl);
      const md = await streamSynthesis(prev.fullText, qaEl.querySelector('.phrase'), qaEl.querySelector('.ground-note'), cleanPrompt);
      chatHistory.push({ role: 'user', content: cleanPrompt }, { role: 'assistant', content: md.slice(0, 400) });
      return;
    }

    const resp = await fetch(`${API_BASE}/analyze-v3`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: fullText,
        options: { include_brief: false },
        used_vlm: Boolean(docSnapshot?.used_vlm),
        attached_filename: docSnapshot?.filename || null,
      }),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || "Erreur pendant l'analyse.");
    loading.remove();

    const turn = {
      question: displayLabel,
      fullText,
      analysis: data.analysis,
      v3: data.v3,
      deltaHeadline: null,
    };
    const idx = historique.push(turn) - 1;
    const botEl = renderBotTurn(turn, idx);
    if (turn.v3.graph.nodes.length) ouvrirArtefact(idx);

    const md = await streamSynthesis(fullText, botEl.querySelector('.phrase'), botEl.querySelector('.ground-note'));
    chatHistory.push({ role: 'user', content: displayLabel }, { role: 'assistant', content: md.slice(0, 400) });
    preloadGraphSummaries(turn.v3.graph);
  } catch (err) {
    loading.remove();
    showError(err.message || 'Serveur indisponible.');
  } finally {
    busy = false;
    updateSendState();
  }
}

/* ---------------- Artefact Graphe Cytoscape (exact v2) ---------------- */
function renderLegend() {
  $('#legende').innerHTML = Object.values(FAMILIES)
    .map(f => `<span>${svgForme(f.forme, f.color, 11)} ${esc(f.label)}</span>`)
    .join('');
}

function ouvrirArtefact(index, focusNodeId = null) {
  if (index < 0 || index >= historique.length) return;
  courant = index;
  const turn = historique[index];
  const g = turn.v3.graph;
  $('#vue-chat').classList.add('split');
  $('#artefact').hidden = false;
  $('#art-titre').textContent = g.title;
  $('#art-sous').textContent = `« ${turn.question.slice(0, 55)} » · ${g.nodes.length} nœuds · ${g.edges.length} relations`;
  document.querySelectorAll('.artefact-carte').forEach(c => c.classList.toggle('ouvert', +c.dataset.artefact === index));
  requestAnimationFrame(async () => {
    await dessinerGraphe();
    if (focusNodeId) selectionnerNoeud(focusNodeId, true);
  });
}

function fermerArtefact() {
  $('#artefact').hidden = true;
  $('#vue-chat').classList.remove('split');
  document.querySelectorAll('.artefact-carte').forEach(c => c.classList.remove('ouvert'));
}
$('#art-fermer').addEventListener('click', fermerArtefact);

function positionsColonnes(nodes) {
  const orderFam = Object.keys(FAMILIES);
  const cols = { entree: [], reponse: [], contexte: [] };
  nodes.forEach(n => (cols[n.role] || cols.contexte).push(n));
  Object.values(cols).forEach(arr => arr.sort((a, b) => orderFam.indexOf(a.fam) - orderFam.indexOf(b.fam)));
  const el = $('#cy');
  const W = Math.max(el.clientWidth || 620, 600);
  const H = Math.max(el.clientHeight || 440, 420);
  const X = { entree: W * 0.14, reponse: W * 0.50, contexte: W * 0.86 };
  const pos = {};
  for (const [col, list] of Object.entries(cols)) {
    const gap = Math.min(82, Math.max(54, (H - 60) / Math.max(list.length, 1)));
    const y0 = (H - (list.length - 1) * gap) / 2;
    list.forEach((n, i) => { pos[n.id] = { x: X[col], y: y0 + i * gap }; });
  }
  return pos;
}

async function ensureOntologyLoaded() {
  if (ontologyCache) return ontologyCache;
  const r = await fetch(`${API_BASE}/ontology-graph`);
  if (!r.ok) return { nodes: [], edges: [] };
  ontologyCache = await r.json();
  return ontologyCache;
}

async function dessinerGraphe() {
  const turn = historique[courant];
  if (!turn || $('#artefact').hidden) return;
  const g = turn.v3.graph;
  const complet = modeGraphe === 'complet';

  let nodesList = g.nodes;
  let edgesList = g.edges;
  const activeIds = new Set(g.nodes.map(n => n.id));
  const roleMap = Object.fromEntries(g.nodes.map(n => [n.id, n.role]));

  if (complet) {
    const onto = await ensureOntologyLoaded();
    nodesList = onto.nodes.map(n => ({ ...n, role: roleMap[n.id] || 'hors' }));
    edgesList = onto.edges;
  }

  const elements = [
    ...nodesList.map(n => {
      const f = FAMILIES[n.fam] || FAMILIES.socle;
      const pale = complet && !activeIds.has(n.id);
      return {
        data: { id: n.id, label: n.label, color: f.color, forme: f.forme },
        classes: `${n.role === 'hors' ? 'contexte' : n.role}${pale ? ' pale' : ''}`,
      };
    }),
    ...edgesList.map((e, k) => ({
      data: { id: `e${k}`, source: e.source, target: e.target, label: e.label || '' },
      classes: complet && !(activeIds.has(e.source) && activeIds.has(e.target)) ? 'pale' : '',
    })),
  ];

  if (cy) cy.destroy();
  $('#fiche').hidden = true;
  cy = cytoscape({
    container: $('#cy'),
    elements,
    wheelSensitivity: 0.25,
    style: [
      {
        selector: 'node',
        style: {
          shape: 'data(forme)', 'background-color': 'data(color)', label: 'data(label)',
          width: 22, height: 22, 'font-family': 'Ubuntu, sans-serif', 'font-size': 11, color: '#CCCCCC',
          'text-valign': 'bottom', 'text-margin-y': 6, 'text-wrap': 'wrap', 'text-max-width': 120,
          'border-width': 0, 'text-outline-color': '#111611', 'text-outline-width': 2,
        },
      },
      { selector: 'node.contexte', style: { width: 24, height: 24, 'background-opacity': 0.9, 'font-size': 11, color: '#E2EDD0' } },
      { selector: 'node.reponse', style: { width: 34, height: 34, 'font-weight': 700, 'font-size': 12, color: '#FFFFFF' } },
      { selector: 'node.entree', style: { width: 28, height: 28, 'border-width': 3, 'border-color': '#FFFFFF', 'font-weight': 700, color: '#FFFFFF' } },
      { selector: 'node.pale', style: { opacity: 0.15 } },
      { selector: 'node:selected', style: { 'underlay-color': 'data(color)', 'underlay-opacity': 0.25, 'underlay-padding': 9, 'underlay-shape': 'ellipse' } },
      {
        selector: 'edge',
        style: {
          width: 1.2, 'line-color': '#394338', 'target-arrow-color': '#394338',
          'target-arrow-shape': 'triangle', 'arrow-scale': 0.8, 'curve-style': 'bezier',
          label: 'data(label)', 'font-family': 'Ubuntu, sans-serif', 'font-size': 9, color: '#666666',
          'text-background-color': '#111611', 'text-background-opacity': 1, 'text-background-padding': 2,
          'text-rotation': 'autorotate',
        },
      },
      { selector: 'edge.pale', style: { opacity: 0.1, label: '' } },
      { selector: 'edge.hl', style: { 'line-color': '#89BD57', 'target-arrow-color': '#89BD57', width: 2, color: '#CCCCCC' } },
    ],
    layout: complet
      ? { name: 'cose', animate: false, nodeRepulsion: 8500, idealEdgeLength: 90, padding: 30, randomize: false }
      : { name: 'preset', positions: positionsColonnes(nodesList), padding: 40 },
  });

  cy.on('tap', 'node', e => selectionnerNoeud(e.target.id(), false));
  cy.on('tap', e => { if (e.target === cy) fermerFiche(); });
  cy.on('mouseover', 'node', () => { $('#cy').style.cursor = 'pointer'; });
  cy.on('mouseout', 'node', () => { $('#cy').style.cursor = ''; });
}

/* ---------------- Fiche d'un nœud ---------------- */
function findNodeData(id) {
  const fromResp = historique[courant]?.v3?.graph?.nodes?.find(n => n.id === id);
  return fromResp || ontologyCache?.nodes?.find(n => n.id === id) || null;
}

function renderFiche(id) {
  const n = findNodeData(id);
  if (!n) return '';
  const f = FAMILIES[n.fam] || FAMILIES.socle;
  const role = n.role || 'hors';
  const edges = modeGraphe === 'complet' ? (ontologyCache?.edges || []) : (historique[courant]?.v3?.graph?.edges || []);

  const propsHtml = (n.props || []).length
    ? `<h4>Propriétés</h4><dl class="kv">${n.props.map(p => {
        const vals = Array.isArray(p.value) ? p.value : [p.value];
        return `<dt>${esc(p.label)}</dt><dd>${vals.map(v => `<span class="val">${esc(v)}</span>`).join('')}</dd>`;
      }).join('')}</dl>`
    : '';

  const grouped = {};
  for (const e of edges) {
    if (e.source === id) {
      const other = findNodeData(e.target);
      if (other) (grouped[e.label || 'lié à'] = grouped[e.label || 'lié à'] || []).push(other);
    } else if (e.target === id) {
      const other = findNodeData(e.source);
      if (other) (grouped[`← ${e.label || 'lié depuis'}`] = grouped[`← ${e.label || 'lié depuis'}`] || []).push(other);
    }
  }
  const relsHtml = Object.entries(grouped).map(([verb, list]) => `
    <div class="rel-groupe">
      <span class="verbe">${esc(verb)} (${list.length})</span>
      ${list.slice(0, 10).map(o => `<div class="rel-item"><button type="button" class="puce" style="--c:${(FAMILIES[o.fam] || FAMILIES.socle).color}" data-noeud="${esc(o.id)}">${esc(o.label)}</button></div>`).join('')}
    </div>
  `).join('');

  const isIso = String(n.referentiel || '').startsWith('iso-');
  const urlRow = n.source_url && !isIso ? `<dt>Source</dt><dd><a href="${esc(n.source_url)}" target="_blank" rel="noopener">${esc(n.source_ref || 'Texte officiel')} ↗</a></dd>` : '';

  const cachedSummary = nodeSummaryCache.get(n.id);
  const summaryHtml = !n.id.startsWith('concept:')
    ? (cachedSummary
        ? `<div class="summary-box">${esc(cachedSummary)}</div>`
        : '<div class="summary-box typing">Résumé en français clair</div>')
    : '';

  return `
    <button type="button" class="icone-btn fermer" aria-label="Fermer">&times;</button>
    <div class="fam-tag" style="--c:${f.color}">${svgForme(f.forme, f.color, 12)} ${esc(f.label)}</div>
    <h3>${esc(n.full_label || n.label)}</h3>
    <p class="desc">${esc(n.desc || '')}</p>
    <div id="fiche-summary-slot" data-node-id="${esc(n.id)}">${summaryHtml}</div>
    ${propsHtml}
    <h4>Dans cette réponse</h4>
    <span class="role ${esc(role)}">${esc(LIBELLES_ROLE[role] || role)}</span>
    <dl class="kv">
      ${n.reason ? `<dt>Motif</dt><dd>${esc(n.reason)}</dd>` : ''}
      <dt>Référentiel</dt><dd>${esc(n.source || 'Ontologie')} · ${esc(n.trust_label || 'Source officielle')}</dd>
      ${urlRow}
    </dl>
    <h4>Relations</h4>
    ${relsHtml || '<div class="sous">Aucune</div>'}
  `;
}

async function fetchNodeSummary(n) {
  if (!n || n.id.startsWith('concept:')) return '';
  if (nodeSummaryCache.has(n.id)) return nodeSummaryCache.get(n.id);
  if (nodeSummaryInflight.has(n.id)) return nodeSummaryInflight.get(n.id);

  const prom = (async () => {
    try {
      const r = await fetch(`${API_BASE}/summarize-node`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          node_id: n.id,
          title: n.full_label || n.label || n.id,
          referentiel: n.referentiel || '',
          source_ref: n.source_ref || '',
          excerpt: n.desc || '',
        }),
      });
      const d = await r.json();
      const summary = d.summary || n.desc || '';
      if (summary) nodeSummaryCache.set(n.id, summary);
      const slot = $('#fiche-summary-slot');
      if (slot && slot.dataset.nodeId === n.id) {
        slot.innerHTML = `<div class="summary-box">${esc(summary)}</div>`;
      }
      return summary;
    } catch {
      const fallback = n.desc || '';
      const slot = $('#fiche-summary-slot');
      if (slot && slot.dataset.nodeId === n.id && fallback) {
        slot.innerHTML = `<div class="summary-box">${esc(fallback)}</div>`;
      }
      return fallback;
    } finally {
      nodeSummaryInflight.delete(n.id);
    }
  })();

  nodeSummaryInflight.set(n.id, prom);
  return prom;
}

async function preloadGraphSummaries(graph) {
  const myRun = ++preloadRunId;
  const targets = (graph?.nodes || [])
    .filter(n => n.id && !n.id.startsWith('concept:') && !nodeSummaryCache.has(n.id))
    .sort((a, b) => (a.role === 'reponse' ? 0 : 1) - (b.role === 'reponse' ? 0 : 1));
  for (const n of targets) {
    if (myRun !== preloadRunId || busy) return;
    await fetchNodeSummary(n);
  }
}

function selectionnerNoeud(id, centrer = true) {
  const fiche = $('#fiche');
  const html = renderFiche(id);
  if (!html) return;
  fiche.innerHTML = html;
  fiche.hidden = false;
  fiche.scrollTop = 0;
  const nodeObj = findNodeData(id);
  if (nodeObj && !nodeObj.id.startsWith('concept:') && !nodeSummaryCache.has(nodeObj.id)) {
    fetchNodeSummary(nodeObj);
  }
  if (!cy) return;
  requestAnimationFrame(() => {
    cy.resize();
    cy.elements().unselect();
    cy.edges().removeClass('hl');
    const n = cy.getElementById(id);
    if (!n.length) return;
    n.select();
    n.connectedEdges().addClass('hl');
    if (centrer) cy.animate({ center: { eles: n }, duration: 240 });
  });
}

function fermerFiche() {
  $('#fiche').hidden = true;
  if (cy) { cy.elements().unselect(); cy.edges().removeClass('hl'); requestAnimationFrame(() => cy.resize()); }
}

$('#fiche').addEventListener('click', e => {
  if (e.target.closest('.fermer')) { fermerFiche(); return; }
  const p = e.target.closest('[data-noeud]');
  if (p) { selectionnerNoeud(p.dataset.noeud, true); }
});

document.querySelectorAll('.seg-btn').forEach(b => b.addEventListener('click', () => {
  document.querySelectorAll('.seg-btn').forEach(x => x.classList.toggle('active', x === b));
  modeGraphe = b.dataset.mode;
  dessinerGraphe();
}));

/* ---------------- Vue Traitement (moteur Graph-Driven sur 5 colonnes Bézier) ---------------- */
let currentLinks = [];

function majHistorique() {
  $('#historique').innerHTML = historique
    .map((t, i) => `<option value="${i}"${i === courant ? ' selected' : ''}>${esc(t.question.slice(0, 100))}</option>`)
    .join('');
}
$('#historique').addEventListener('change', e => { courant = +e.target.value; dessinerSchema(); });

function renderCard(card) {
  if (card.kind === 'token') {
    const isVide = card.status === 'vide';
    return `<div class="carte jeton ${isVide ? 'vide' : ''}" id="${esc(card.id)}" data-k="${esc(card.id)}">${esc(card.title)}${card.subtitle ? `<div class="sous">${esc(card.subtitle)}</div>` : ''}</div>`;
  }
  const f = FAMILIES[card.fam] || FAMILIES.socle;
  const cls = card.status === 'elimine'
    ? 'elimine'
    : (card.status === 'final' ? 'reponse-finale' : (card.status === 'intention' ? 'intention' : 'garde'));
  const clickableCls = card.node_id ? 'clickable' : '';
  const jumpAttr = card.node_id ? ` data-jump-node="${esc(card.node_id)}"` : '';
  const origHtml = card.origin ? `<span class="origine o-${esc(card.origin)}">${esc(card.origin)}</span>` : '';
  const scoreHtml = card.score
    ? `<div class="barre"><i style="width:${Math.min(100, Math.round((card.score / (card.max_score || 1)) * 100))}%"></i></div><div class="score">score ${esc(card.score)}</div>`
    : '';
  const itemsHtml = card.items?.length ? `<ul>${card.items.map(it => `<li>${esc(it)}</li>`).join('')}</ul>` : '';
  const icon = card.status === 'elimine' ? '✕' : (card.status === 'intention' ? '◆' : '✓');

  return `
    <div class="carte ${card.origin ? '' : 'c-noeud'} ${cls} ${clickableCls}"${jumpAttr} id="${esc(card.id)}" data-k="${esc(card.id)}" style="--c:${f.color}">
      <div><b>${esc(card.title)}</b>${origHtml}</div>
      ${card.subtitle ? `<div class="sous">${esc(card.subtitle)}</div>` : ''}
      ${scoreHtml}
      ${itemsHtml}
      ${card.reason ? `<div class="raison">${icon} ${esc(card.reason)}</div>` : ''}
    </div>
  `;
}

function dessinerSchema() {
  const turn = historique[courant];
  if (!turn) {
    $('#schema').innerHTML = '<div class="vide-etat">Pose une question dans le chat pour voir son traitement.</div>';
    $('#tr-stats').innerHTML = '';
    return;
  }
  majHistorique();
  const tr = turn.v3.traitement;
  const st = tr.stats || {};
  $('#tr-stats').innerHTML = [
    [st.mots ?? 0, 'mots'],
    [st.gardes ?? 0, 'gardés'],
    [st.ecartes ?? 0, 'écartés'],
    [st.regles ?? 0, 'règles AI Act'],
    [st.angles_morts ?? 0, 'angles morts'],
    [st.exclusions ?? 0, 'exclusions'],
    [st.actions ?? 0, 'actions P0/P1'],
  ].map(([n, l]) => `<span class="stat"><b>${n}</b>${l}</span>`).join('')
    + (st.vlm ? '<span class="stat"><b>VLM</b>RAM</span>' : '');

  currentLinks = tr.links || [];
  $('#schema').innerHTML = '<svg id="liens" class="liens"></svg>' + tr.columns.map(col => `
    <div class="col">
      <div class="col-head">
        <div class="col-num">${esc(col.num)}</div>
        <div class="col-titre">${esc(col.titre)}</div>
        <div class="col-desc">${esc(col.desc)}</div>
      </div>
      ${col.cards.map(renderCard).join('') || '<div class="vide-etat">Aucun élément.</div>'}
    </div>
  `).join('');

  requestAnimationFrame(tracerLiens);
}

function tracerLiens() {
  const schema = $('#schema');
  const svg = $('#liens');
  if (!svg || !schema.offsetParent) return;
  const box = schema.getBoundingClientRect();
  svg.innerHTML = currentLinks.map(l => {
    const a = document.getElementById(l.de);
    const b = document.getElementById(l.vers);
    if (!a || !b) return '';
    const ra = a.getBoundingClientRect();
    const rb = b.getBoundingClientRect();
    const x1 = ra.right - box.left;
    const y1 = ra.top + ra.height / 2 - box.top;
    const x2 = rb.left - box.left;
    const y2 = rb.top + rb.height / 2 - box.top;
    const dx = Math.max(24, (x2 - x1) / 2);
    return `<path d="M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}" stroke="${esc(l.coul)}" class="${esc(l.cls || '')}" data-de="${esc(l.de)}" data-vers="${esc(l.vers)}"/>`;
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
  const visited = new Set([k]);
  for (let pass = 0; pass < 4; pass++) {
    schema.querySelectorAll('path[data-de]').forEach(p => {
      if (visited.has(p.dataset.de) || visited.has(p.dataset.vers)) {
        p.classList.add('hl');
        visited.add(p.dataset.de);
        visited.add(p.dataset.vers);
        document.getElementById(p.dataset.de)?.classList.add('hl');
        document.getElementById(p.dataset.vers)?.classList.add('hl');
      }
    });
  }
});
$('#schema').addEventListener('mouseleave', () => {
  const schema = $('#schema');
  schema.classList.remove('focus');
  schema.querySelectorAll('.hl').forEach(x => x.classList.remove('hl'));
});
$('#schema').addEventListener('click', e => {
  const jump = e.target.closest('[data-jump-node]');
  if (!jump) return;
  changerVue('chat');
  ouvrirArtefact(courant, jump.dataset.jumpNode);
});

/* ---------------- Onglets & Navigation ---------------- */
function changerVue(vue) {
  document.querySelectorAll('.tab').forEach(t => {
    const active = t.dataset.vue === vue;
    t.classList.toggle('active', active);
    t.setAttribute('aria-selected', String(active));
  });
  $('#vue-chat').hidden = vue !== 'chat';
  $('#vue-traitement').hidden = vue !== 'traitement';
  if (vue === 'traitement') dessinerSchema();
  else if (!$('#artefact').hidden && courant >= 0) requestAnimationFrame(() => cy && cy.resize());
}
document.querySelectorAll('.tab').forEach(t => t.addEventListener('click', () => changerVue(t.dataset.vue)));

function resetSession() {
  historique.length = 0;
  chatHistory = [];
  courant = -1;
  attachedDoc = null;
  attachedPill.hidden = true;
  btnNewChat.hidden = true;
  showError('');
  fermerArtefact();
  changerVue('chat');
  messagesEl.innerHTML = `
    <div class="accueil" id="accueil">
      <h1>Interroger l'ontologie</h1>
      <p>Pose une question ou joins un schéma : la réponse arrive dans le chat, avec son graphe de connaissances et son traitement étape par étape.</p>
    </div>`;
  saisieEl.value = '';
  ajusterSaisie();
  saisieEl.focus();
}
btnNewChat.addEventListener('click', resetSession);
$('#brand-reset').addEventListener('click', resetSession);

messagesEl.addEventListener('click', e => {
  const art = e.target.closest('[data-artefact]');
  if (art) { ouvrirArtefact(+art.dataset.artefact); return; }
  const tr = e.target.closest('[data-traitement]');
  if (tr) { courant = +tr.dataset.traitement; changerVue('traitement'); return; }
  const focusBtn = e.target.closest('[data-focus-node]');
  if (focusBtn) { ouvrirArtefact(+(focusBtn.dataset.openTurn ?? courant), focusBtn.dataset.focusNode); }
});

$('#suggestions').innerHTML = SUGGESTIONS
  .map((q, i) => `<button type="button" class="sugg" data-sugg="${i}" title="${esc(q.texte)}">${esc(q.titre)}</button>`)
  .join('');
$('#suggestions').addEventListener('click', e => {
  const b = e.target.closest('[data-sugg]');
  if (!b) return;
  saisieEl.value = '';
  ajusterSaisie();
  soumettre(SUGGESTIONS[+b.dataset.sugg].texte);
});

$('#composer').addEventListener('submit', e => {
  e.preventDefault();
  const txt = saisieEl.value;
  saisieEl.value = '';
  ajusterSaisie();
  soumettre(txt);
});
saisieEl.addEventListener('input', ajusterSaisie);
saisieEl.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    if (!envoyerBtn.disabled) $('#composer').requestSubmit();
  }
});

renderLegend();
ajusterSaisie();
checkHealth();
saisieEl.focus();
