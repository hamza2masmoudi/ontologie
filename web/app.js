// web/app.js — Cartographe v3 : Chat + Artefact Graphe (6 familles VONA) + Traitement live (5 colonnes Bézier)
// Branché sur le moteur Graph-Driven Python (4 802 nœuds, 13 référentiels, VLM+OCR RAM, Qwen3.5 + filet R1-R9).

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
  entree: "Point d'entrée",
  reponse: 'Réponse retenue',
  contexte: 'Contexte relié',
  hors: 'Hors de cette réponse',
};

const SUGGESTIONS = [
  {
    titre: 'Banque : RAG + agent MCP ERP',
    texte: "Nous sommes une banque française (déployeur). Nous déployons un assistant IA interne connecté à notre base documentaire RAG (pgvector) contenant nos contrats clients et données personnelles, ainsi qu'un agent autonome relié via un serveur MCP en écriture à notre ERP pour traiter les emails clients entrants et initier des remboursements. L'authentification SSO est déjà en place, mais il n'y a pas de cloisonnement ACL dans l'index RAG et une validation humaine n'est demandée qu'au-delà de 10 000 €.",
  },
  {
    titre: 'Scoring de CV RH en SaaS',
    texte: "Nous sommes un groupe européen déployant un outil SaaS américain de pré-sélection et scoring de CV pour nos équipes RH, que nous fine-tunons sur nos données historiques internes et proposons sous notre propre marque à nos filiales. Quelles obligations AI Act (échéances, livrables DPO), articulations RGPD et repères ISO 42001 s'appliquent ?",
  },
  {
    titre: 'SOC : LLM + playbooks EDR',
    texte: "Notre SOC déploie un assistant LLM auto-hébergé (open-weights) connecté au SIEM pour trier les alertes, enrichir avec de la CTI et déclencher automatiquement des playbooks de confinement EDR sur les postes suspects. En parallèle, nos développeurs copient-collent du code source dans ChatGPT grand public. Quelles menaces et mesures D3FEND / NIST 800-53 prioriser ?",
  },
  {
    titre: 'Données RH dans ChatGPT',
    texte: "Qu'est-ce que nous risquons si des collaborateurs copient des données RH dans une conversation ChatGPT grand public ?",
  },
];

// État de la session
const historique = []; // [{ question, fullText, analysis, v3, synthesisMd, deltaHeadline, attachedFilename, usedVlm }]
let courant = -1;
let modeGraphe = 'reponse';
let cy = null;
let ontologyCache = null; // chargé à la demande depuis /v1/ontology-graph
let attachedDoc = null;   // { filename, kind, pages_or_slides, extracted_text, used_vlm }
let busy = false;
let chatHistoryForLlm = []; // [{ role, content }] pour les questions de suivi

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

/* ---------------- Aides SVG & Markdown sûr ---------------- */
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
  const fmtInline = txt => esc(txt)
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`([^`]+)`/g, '<code>$1</code>');

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      if (inUl) { html += '</ul>'; inUl = false; }
      continue;
    }
    if (line.startsWith('### ') || line.startsWith('## ')) {
      if (inUl) { html += '</ul>'; inUl = false; }
      html += `<h3>${fmtInline(line.replace(/^#{2,3}\s+/, ''))}</h3>`;
    } else if (/^[-*•]\s+/.test(line)) {
      if (!inUl) { html += '<ul>'; inUl = true; }
      html += `<li>${fmtInline(line.replace(/^[-*•]\s+/, ''))}</li>`;
    } else {
      if (inUl) { html += '</ul>'; inUl = false; }
      html += `<p>${fmtInline(line)}</p>`;
    }
  }
  if (inUl) html += '</ul>';
  return html || '<p class="typing">Synthèse en cours</p>';
}

function miniatureSvg(v3Graph) {
  const nodes = (v3Graph?.nodes || []).slice(0, 12);
  const edges = v3Graph?.edges || [];
  if (!nodes.length) return '<svg viewBox="0 0 54 42"></svg>';
  const pos = {};
  nodes.forEach((n, i) => {
    const a = (i / nodes.length) * Math.PI * 2 - Math.PI / 2;
    const r = n.role === 'entree' ? 7 : 14;
    pos[n.id] = [27 + Math.cos(a) * r, 21 + Math.sin(a) * r * 0.85];
  });
  const eHtml = edges
    .filter(e => pos[e.source] && pos[e.target])
    .slice(0, 18)
    .map(e => `<line x1="${pos[e.source][0]}" y1="${pos[e.source][1]}" x2="${pos[e.target][0]}" y2="${pos[e.target][1]}" stroke="#394338" stroke-width="0.9"/>`)
    .join('');
  const nHtml = nodes
    .map(n => {
      const col = (FAMILIES[n.fam] || FAMILIES.socle).color;
      return `<circle cx="${pos[n.id][0]}" cy="${pos[n.id][1]}" r="${n.role === 'reponse' ? 3 : 2.2}" fill="${col}"/>`;
    })
    .join('');
  return `<svg viewBox="0 0 54 42" aria-hidden="true">${eHtml}${nHtml}</svg>`;
}

function showError(msg) {
  inputErrorEl.textContent = msg;
  inputErrorEl.hidden = !msg;
}

function updateSendState() {
  const hasContent = saisieEl.value.trim().length > 0 || Boolean(attachedDoc);
  envoyerBtn.disabled = busy || !hasContent;
}

function ajusterSaisie() {
  saisieEl.style.height = 'auto';
  saisieEl.style.height = Math.min(saisieEl.scrollHeight, 140) + 'px';
  updateSendState();
}

/* ---------------- Statut santé local (/v1/health) ---------------- */
async function checkHealth() {
  try {
    const r = await fetch(`${API_BASE}/health`);
    if (!r.ok) return;
    const h = await r.json();
    const parts = [];
    if (h.mlx_available) parts.push('MLX local');
    else if (h.ollama_available) parts.push('Ollama local');
    else parts.push('Déterministe');
    if (h.vlm_available) parts.push('VLM RAM');
    else if (h.ocr_available) parts.push('OCR RAM');
    badgeLlm.textContent = parts.join(' · ');
    badgeLlm.classList.toggle('actif', Boolean(h.mlx_available || h.ollama_available || h.vlm_available));
  } catch {
    badgeLlm.textContent = 'Déterministe';
  }
}

/* ---------------- Pièce jointe (VLM + OCR en RAM) ---------------- */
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
  const prev = attachBtn.textContent;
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
    const vlmBadge = data.used_vlm ? ' · vision VLM locale' : '';
    attachedLabel.textContent = `📎 ${data.filename} · ${data.kind}${vlmBadge} (RAM)`;
    attachedPill.hidden = false;
    updateSendState();
  } catch (err) {
    attachedDoc = null;
    attachedPill.hidden = true;
    showError(err.message);
  } finally {
    attachBtn.disabled = false;
    attachBtn.textContent = prev;
    fileInput.value = '';
  }
});

/* ---------------- Streaming SSE (/v1/synthesize/stream) ---------------- */
async function streamSynthesis(fullText, targetEl, metaEl, followupQuestion = null) {
  const t0 = performance.now();
  let accumulated = '';
  let modelName = 'déterministe';
  try {
    const resp = await fetch(`${API_BASE}/synthesize/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: fullText,
        followup_question: followupQuestion,
        history: chatHistoryForLlm.slice(-4),
        options: { include_brief: false },
      }),
    });
    if (!resp.ok || !resp.body) throw new Error('Synthèse indisponible');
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
            accumulated += evt.delta;
            if (evt.model) modelName = evt.model;
            targetEl.innerHTML = renderSafeMarkdown(accumulated);
            messagesEl.scrollTop = messagesEl.scrollHeight;
          }
          if (evt.done) {
            if (evt.final_markdown) accumulated = evt.final_markdown;
            if (evt.model) modelName = evt.model;
            targetEl.innerHTML = renderSafeMarkdown(accumulated);
          }
        } catch {}
      }
    }
    const sec = ((performance.now() - t0) / 1000).toFixed(1);
    metaEl.innerHTML = `<span>Synthèse (${esc(modelName)} · ${sec} s)</span><span>Contrôle liste blanche R1–R7 actif</span>`;
    return accumulated;
  } catch {
    metaEl.innerHTML = `<span>Synthèse déterministe</span><span>Ancrée sur le graphe officiel</span>`;
    return accumulated;
  }
}

/* ---------------- Construction d'un message bot V3 ---------------- */
function renderBotTurn(turn, index) {
  const a = turn.analysis;
  const v3 = turn.v3;
  const rr = a.reasoning_report || {};
  const exec = a.executive_summary || {};
  const actions = rr.recommended_actions || [];
  const scenarios = a.risk_scenarios || [];
  const excluded = rr.excluded_reasons || [];
  const role = exec.role || rr.role_profile?.role_label || 'Organisation';
  const qual = rr.qualification_label || exec.qualification_hint || 'Système IA analysé';
  const isCritical = (rr.applicable_rules || []).some(r => r.severity === 'alerte_critique')
    || scenarios.some(s => (s.severity || '').toLowerCase() === 'critique');

  const el = document.createElement('div');
  el.className = 'msg-bot';
  el.dataset.turn = String(index);

  const actionsHtml = actions.length ? `
    <div class="bot-actions-list">
      ${actions.slice(0, 4).map(act => `
        <button type="button" class="act-row ${act.priority === 'P0' ? 'p0' : ''}" data-open-turn="${index}" data-focus-node="${esc(act.node_id || '')}">
          <span class="act-prio">${esc(act.code || '')} · ${esc(act.priority || 'P1')}</span>
          <span>${esc(act.title_fr || '')}</span>
          <span class="act-owner">${esc(act.owner || '')}</span>
        </button>
      `).join('')}
    </div>
  ` : '';

  const scenariosHtml = scenarios.length ? `
    <details class="bot-details">
      <summary>Scénarios d'attaque prouvés (${scenarios.length})</summary>
      <ul>
        ${scenarios.slice(0, 4).map(sc => {
          const nid = (sc.source_nodes && sc.source_nodes[0]?.id) || '';
          return `<li><strong>${esc(sc.title || '')}</strong> — ${esc(sc.step_1_entry || '')} → ${esc(sc.step_3_impact || '')}${nid ? ` <button type="button" class="puce" style="--c:#9882B9" data-open-turn="${index}" data-focus-node="${esc(nid)}">Voir sur le graphe</button>` : ''}</li>`;
        }).join('')}
      </ul>
    </details>
  ` : '';

  const excludedHtml = excluded.length ? `
    <details class="bot-details">
      <summary>Exclusions logiques tracées (${excluded.length})</summary>
      <ul>${excluded.map(ex => `<li>${esc(ex)}</li>`).join('')}</ul>
    </details>
  ` : '';

  el.innerHTML = `
    ${turn.deltaHeadline ? `<div class="delta-banner"><b>Simulation What-If :</b> ${esc(turn.deltaHeadline)}</div>` : ''}
    <div class="bot-head">
      <span class="bot-pill ok">Rôle : ${esc(role)}</span>
      <span class="bot-pill ${isCritical ? 'crit' : 'warn'}">${esc(qual)}</span>
      <span class="bot-pill">${a.par_referentiel.length} référentiels · ${v3.graph.nodes.length} nœuds</span>
    </div>

    <div class="synth-box">
      <div class="synth-content"><p class="typing">Rédaction de la synthèse locale</p></div>
      <div class="synth-meta"><span>Graphe prouvé en &lt; 100 ms</span><span>Filet anti-hallucination R1–R7</span></div>
    </div>

    ${actionsHtml}
    ${scenariosHtml}
    ${excludedHtml}

    <button type="button" class="artefact-carte" data-artefact="${index}">
      <span class="art-ico">${miniatureSvg(v3.graph)}</span>
      <span class="art-meta">
        <span class="k">Artefact · graphe ontologique</span>
        <span class="t">${esc(v3.graph.title)}</span>
        <span class="s">${v3.graph.nodes.length} nœuds · ${v3.graph.edges.length} relations · cliquer pour explorer</span>
      </span>
    </button>

    <div class="actions">
      <button type="button" class="lien-btn" data-traitement="${index}">Voir le traitement (5 colonnes) →</button>
      <button type="button" class="lien-btn" data-export-pdf="${index}">Exporter PDF</button>
      <button type="button" class="lien-btn" data-export-json="${index}">JSON</button>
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

/* ---------------- Flux principal d'envoi ---------------- */
async function soumettre(rawPrompt) {
  const cleanPrompt = (rawPrompt || '').trim();
  if (!cleanPrompt && !attachedDoc) return;
  if (busy) return;

  busy = true;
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

  const displayLabel = cleanPrompt || `Analyse du support joint : ${docSnapshot.filename}`;
  appendUserMessage(displayLabel, docSnapshot ? `${docSnapshot.filename} (${docSnapshot.kind})` : null);

  const loading = document.createElement('div');
  loading.className = 'msg-bot';
  loading.innerHTML = '<div class="typing">Analyse déterministe sur 4 802 nœuds</div>';
  messagesEl.appendChild(loading);
  messagesEl.scrollTop = messagesEl.scrollHeight;

  try {
    // Cas 2 : message de suivi sur une analyse existante (sans nouveau doc joint)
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
          synthesisMd: '',
          attachedFilename: null,
          usedVlm: false,
        };
        const idx = historique.push(turn) - 1;
        const botEl = renderBotTurn(turn, idx);
        ouvrirArtefact(idx);
        const md = await streamSynthesis(
          turn.fullText,
          botEl.querySelector('.synth-content'),
          botEl.querySelector('.synth-meta'),
          null,
        );
        turn.synthesisMd = md;
        chatHistoryForLlm.push({ role: 'user', content: displayLabel }, { role: 'assistant', content: md.slice(0, 500) });
        return;
      }

      // Question de suivi pure (sans modification d'architecture)
      loading.remove();
      const qaEl = document.createElement('div');
      qaEl.className = 'msg-bot';
      qaEl.innerHTML = `
        <div class="synth-box">
          <div class="synth-content"><p class="typing">Réponse ancrée sur l'analyse en cours</p></div>
          <div class="synth-meta"><span>Question de suivi</span><span>Ancrée sur le graphe</span></div>
        </div>`;
      messagesEl.appendChild(qaEl);
      const md = await streamSynthesis(
        prev.fullText,
        qaEl.querySelector('.synth-content'),
        qaEl.querySelector('.synth-meta'),
        cleanPrompt,
      );
      chatHistoryForLlm.push({ role: 'user', content: cleanPrompt }, { role: 'assistant', content: md.slice(0, 500) });
      return;
    }

    // Cas 1 : nouvelle analyse complète V3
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
      synthesisMd: '',
      attachedFilename: docSnapshot?.filename || null,
      usedVlm: Boolean(docSnapshot?.used_vlm),
    };
    const idx = historique.push(turn) - 1;
    const botEl = renderBotTurn(turn, idx);
    ouvrirArtefact(idx);

    const md = await streamSynthesis(
      fullText,
      botEl.querySelector('.synth-content'),
      botEl.querySelector('.synth-meta'),
      null,
    );
    turn.synthesisMd = md;
    chatHistoryForLlm.push({ role: 'user', content: displayLabel }, { role: 'assistant', content: md.slice(0, 500) });
  } catch (err) {
    loading.remove();
    showError(err.message || 'Impossible de joindre le serveur Cartographe.');
  } finally {
    busy = false;
    updateSendState();
  }
}

/* ---------------- Artefact Graphe Cytoscape (Split-Screen) ---------------- */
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
  $('#art-sous').textContent = `${g.nodes.length} nœuds · ${g.edges.length} relations · ${turn.analysis.par_referentiel.length} référentiels`;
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
  const W = Math.max(el.clientWidth || 640, 620);
  const H = Math.max(el.clientHeight || 460, 440);
  const X = { entree: W * 0.14, reponse: W * 0.52, contexte: W * 0.87 };
  const pos = {};
  for (const [colName, list] of Object.entries(cols)) {
    const gap = Math.min(72, Math.max(46, (H - 60) / Math.max(list.length, 1)));
    const startY = (H - (list.length - 1) * gap) / 2;
    list.forEach((n, i) => {
      pos[n.id] = { x: X[colName] + (i % 2 === 0 ? -14 : 14), y: startY + i * gap };
    });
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
    ...edgesList.map((e, k) => {
      const pale = complet && !(activeIds.has(e.source) && activeIds.has(e.target));
      return {
        data: { id: `e${k}`, source: e.source, target: e.target, label: e.label || '' },
        classes: pale ? 'pale' : '',
      };
    }),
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
          width: 22, height: 22, 'font-family': 'Ubuntu, -apple-system, sans-serif',
          'font-size': 10.5, color: '#D2D7D1', 'text-valign': 'bottom', 'text-margin-y': 6,
          'text-wrap': 'wrap', 'text-max-width': 125, 'border-width': 0,
          'text-outline-color': '#111611', 'text-outline-width': 2,
        },
      },
      { selector: 'node.contexte', style: { width: 17, height: 17, 'background-opacity': 0.55, 'font-size': 9.5, color: '#9AA399' } },
      { selector: 'node.reponse', style: { width: 32, height: 32, 'font-weight': 700, 'font-size': 11.5, color: '#FFFFFF' } },
      { selector: 'node.entree', style: { width: 28, height: 28, 'border-width': 3, 'border-color': '#FFFFFF', 'font-weight': 700, color: '#FFFFFF' } },
      { selector: 'node.pale', style: { opacity: 0.2 } },
      { selector: 'node:selected', style: { 'underlay-color': 'data(color)', 'underlay-opacity': 0.28, 'underlay-padding': 9, 'underlay-shape': 'ellipse' } },
      {
        selector: 'edge',
        style: {
          width: 1.2, 'line-color': '#394338', 'target-arrow-color': '#394338',
          'target-arrow-shape': 'triangle', 'arrow-scale': 0.8, 'curve-style': 'bezier',
          label: 'data(label)', 'font-family': 'Ubuntu, sans-serif', 'font-size': 9, color: '#707A6F',
          'text-background-color': '#111611', 'text-background-opacity': 1, 'text-background-padding': 2,
          'text-rotation': 'autorotate',
        },
      },
      { selector: 'edge.pale', style: { opacity: 0.1, label: '' } },
      { selector: 'edge.hl', style: { 'line-color': '#89BD57', 'target-arrow-color': '#89BD57', width: 2.2, color: '#E2EDD0' } },
    ],
    layout: complet
      ? { name: 'cose', animate: false, nodeRepulsion: 7500, idealEdgeLength: 85, padding: 30, randomize: false }
      : { name: 'preset', positions: positionsColonnes(nodesList), padding: 38 },
  });

  cy.on('tap', 'node', e => selectionnerNoeud(e.target.id(), false));
  cy.on('tap', e => { if (e.target === cy) fermerFiche(); });
  cy.on('mouseover', 'node', () => { $('#cy').style.cursor = 'pointer'; });
  cy.on('mouseout', 'node', () => { $('#cy').style.cursor = ''; });
}

/* ---------------- Fiche latérale d'un nœud ---------------- */
function findNodeData(id) {
  const turn = historique[courant];
  const fromResp = turn?.v3?.graph?.nodes?.find(n => n.id === id);
  if (fromResp) return fromResp;
  return ontologyCache?.nodes?.find(n => n.id === id) || null;
}

function renderFiche(id) {
  const n = findNodeData(id);
  if (!n) return '';
  const f = FAMILIES[n.fam] || FAMILIES.socle;
  const role = n.role || 'hors';
  const turn = historique[courant];
  const edges = (modeGraphe === 'complet' ? (ontologyCache?.edges || []) : (turn?.v3?.graph?.edges || []));

  const propsHtml = (n.props || []).length
    ? `<h4>Propriétés métier typées</h4><dl class="kv">${n.props.map(p => {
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
      ${list.slice(0, 10).map(o => {
        const oc = (FAMILIES[o.fam] || FAMILIES.socle).color;
        return `<div class="rel-item"><button type="button" class="puce" style="--c:${oc}" data-noeud="${esc(o.id)}">${esc(o.label)}</button></div>`;
      }).join('')}
    </div>
  `).join('');

  const isIso = String(n.referentiel || '').startsWith('iso-');
  const urlRow = n.source_url && !isIso
    ? `<dt>Lien officiel</dt><dd><a href="${esc(n.source_url)}" target="_blank" rel="noopener">Consulter la source ↗</a></dd>`
    : '';

  return `
    <button type="button" class="icone-btn fermer" aria-label="Fermer la fiche">&times;</button>
    <div class="fam-tag" style="--c:${f.color}">${svgForme(f.forme, f.color, 12)} ${esc(f.label)} · ${esc(f.hint)}</div>
    <h3>${esc(n.full_label || n.label)}</h3>
    <p class="desc">${esc(n.desc || 'Concept structurant de l’ontologie Cartographe.')}</p>
    <div id="fiche-summary-slot">
      ${!n.id.startsWith('concept:') ? `<button type="button" class="lien-btn" data-summarize-node="${esc(n.id)}">Résumer en français clair (IA locale)</button>` : ''}
    </div>

    <h4>Dans cette réponse</h4>
    <span class="role ${esc(role)}">${esc(LIBELLES_ROLE[role] || role)}</span>
    <dl class="kv">
      ${n.reason ? `<dt>Motif</dt><dd>${esc(n.reason)}</dd>` : ''}
      ${n.score ? `<dt>Score</dt><dd>${esc(n.score)}</dd>` : ''}
      <dt>Confiance</dt><dd>${esc(n.trust_label || 'Source officielle')}</dd>
      <dt>Référentiel</dt><dd>${esc(n.source || 'Ontologie')}${n.source_ref ? ` · ${esc(n.source_ref)}` : ''}</dd>
      ${urlRow}
    </dl>

    ${propsHtml}
    <h4>Relations visibles</h4>
    ${relsHtml || '<div class="sous">Aucune relation directe affichée.</div>'}
  `;
}

function selectionnerNoeud(id, centrer = true) {
  const fiche = $('#fiche');
  const html = renderFiche(id);
  if (!html) return;
  fiche.innerHTML = html;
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
    if (centrer) cy.animate({ center: { eles: n }, duration: 240 });
  });
}

function fermerFiche() {
  $('#fiche').hidden = true;
  if (cy) {
    cy.elements().unselect();
    cy.edges().removeClass('hl');
    requestAnimationFrame(() => cy.resize());
  }
}

$('#fiche').addEventListener('click', async e => {
  if (e.target.closest('.fermer')) { fermerFiche(); return; }
  const p = e.target.closest('[data-noeud]');
  if (p) { selectionnerNoeud(p.dataset.noeud, true); return; }
  const sumBtn = e.target.closest('[data-summarize-node]');
  if (sumBtn) {
    const nid = sumBtn.dataset.summarizeNode;
    const n = findNodeData(nid);
    const slot = $('#fiche-summary-slot');
    slot.innerHTML = '<div class="summary-box typing">Reformulation locale en cours</div>';
    try {
      const r = await fetch(`${API_BASE}/summarize-node`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          node_id: nid,
          title: n?.full_label || n?.label || nid,
          referentiel: n?.referentiel || '',
          source_ref: n?.source_ref || '',
          excerpt: n?.desc || '',
        }),
      });
      const d = await r.json();
      slot.innerHTML = `<div class="summary-box">${esc(d.summary || n?.desc || '')}</div>`;
    } catch {
      slot.innerHTML = `<div class="summary-box">${esc(n?.desc || 'Indisponible.')}</div>`;
    }
  }
});

document.querySelectorAll('.seg-btn').forEach(b => b.addEventListener('click', () => {
  document.querySelectorAll('.seg-btn').forEach(x => x.classList.toggle('active', x === b));
  modeGraphe = b.dataset.mode;
  dessinerGraphe();
}));

/* ---------------- Vue 2 : Traitement (5 colonnes + courbes Bézier SVG) ---------------- */
let currentLinks = [];

function majHistorique() {
  $('#historique').innerHTML = historique
    .map((t, i) => `<option value="${i}"${i === courant ? ' selected' : ''}>#${i + 1} · ${esc(t.question.slice(0, 95))}</option>`)
    .join('');
}
$('#historique').addEventListener('change', e => {
  courant = +e.target.value;
  dessinerSchema();
});

function renderTraitementCard(card) {
  const f = FAMILIES[card.fam] || FAMILIES.socle;
  const cls = card.status === 'elimine'
    ? 'elimine'
    : card.status === 'intention'
      ? 'intention'
      : card.status === 'final'
        ? 'reponse-finale'
        : 'garde';
  const clickable = card.node_id ? `clickable" data-jump-node="${esc(card.node_id)}` : '';
  const scoreHtml = card.score
    ? `<div class="barre"><i style="width:${Math.min(100, Math.round((card.score / (card.max_score || 1)) * 100))}%"></i></div><div class="score">score ${esc(card.score)}</div>`
    : '';
  const itemsHtml = card.items?.length
    ? `<ul>${card.items.map(it => `<li>${esc(it)}</li>`).join('')}</ul>`
    : '';
  return `
    <div class="carte c-noeud ${cls} ${clickable}" id="${esc(card.id)}" data-k="${esc(card.id)}" style="--c:${f.color}">
      <div><b>${esc(card.title)}</b></div>
      ${card.subtitle ? `<div class="sous">${esc(card.subtitle)}</div>` : ''}
      ${scoreHtml}
      ${card.detail ? `<div class="sous" style="color:var(--ink-2);margin-top:4px">${esc(card.detail)}</div>` : ''}
      ${itemsHtml}
      ${card.reason ? `<div class="raison">${card.status === 'elimine' ? '✕' : '✓'} ${esc(card.reason)}</div>` : ''}
    </div>
  `;
}

function dessinerSchema() {
  const turn = historique[courant];
  if (!turn) {
    $('#schema').innerHTML = '<div class="vide-etat">Posez une question dans le chat pour visualiser son traitement étape par étape.</div>';
    $('#tr-stats').innerHTML = '';
    return;
  }
  majHistorique();
  const tr = turn.v3.traitement;
  const st = tr.stats;
  $('#tr-stats').innerHTML = [
    [st.mots, 'mots'],
    [st.ancres, 'concepts ancrés'],
    [st.regles, 'règles AI Act'],
    [st.exclusions, 'exclusions'],
    [st.noeuds, 'nœuds graphe'],
    [st.referentiels, 'référentiels'],
  ].map(([n, l]) => `<span class="stat"><b>${n}</b>${l}</span>`).join('')
    + (st.vlm ? '<span class="stat"><b>VLM</b>vision RAM</span>' : '');

  currentLinks = tr.links || [];
  $('#schema').innerHTML = '<svg id="liens" class="liens"></svg>' + tr.columns.map(col => `
    <div class="col">
      <div class="col-head">
        <div class="col-num">${esc(col.num)}</div>
        <div class="col-titre">${esc(col.titre)}</div>
        <div class="col-desc">${esc(col.desc)}</div>
      </div>
      ${col.cards.map(renderTraitementCard).join('') || '<div class="vide-etat">Aucun élément.</div>'}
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

window.addEventListener('resize', () => {
  if (!$('#vue-traitement').hidden) tracerLiens();
});

$('#schema').addEventListener('mouseover', e => {
  const carte = e.target.closest('[data-k]');
  const schema = $('#schema');
  schema.querySelectorAll('.hl').forEach(x => x.classList.remove('hl'));
  if (!carte) { schema.classList.remove('focus'); return; }
  const k = carte.dataset.k;
  schema.classList.add('focus');
  carte.classList.add('hl');
  // Surligner récursivement amont & aval sur 2 niveaux pour montrer tout le chemin
  const visited = new Set([k]);
  for (let pass = 0; pass < 3; pass++) {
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

/* ---------------- Exports (PDF imprimable & JSON) ---------------- */
function exportPdf(index) {
  const turn = historique[index];
  if (!turn) return;
  const a = turn.analysis;
  const rr = a.reasoning_report || {};
  const rules = rr.applicable_rules || [];
  const actions = rr.recommended_actions || [];
  const excluded = rr.excluded_reasons || [];
  const w = window.open('', '_blank', 'width=920,height=780');
  if (!w) return;
  w.document.write(`<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Dossier Cartographe</title>
    <style>
      body{font-family:-apple-system,system-ui,sans-serif;color:#111;max-width:820px;margin:28px auto;padding:0 20px;line-height:1.55;font-size:13.5px}
      h1{font-size:20px;border-bottom:2px solid #046201;padding-bottom:6px}
      h2{font-size:15px;color:#046201;margin-top:20px}
      .note{font-size:11.5px;color:#555;background:#f4f4f0;padding:8px 12px;border-radius:6px}
      li{margin-bottom:6px}
    </style></head><body>
    <h1>Cartographe v3 — Dossier d'analyse IA × Cyber</h1>
    <div class="note"><strong>Aide à l'analyse, pas un avis juridique (R7).</strong> Généré localement depuis les référentiels officiels chargés.</div>
    <h2>Situation analysée</h2><p>${esc(turn.question)}</p>
    <h2>Synthèse</h2>${renderSafeMarkdown(turn.synthesisMd || a.summary)}
    ${actions.length ? `<h2>Plan d'action priorisé</h2><ul>${actions.map(x => `<li><strong>[${esc(x.priority)} · ${esc(x.owner)}]</strong> ${esc(x.title_fr)} — ${esc(x.rationale_fr)}</li>`).join('')}</ul>` : ''}
    ${rules.length ? `<h2>Repères réglementaires AI Act</h2><ul>${rules.map(r => `<li><strong>${esc(r.article_ref)} — ${esc(r.title_fr)}</strong> (${esc(r.effective_date || '')}) : ${esc(r.gap_note)}</li>`).join('')}</ul>` : ''}
    ${excluded.length ? `<h2>Exclusions logiques tracées</h2><ul>${excluded.map(ex => `<li>${esc(ex)}</li>`).join('')}</ul>` : ''}
    <script>window.print();</script></body></html>`);
  w.document.close();
}

function exportJson(index) {
  const turn = historique[index];
  if (!turn) return;
  const blob = new Blob([JSON.stringify({ analysis: turn.analysis, v3: turn.v3 }, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `cartographe_analyse_${index + 1}.json`;
  a.click();
  URL.revokeObjectURL(a.href);
}

/* ---------------- Onglets & Événements globaux ---------------- */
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
  chatHistoryForLlm = [];
  courant = -1;
  attachedDoc = null;
  attachedPill.hidden = true;
  btnNewChat.hidden = true;
  showError('');
  fermerArtefact();
  changerVue('chat');
  messagesEl.innerHTML = `
    <div class="accueil" id="accueil">
      <h1>Interroger l'ontologie IA × Cyber</h1>
      <p>Décrivez votre architecture ou joignez un schéma (.png, .pdf, .pptx) : le moteur déterministe croise <strong>4 802 nœuds officiels</strong>, génère le graphe ontologique à droite et trace chaque étape dans <strong>Traitement</strong>.</p>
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
  if (focusBtn) {
    const tIdx = +(focusBtn.dataset.openTurn ?? courant);
    ouvrirArtefact(tIdx, focusBtn.dataset.focusNode || null);
    return;
  }
  const pdfBtn = e.target.closest('[data-export-pdf]');
  if (pdfBtn) { exportPdf(+pdfBtn.dataset.exportPdf); return; }
  const jsonBtn = e.target.closest('[data-export-json]');
  if (jsonBtn) { exportJson(+jsonBtn.dataset.exportJson); }
});

$('#suggestions').innerHTML = SUGGESTIONS
  .map((q, i) => `<button type="button" class="sugg" data-sugg="${i}" title="${esc(q.texte)}">${esc(q.titre)}</button>`)
  .join('');
$('#suggestions').addEventListener('click', e => {
  const b = e.target.closest('[data-sugg]');
  if (!b) return;
  const q = SUGGESTIONS[+b.dataset.sugg];
  saisieEl.value = '';
  ajusterSaisie();
  soumettre(q.texte);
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

/* ---------------- Initialisation ---------------- */
renderLegend();
ajusterSaisie();
checkHealth();
saisieEl.focus();
