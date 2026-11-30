// web/app.js — Cartographe UI principal
// Modules ES, sans bundler, Cytoscape.js vendoré

import { initGraph, updateGraph, showOntologyView, showDetailView, highlightPath } from './graph.js';

const API_BASE = '/v1';

// ===== ÉTAT GLOBAL =====
let currentAnalysis = null;
let currentGraphData = null;

// ===== DOM ELEMENTS =====
const inputText = document.getElementById('input-text');
const charCount = document.getElementById('char-count');
const btnAnalyze = document.getElementById('btn-analyze');
const inputError = document.getElementById('input-error');
const resultsSection = document.getElementById('results');
const coverageBanner = document.getElementById('coverage-banner');
const covExact = document.getElementById('cov-exact');
const covApprox = document.getElementById('cov-approx');
const covUncovered = document.getElementById('cov-uncovered');
const directionsEl = document.getElementById('directions');
const roleEl = document.getElementById('role');
const warningsEl = document.getElementById('warnings');
const referentielContent = document.getElementById('referentiel-content');
const questionsSection = document.getElementById('questions-section');
const questionsList = document.getElementById('questions-list');
const tabBtns = document.querySelectorAll('.tab-btn');
const tabPanels = document.querySelectorAll('.tab-panel');
const itemModal = document.getElementById('item-modal');
const modalClose = itemModal.querySelector('.modal-close');
const maxNodesInput = document.getElementById('max-nodes');
const maxNodesVal = document.getElementById('max-nodes-val');
const familyFilters = document.querySelectorAll('.family-filter');
const viewBtns = {
    ontology: document.getElementById('btn-ontology-view'),
    detail: document.getElementById('btn-detail-view'),
};

// ===== INIT =====
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    loadExamples();
    checkAPIHealth();
});

function setupEventListeners() {
    // Input
    inputText.addEventListener('input', updateCharCount);
    btnAnalyze.addEventListener('click', runAnalysis);

    // Tabs
    tabBtns.forEach(btn => btn.addEventListener('click', () => switchTab(btn.dataset.tab)));

    // Modal
    modalClose.addEventListener('click', () => itemModal.close());
    itemModal.addEventListener('click', e => { if (e.target === itemModal) itemModal.close(); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') itemModal.close(); });

    // Graph controls
    maxNodesInput.addEventListener('input', e => {
        maxNodesVal.textContent = e.target.value;
        if (currentGraphData) updateGraph(currentGraphData, { maxNodes: parseInt(e.target.value) });
    });
    familyFilters.forEach(cb => cb.addEventListener('change', applyFamilyFilters));
    viewBtns.ontology.addEventListener('click', () => switchGraphView('ontology'));
    viewBtns.detail.addEventListener('click', () => switchGraphView('detail'));

    // Examples
    document.querySelectorAll('.example-btn').forEach(btn => {
        btn.addEventListener('click', () => loadExample(btn.dataset.example));
    });
}

function updateCharCount() {
    const len = inputText.value.length;
    charCount.textContent = len;
    btnAnalyze.disabled = len === 0 || len > 8000;
    inputError.hidden = true;
}

async function checkAPIHealth() {
    try {
        const resp = await fetch(`${API_BASE}/health`);
        if (!resp.ok) throw new Error('API unavailable');
    } catch {
        console.warn('API health check failed');
    }
}

// ===== EXEMPLES =====
const EXAMPLES = {
    question: "Quelles sont les obligations du fournisseur d'un système d'IA à haut risque selon l'AI Act ?",
    architecture: `Notre système : un chatbot RAG (LLM Llama-3-70B + index vectoriel FAISS) exposé via API REST.
    Données : contrats juridiques internes (C3), entrées utilisateur non fiables.
    Flux : utilisateur → API → récupération top-5 → LLM → réponse.
    Humain valide les réponses avant envoi client. Déployeur = notre DSI.`,
    precise: "Agent IA qui lit emails entrants, interroge index vectoriel de contrats, appelle API ERP en écriture via serveur MCP, humain valide paiements > 10k€. Quels risques et mesures ?",
    defense: "Un LLM trie les alertes de notre SOC : il reçoit logs SIEM, enrichit avec CTI, propose triage. Quelle qualification AI Act et quelles mesures de robustesse ?",
};

function loadExamples() {
    // Already in HTML, just for reference
}

function loadExample(key) {
    const text = EXAMPLES[key];
    if (text) {
        inputText.value = text;
        updateCharCount();
        inputText.focus();
    }
}

// ===== ANALYSE =====
async function runAnalysis() {
    const text = inputText.value.trim();
    if (!text) return;

    btnAnalyze.disabled = true;
    btnAnalyze.querySelector('.btn-text').textContent = 'Analyse...';
    btnAnalyze.querySelector('.btn-loader').hidden = false;
    inputError.hidden = true;
    resultsSection.hidden = true;

    try {
        const resp = await fetch(`${API_BASE}/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                text,
                options: {
                    depth: parseInt(document.getElementById('opt-depth').value),
                    as_of: document.getElementById('opt-asof').value || undefined,
                    include_unreviewed: document.getElementById('opt-unreviewed').checked,
                    language: 'fr',
                }
            })
        });

        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.detail || 'Erreur analyse');
        }

        currentAnalysis = await resp.json();
        displayResults(currentAnalysis);

    } catch (err) {
        inputError.textContent = err.message;
        inputError.hidden = false;
    } finally {
        btnAnalyze.disabled = false;
        btnAnalyze.querySelector('.btn-text').textContent = 'Analyser';
        btnAnalyze.querySelector('.btn-loader').hidden = true;
    }
}

function displayResults(analysis) {
    currentAnalysis = analysis;
    resultsSection.hidden = false;

    // Coverage banner
    covExact.textContent = analysis.coverage.exact;
    covApprox.textContent = analysis.coverage.approx;
    covUncovered.textContent = analysis.coverage.non_couvert;

    directionsEl.textContent = '';
    roleEl.textContent = '';
    warningsEl.textContent = '';
    warningsEl.hidden = true;

    const dirParts = [];
    if (analysis.situation?.directions?.length) {
        dirParts.push(`Directions: ${analysis.situation.directions.join(', ')}`);
    }
    if (analysis.coverage.concepts_non_couverts?.length) {
        const top = analysis.coverage.concepts_non_couverts
            .slice(0, 3)
            .map(c => c.term || c.concept_le_plus_proche)
            .filter(Boolean)
            .join(', ');
        if (top) dirParts.push(`Non couverts: ${top}`);
    }
    directionsEl.textContent = dirParts.join(' | ');

    const detectedRole = analysis.situation?.contexte?.role_detecte || analysis.situation?.contexte?.rôle_indice;
    if (detectedRole) {
        roleEl.textContent = `Rôle supposé: ${detectedRole}`;
    }
    if (analysis.warnings?.length) {
        warningsEl.textContent = `⚠️ ${analysis.warnings.join('; ')}`;
        warningsEl.hidden = false;
    }

    // Par référentiel
    renderReferentiel(analysis.par_referentiel);

    // Graphe
    currentGraphData = analysis.graph;
    initGraph('cy-graph', analysis.graph);
    renderLegend(analysis.graph.family_view);

    // Raisonnement
    document.getElementById('reasoning-situation').textContent = JSON.stringify(analysis.situation, null, 2);
    renderAnchors(analysis.situation?.entities || []);
    document.getElementById('reasoning-trace').textContent = JSON.stringify(analysis.trace, null, 2);

    // Questions
    if (analysis.questions?.length) {
        questionsSection.hidden = false;
        questionsList.innerHTML = analysis.questions.map(q => `<li>${q}</li>`).join('');
    } else {
        questionsSection.hidden = true;
    }

    // Summary
    console.log('Summary:', analysis.summary);
}

function renderReferentiel(parReferentiel) {
    referentielContent.innerHTML = '';

    for (const ref of parReferentiel) {
        const block = document.createElement('div');
        block.className = 'referentiel-block';

        let listsHtml = '';
        const lists = [
            { key: 'obligations_exigences', label: 'Obligations et exigences', class: 'obligations' },
            { key: 'recommandations_methodes', label: 'Recommandations et méthodes', class: 'recommandations' },
            { key: 'risques_techniques_attaque', label: 'Risques et techniques d\'attaque', class: 'risques' },
            { key: 'vulnerabilites', label: 'Vulnérabilités', class: 'vulnerabilites' },
            { key: 'dommages', label: 'Dommages', class: 'dommages' },
            { key: 'objectifs_controle', label: 'Objectifs de contrôle', class: 'objectifs' },
            { key: 'mesures', label: 'Mesures', class: 'mesures' },
            { key: 'sanctions_echeances', label: 'Sanctions et échéances', class: 'sanctions' },
        ];

        for (const list of lists) {
            const items = ref[list.key] || [];
            if (!items.length) continue;

            listsHtml += `
                <div class="referentiel-list ${list.class}">
                    <h4>${list.label} (${items.length})</h4>
                    ${items.map(item => renderItemRow(item, ref.referentiel)).join('')}
                </div>
            `;
        }

        if (!listsHtml) {
            listsHtml = '<div class="referentiel-list"><p style="color:var(--color-text-muted);font-size:0.875rem;">Aucun élément pour ce référentiel</p></div>';
        }

        block.innerHTML = `
            <div class="referentiel-header">
                <span>${ref.referentiel}</span>
                <span class="referentiel-version">v${ref.version}</span>
            </div>
            <div class="referentiel-lists">${listsHtml}</div>
        `;
        referentielContent.appendChild(block);
    }
}

function renderItemRow(item, referentielName) {
    const badges = [];
    if (item.badges.force) badges.push(`<span class="badge badge-${item.badges.force.toLowerCase().replace(' ', '-')}">${item.badges.force}</span>`);
    if (item.badges.review_status) badges.push(`<span class="badge badge-${item.badges.review_status}">${item.badges.review_status}</span>`);
    if (item.badges.version) badges.push(`<span class="badge badge-info">v${item.badges.version}</span>`);

    return `
        <div class="item-row" tabindex="0" role="button" data-item='${JSON.stringify(item).replace(/'/g, "&apos;")}' data-referentiel="${referentielName}">
            <div class="item-main">
                <div class="item-title">${escapeHtml(item.title)}</div>
                <div class="item-relevance">${escapeHtml(item.relevance_phrase)}</div>
                <div class="item-badges">${badges.join('')}</div>
            </div>
            <button class="btn-pourquoi" aria-label="Voir le chemin dans le graphe">Pourquoi ?</button>
        </div>
    `;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Event delegation pour item-row
referentielContent.addEventListener('click', e => {
    const row = e.target.closest('.item-row');
    if (row && !e.target.classList.contains('btn-pourquoi')) {
        openModal(JSON.parse(row.dataset.item.replace(/&apos;/g, "'")), row.dataset.referentiel);
    }
    if (e.target.classList.contains('btn-pourquoi')) {
        e.stopPropagation();
        const row = e.target.closest('.item-row');
        if (row) {
            const item = JSON.parse(row.dataset.item.replace(/&apos;/g, "'"));
            showPourquoi(item.pourquoi || []);
        }
    }
});

referentielContent.addEventListener('keydown', e => {
    if (e.key === 'Enter' || e.key === ' ') {
        const row = e.target.closest('.item-row');
        if (row) {
            e.preventDefault();
            openModal(JSON.parse(row.dataset.item.replace(/&apos;/g, "'")), row.dataset.referentiel);
        }
    }
});

function openModal(item, referentiel) {
    document.getElementById('modal-title').textContent = item.title;
    document.getElementById('modal-badges').innerHTML = `
        <span class="badge badge-info">${referentiel}</span>
        ${item.badges.force ? `<span class="badge badge-${item.badges.force.toLowerCase().replace(' ', '-')}">${item.badges.force}</span>` : ''}
        ${item.badges.review_status ? `<span class="badge badge-${item.badges.review_status}">${item.badges.review_status}</span>` : ''}
    `;
    document.getElementById('modal-relevance').textContent = item.relevance_phrase;
    document.getElementById('modal-excerpt').textContent = item.source_excerpt || 'Non disponible (licence restrictive ou non chargé)';
    document.getElementById('modal-ref').textContent = `Réf: ${item.source_ref || '—'}`;
    document.getElementById('modal-version').textContent = `Version: ${item.badges.version || '—'}`;
    document.getElementById('modal-date').textContent = `Récupéré: ${item.retrieved_at || '—'}`;
    const urlLink = document.getElementById('modal-url');
    if (item.source_url) {
        urlLink.href = item.source_url;
        urlLink.hidden = false;
    } else {
        urlLink.hidden = true;
    }
    document.getElementById('modal-status').textContent = `Statut de revue: ${item.review_status || '—'}`;

    const pourquoiList = document.getElementById('modal-pourquoi');
    if (item.pourquoi?.length) {
        pourquoiList.innerHTML = item.pourquoi.map(p => `<li>${escapeHtml(p)}</li>`).join('');
        pourquoiList.hidden = false;
    } else {
        pourquoiList.innerHTML = '';
        pourquoiList.hidden = true;
    }

    itemModal.showModal();
}

function showPourquoi(chemin) {
    // Highlight path in graph
    if (chemin.length) highlightPath(chemin);
    // Could also open modal with just the path
}

// ===== GRAPH VIEW SWITCH =====
function switchGraphView(view) {
    viewBtns.ontology.classList.toggle('active', view === 'ontology');
    viewBtns.detail.classList.toggle('active', view === 'detail');
    if (view === 'ontology') showOntologyView(currentGraphData);
    else showDetailView(currentGraphData);
}

function applyFamilyFilters() {
    const activeFamilies = Array.from(familyFilters).filter(cb => cb.checked).map(cb => cb.value);
    if (currentGraphData) {
        updateGraph(currentGraphData, { families: activeFamilies });
    }
}

// ===== TABS =====
let sourcesLoaded = false;
let glossaryLoaded = false;

function switchTab(tabName) {
    tabBtns.forEach(btn => {
        const isActive = btn.dataset.tab === tabName;
        btn.classList.toggle('active', isActive);
        btn.setAttribute('aria-selected', isActive);
    });
    tabPanels.forEach(panel => {
        const isActive = panel.id === `panel-${tabName}`;
        panel.classList.toggle('active', isActive);
        panel.hidden = !isActive;
    });
    if (tabName === 'sources' && !sourcesLoaded) loadSourcesTab();
    if (tabName === 'glossary' && !glossaryLoaded) loadGlossaryTab();
}

async function loadSourcesTab() {
    const el = document.getElementById('sources-table');
    if (!el) return;
    try {
        const r = await fetch(`${API_BASE}/sources`);
        const rows = await r.json();
        el.innerHTML = `<table style="width:100%;border-collapse:collapse;font-size:0.85rem;">
            <thead><tr><th>Source</th><th>Version</th><th>Statut</th><th>Chargé</th><th>Attendu</th><th>Raison</th></tr></thead>
            <tbody>${rows.map(s => `<tr>
                <td><strong>${escapeHtml(s.source_id)}</strong></td>
                <td>${escapeHtml(s.version)}</td>
                <td>${escapeHtml(s.status)}</td>
                <td>${s.loaded_count}</td>
                <td>${escapeHtml(s.expected_count)}</td>
                <td>${escapeHtml(s.reason || '')}</td>
            </tr>`).join('')}</tbody>
        </table>`;
        sourcesLoaded = true;
    } catch {
        el.textContent = 'Erreur lors du chargement des sources.';
    }
}

async function loadGlossaryTab() {
    const el = document.getElementById('glossary-list');
    if (!el) return;
    try {
        const r = await fetch(`${API_BASE}/glossary`);
        const items = await r.json();
        el.innerHTML = items.map(g => `<div style="margin-bottom:0.75rem;padding-bottom:0.5rem;border-bottom:1px solid #334155;">
            <strong>${escapeHtml(g.label_fr)}</strong> ${g.label_en ? `<em>(${escapeHtml(g.label_en)})</em>` : ''}
            <code style="font-size:0.75rem;">${escapeHtml(g.id)}</code>
            <div>${escapeHtml(g.definition || '')}</div>
            ${g.rationale ? `<small style="color:#94a3b8;">Motif : ${escapeHtml(g.rationale)}</small>` : ''}
        </div>`).join('');
        glossaryLoaded = true;
    } catch {
        el.textContent = 'Erreur lors du chargement du glossaire.';
    }
}

// ===== LEGEND =====
function renderLegend(familyView) {
    const legend = document.getElementById('graph-legend');
    const colors = {
        Element: '#8b5cf6', Acteur: '#ec4899', SystemeIA: '#06b6d4',
        VoletAttaque: '#ef4444', VoletDefense: '#22c55e', Pilotage: '#f59e0b'
    };
    legend.innerHTML = familyView
        .filter(f => f.count > 0)
        .map(f => `
            <span class="legend-item">
                <span class="legend-color" style="background:${colors[f.family] || '#666'}"></span>
                ${f.family} (${f.count})
            </span>
        `).join('');
}

// ===== ANCHORS =====
function renderAnchors(entities) {
    const container = document.getElementById('reasoning-anchors');
    container.innerHTML = entities.map(e => `
        <div class="anchor-item">
            <span class="anchor-text">${escapeHtml(e.text)}</span>
            <span class="anchor-status ${e.anchor_status}">${e.anchor_status === 'exact' ? '✅ Exact' : e.anchor_status === 'approx' ? '🔍 Approx' : '❌ Non couvert'}</span>
            ${e.concept_label ? `<span style="color:var(--color-text-muted);font-size:0.75rem;">→ ${escapeHtml(e.concept_label)}</span>` : ''}
        </div>
    `).join('');
}