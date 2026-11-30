// web/app.js — Cartographe UI principal
// Modules ES, sans bundler, Cytoscape.js vendoré

import {
    initGraph,
    updateGraph,
    showOntologyView,
    showDetailView,
    highlightPath,
    resizeGraph,
    FAMILY_LABELS,
    REFERENTIEL_COLORS,
    REFERENTIEL_LABELS,
} from './graph.js';

const API_BASE = '/v1';

// ===== ÉTAT GLOBAL =====
let currentAnalysis = null;
let currentGraphData = null;
let itemsById = new Map();
const expandedReferentiels = new Set();
let activeProfileFilter = 'all';
let activeSearchQuery = '';
let diffMode = false;
const GAP_STORAGE_KEY = 'cartographe_gap_v1';
const implementedMeasures = new Set(JSON.parse(localStorage.getItem(GAP_STORAGE_KEY) || '[]'));

function saveGapState() {
    try { localStorage.setItem(GAP_STORAGE_KEY, JSON.stringify(Array.from(implementedMeasures))); } catch {}
}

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
    // Input + raccourci clavier Cmd/Ctrl + Enter (Linear-style)
    inputText.addEventListener('input', updateCharCount);
    inputText.addEventListener('keydown', e => {
        if ((e.metaKey || e.ctrlKey) && e.key === 'Enter' && !btnAnalyze.disabled) {
            e.preventDefault();
            runAnalysis();
        }
    });
    btnAnalyze.addEventListener('click', runAnalysis);

    // Barre de requête compacte (Modifier / Nouvelle analyse / Brand reset)
    const btnEdit = document.getElementById('btn-edit-query');
    const btnNew = document.getElementById('btn-new-query');
    const brandReset = document.getElementById('brand-reset');
    if (btnEdit) {
        btnEdit.addEventListener('click', () => {
            document.getElementById('input-section').hidden = false;
            document.getElementById('active-query-bar').hidden = true;
            inputText.focus();
        });
    }
    const resetToHome = () => {
        document.getElementById('input-section').hidden = false;
        document.getElementById('active-query-bar').hidden = true;
        resultsSection.hidden = true;
        const diffBox = document.getElementById('diff-results');
        if (diffBox) diffBox.hidden = true;
        inputText.focus();
    };
    if (btnNew) btnNew.addEventListener('click', resetToHome);
    if (brandReset) brandReset.addEventListener('click', resetToHome);

    // Tabs & boutons de navigation guidée (Étape suivante / Retour)
    tabBtns.forEach(btn => btn.addEventListener('click', () => switchTab(btn.dataset.tab)));
    document.querySelectorAll('[data-goto-tab]').forEach(btn => {
        btn.addEventListener('click', () => {
            switchTab(btn.dataset.gotoTab);
            resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        });
    });

    // Modal
    modalClose.addEventListener('click', () => itemModal.close());
    itemModal.addEventListener('click', e => { if (e.target === itemModal) itemModal.close(); });
    const resModal = document.getElementById('resource-modal');
    const resClose = document.getElementById('resource-modal-close');
    if (resClose && resModal) {
        resClose.addEventListener('click', () => resModal.close());
        resModal.addEventListener('click', e => { if (e.target === resModal) resModal.close(); });
    }
    const navSources = document.getElementById('nav-sources');
    const navGlossary = document.getElementById('nav-glossary');
    if (navSources) navSources.addEventListener('click', () => openResourceModal('sources'));
    if (navGlossary) navGlossary.addEventListener('click', () => openResourceModal('glossary'));
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape') {
            itemModal.close();
            if (resModal) resModal.close();
        }
    });

    // Graph controls
    maxNodesInput.addEventListener('input', e => {
        maxNodesVal.textContent = e.target.value;
        if (currentGraphData) updateGraph(currentGraphData, { maxNodes: parseInt(e.target.value) });
    });
    familyFilters.forEach(cb => cb.addEventListener('change', applyFamilyFilters));
    viewBtns.ontology.addEventListener('click', () => switchGraphView('ontology'));
    viewBtns.detail.addEventListener('click', () => switchGraphView('detail'));

    // Examples & mode Diff
    document.querySelectorAll('.example-btn[data-example]').forEach(btn => {
        btn.addEventListener('click', () => loadExample(btn.dataset.example));
    });
    const btnDiff = document.getElementById('btn-toggle-diff');
    if (btnDiff) {
        btnDiff.addEventListener('click', () => {
            diffMode = !diffMode;
            btnDiff.classList.toggle('active', diffMode);
            const wrap = document.getElementById('diff-after-wrap');
            if (wrap) wrap.hidden = !diffMode;
            btnAnalyze.querySelector('.btn-text').textContent = diffMode ? 'Comparer (Diff)' : 'Analyser';
            if (diffMode && !inputText.value.trim()) {
                inputText.value = 'Chatbot RAG interne en lecture seule basé sur un LLM et une base documentaire interne.';
                const afterEl = document.getElementById('input-text-after');
                if (afterEl) afterEl.value = 'Agent IA autonome connecté en écriture à notre ERP via un serveur MCP, avec mémoire persistante et lecture d emails entrants.';
                updateCharCount();
            }
        });
    }

    // Filtres rapides Par référentiel (profil + mot-clé)
    document.querySelectorAll('.profile-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            activeProfileFilter = btn.dataset.profile || 'all';
            document.querySelectorAll('.profile-btn').forEach(b => b.classList.toggle('active', b === btn));
            if (currentAnalysis) renderReferentiel(currentAnalysis.par_referentiel);
        });
    });
    const refSearch = document.getElementById('ref-search');
    if (refSearch) {
        refSearch.addEventListener('input', e => {
            activeSearchQuery = (e.target.value || '').trim().toLowerCase();
            if (currentAnalysis) renderReferentiel(currentAnalysis.par_referentiel);
        });
    }

    // Exports & revue humaine
    const btnMd = document.getElementById('btn-export-md');
    const btnJson = document.getElementById('btn-export-json');
    if (btnMd) btnMd.addEventListener('click', exportMarkdown);
    if (btnJson) btnJson.addEventListener('click', exportJson);
    const btnVal = document.getElementById('btn-validate-item');
    if (btnVal) btnVal.addEventListener('click', validateCurrentModalItem);

    // Interactions graphe ontologique agrégé -> panneau latéral coloré par référentiel
    document.addEventListener('ontologyEdgeSelected', e => renderEdgeDetailPanel(e.detail));
    document.addEventListener('ontologyFamilySelected', e => renderFamilyDetailPanel(e.detail));
    document.addEventListener('detailNodeSelected', e => {
        const item = itemsById.get(e.detail.id);
        if (item) openModal(item.item, item.referentiel);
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

    if (diffMode) {
        await runDiffAnalysis(text);
        return;
    }

    const diffBox = document.getElementById('diff-results');
    if (diffBox) diffBox.hidden = true;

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

    // Replier la zone de saisie dans la barre compacte en haut pour libérer tout l'écran sur la valeur
    const inputSec = document.getElementById('input-section');
    const activeBar = document.getElementById('active-query-bar');
    const preview = document.getElementById('active-query-preview');
    if (inputSec && activeBar && preview) {
        preview.textContent = inputText.value.trim();
        inputSec.hidden = true;
        activeBar.hidden = false;
    }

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

    // Indexer les items par ID pour ouverture rapide depuis le graphe
    itemsById = new Map();
    expandedReferentiels.clear();
    const listKeys = [
        'obligations_exigences', 'recommandations_methodes', 'risques_techniques_attaque',
        'vulnerabilites', 'dommages', 'objectifs_controle', 'mesures', 'sanctions_echeances',
    ];
    for (const ref of analysis.par_referentiel || []) {
        for (const k of listKeys) {
            for (const it of ref[k] || []) {
                itemsById.set(it.id, { item: it, referentiel: ref.referentiel });
            }
        }
    }

    // Synthèse exécutive (lecture en 5 secondes)
    renderExecutiveSummary(analysis.executive_summary);

    // Playbook technique + Gap Analysis (conserve les cases cochées persistées en localStorage)
    renderTechnicalPlaybook(analysis.technical_playbook || []);
    renderDossierPanel();

    // Par référentiel (vue synthétique par défaut)
    renderReferentiel(analysis.par_referentiel);

    // Graphe (Vue Ontologie agrégée par défaut, onglet Graphe actif en premier)
    currentGraphData = analysis.graph;
    viewBtns.ontology.classList.add('active');
    viewBtns.detail.classList.remove('active');
    switchTab('graph');
    initGraph('cy-graph', analysis.graph);
    renderLegend(analysis.graph);
    resetGraphDetailPanel();

    // Raisonnement
    document.getElementById('reasoning-situation').textContent = JSON.stringify(analysis.situation, null, 2);
    renderAnchors(analysis.situation?.entities || []);
    document.getElementById('reasoning-trace').textContent = JSON.stringify(analysis.trace, null, 2);

    // Questions + boutons de précision rapide cliquables en 1 clic
    if (analysis.questions?.length) {
        questionsSection.hidden = false;
        questionsList.innerHTML = analysis.questions.map(q => `<li>${escapeHtml(q)}</li>`).join('');
        renderQuickRefineChips(analysis.situation?.inconnues || []);
    } else {
        questionsSection.hidden = true;
    }

    // Summary
    console.log('Summary:', analysis.summary);
}

function renderExecutiveSummary(exec) {
    const box = document.getElementById('executive-summary');
    if (!box) return;
    if (!exec || (!exec.top_obligations?.length && !exec.top_risks?.length && !exec.top_measures?.length)) {
        box.hidden = true;
        return;
    }

    const renderCol = (title, items) => {
        if (!items || !items.length) return '';
        return `
            <div class="exec-col">
                <h4>${title}</h4>
                ${items.map(it => {
                    const col = REFERENTIEL_COLORS[it.referentiel] || '#475569';
                    const lbl = REFERENTIEL_LABELS[it.referentiel] || it.referentiel;
                    const shortT = (it.title || '').length > 68 ? it.title.slice(0, 65) + '…' : it.title;
                    return `<button type="button" class="exec-item" style="border-left-color:${col};" data-exec-id="${escapeHtml(it.id)}">
                        ${escapeHtml(shortT)}
                        <small>${escapeHtml(lbl)} · ${escapeHtml(it.source_ref || '')}</small>
                    </button>`;
                }).join('')}
            </div>
        `;
    };

    const brief = exec.llm_brief;
    const refCount = currentAnalysis?.par_referentiel?.length || 0;
    const briefBlock = brief ? `
        ${brief.en_bref ? `<p class="brief-lead">${escapeHtml(brief.en_bref)}</p>` : ''}
        <div class="brief-pillars">
            ${brief.gouvernance ? `<div class="brief-pillar"><div class="brief-pillar-label">Gouvernance & Conformité</div><p>${escapeHtml(brief.gouvernance)}</p></div>` : ''}
            ${brief.risques ? `<div class="brief-pillar"><div class="brief-pillar-label">Risques majeurs</div><p>${escapeHtml(brief.risques)}</p></div>` : ''}
            ${brief.mesures ? `<div class="brief-pillar"><div class="brief-pillar-label">Priorités d'action</div><p>${escapeHtml(brief.mesures)}</p></div>` : ''}
        </div>
    ` : `<p class="brief-lead">${escapeHtml(currentAnalysis?.summary || '')}</p>`;

    box.innerHTML = `
        <div class="brief-top">
            <span class="brief-kicker">L'essentiel à retenir</span>
            <span class="brief-source-note">${brief ? 'Synthèse LLM local ancrée sur le graphe · ' : ''}${refCount} référentiel${refCount > 1 ? 's' : ''} concerné${refCount > 1 ? 's' : ''}</span>
        </div>
        ${briefBlock}
        <div class="brief-facts">
            <span>Rôle : <strong>${escapeHtml(exec.role || 'Non précisé')}</strong></span>
            <span>Qualification : <strong>${escapeHtml(exec.qualification_hint || '—')}</strong></span>
            ${exec.llm_used ? '<span>Moteur : <strong>qwen2.5:7b (local)</strong></span>' : ''}
        </div>
        <details class="brief-details-toggle">
            <summary>Afficher les principaux éléments détectés (${(exec.top_obligations?.length || 0) + (exec.top_risks?.length || 0) + (exec.top_measures?.length || 0) + (exec.top_sanctions?.length || 0)})</summary>
            <div class="exec-grid">
                ${renderCol('Obligations', exec.top_obligations)}
                ${renderCol('Risques & attaques', exec.top_risks)}
                ${renderCol('Mesures prioritaires', exec.top_measures)}
                ${renderCol('Sanctions & jalons', exec.top_sanctions)}
            </div>
        </details>
    `;
    box.hidden = false;

    box.querySelectorAll('[data-exec-id]').forEach(btn => {
        btn.addEventListener('click', () => {
            const found = itemsById.get(btn.dataset.execId);
            if (found) openModal(found.item, found.referentiel);
        });
    });
}

function renderReferentiel(parReferentiel) {
    referentielContent.innerHTML = '';
    if (!parReferentiel || !parReferentiel.length) {
        referentielContent.innerHTML = '<div class="reasoning-section"><p>Aucun référentiel projeté pour cette saisie.</p></div>';
        return;
    }

    const lists = [
        { key: 'obligations_exigences', label: 'Obligations & exigences', class: 'obligations' },
        { key: 'recommandations_methodes', label: 'Recommandations & méthodes', class: 'recommandations' },
        { key: 'risques_techniques_attaque', label: 'Risques & techniques d\'attaque', class: 'risques' },
        { key: 'vulnerabilites', label: 'Vulnérabilités', class: 'vulnerabilites' },
        { key: 'dommages', label: 'Dommages', class: 'dommages' },
        { key: 'objectifs_controle', label: 'Objectifs de contrôle', class: 'objectifs' },
        { key: 'mesures', label: 'Mesures', class: 'mesures' },
        { key: 'sanctions_echeances', label: 'Sanctions & échéances', class: 'sanctions' },
    ];

    const profileBuckets = {
        all: null,
        legal: new Set(['obligations_exigences', 'sanctions_echeances']),
        attack: new Set(['risques_techniques_attaque', 'vulnerabilites', 'dommages']),
        defense: new Set(['objectifs_controle', 'mesures', 'recommandations_methodes']),
    };
    const allowedKeys = profileBuckets[activeProfileFilter] || null;

    for (const ref of parReferentiel) {
        const refColor = REFERENTIEL_COLORS[ref.referentiel] || '#475569';
        const refLabel = REFERENTIEL_LABELS[ref.referentiel] || ref.referentiel;
        const isExpanded = expandedReferentiels.has(ref.referentiel);
        const refMatchesSearch = !activeSearchQuery || refLabel.toLowerCase().includes(activeSearchQuery) || ref.referentiel.toLowerCase().includes(activeSearchQuery);

        let totalCount = 0;
        let bodyHtml = '';

        for (const list of lists) {
            if (allowedKeys && !allowedKeys.has(list.key)) continue;
            let items = ref[list.key] || [];
            if (activeSearchQuery && !refMatchesSearch) {
                items = items.filter(it =>
                    (it.title || '').toLowerCase().includes(activeSearchQuery) ||
                    (it.short_summary || '').toLowerCase().includes(activeSearchQuery) ||
                    (it.source_ref || '').toLowerCase().includes(activeSearchQuery)
                );
            }
            if (!items.length) continue;
            totalCount += items.length;

            if (isExpanded) {
                bodyHtml += `
                    <div class="referentiel-list ${list.class}">
                        <h4>${list.label} (${items.length})</h4>
                        ${items.map(item => renderItemRow(item, ref.referentiel)).join('')}
                    </div>
                `;
            } else {
                // Vue synthétique lisible au premier coup d'œil : Référentiel : A · B · C
                bodyHtml += `
                    <div class="compact-group">
                        <div class="compact-group-title">${list.label} (${items.length})</div>
                        <div class="compact-chips">
                            ${items.map(item => renderCompactChip(item, ref.referentiel, refColor)).join('')}
                        </div>
                    </div>
                `;
            }
        }

        if (totalCount === 0) continue;

        const block = document.createElement('div');
        block.className = 'referentiel-block';

        block.innerHTML = `
            <div class="referentiel-header" style="border-left: 4px solid ${refColor};">
                <div class="ref-header-left">
                    <span class="ref-color-dot" style="background:${refColor};"></span>
                    <strong>${escapeHtml(refLabel)}</strong>
                    <span class="referentiel-version">v${escapeHtml(ref.version)} · ${totalCount} élément${totalCount > 1 ? 's' : ''}</span>
                </div>
                <button type="button" class="ref-toggle-btn" data-ref="${escapeHtml(ref.referentiel)}">
                    ${isExpanded ? 'Vue synthétique' : 'Déplier tout'}
                </button>
            </div>
            <div class="referentiel-lists" style="padding: 0.75rem 1rem;">${bodyHtml}</div>
        `;
        referentielContent.appendChild(block);
    }

    if (!referentielContent.children.length) {
        referentielContent.innerHTML = '<div class="reasoning-section"><p>Aucun élément ne correspond à ce filtre.</p></div>';
    }
}

function renderQuickRefineChips(inconnues) {
    const bar = document.getElementById('quick-refine-bar');
    if (!bar) return;
    const chips = [];
    if (inconnues.includes('role_acteur')) {
        chips.push({ label: '+ Je suis Fournisseur', append: ' Nous sommes fournisseur du système.' });
        chips.push({ label: '+ Je suis Déployeur', append: ' Nous sommes déployeur en interne.' });
    }
    if (inconnues.includes('secteur_finalite')) {
        chips.push({ label: '+ RH / Recrutement', append: ' Finalité : recrutement RH (haut risque).' });
        chips.push({ label: '+ Santé / Finance', append: ' Secteur : santé et finance.' });
        chips.push({ label: '+ Usage interne général', append: ' Usage interne général.' });
    }
    if (inconnues.includes('juridiction')) {
        chips.push({ label: '+ Marché UE', append: ' Mise en service dans l\'Union européenne.' });
    }
    bar.innerHTML = chips.map((c, i) => `<button type="button" class="refine-chip" data-idx="${i}">${escapeHtml(c.label)}</button>`).join('');
    bar.querySelectorAll('.refine-chip').forEach(btn => {
        btn.addEventListener('click', () => {
            const c = chips[parseInt(btn.dataset.idx, 10)];
            if (c) {
                inputText.value = (inputText.value.trim() + c.append).slice(0, 8000);
                updateCharCount();
                runAnalysis();
            }
        });
    });
}

function renderCompactChip(item, referentielName, refColor) {
    const shortLine = item.short_summary && item.short_summary !== item.title ? item.short_summary : '';
    const shortTitle = item.title.length > 62 ? item.title.slice(0, 59) + '…' : item.title;
    return `
        <button type="button" class="compact-chip item-row"
            style="border-left-color:${refColor};"
            data-item='${JSON.stringify(item).replace(/'/g, "&apos;")}'
            data-referentiel="${escapeHtml(referentielName)}"
            title="Cliquer pour voir l'extrait source complet et le chemin Pourquoi ?">
            <span class="compact-chip-title">${escapeHtml(shortTitle)}</span>
            ${shortLine ? `<span class="compact-chip-sub">${escapeHtml(shortLine)}</span>` : ''}
        </button>
    `;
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

// Event delegation pour item-row et bouton Déplier/Synthèse
referentielContent.addEventListener('click', e => {
    const toggleBtn = e.target.closest('.ref-toggle-btn');
    if (toggleBtn) {
        const refId = toggleBtn.dataset.ref;
        if (expandedReferentiels.has(refId)) expandedReferentiels.delete(refId);
        else expandedReferentiels.add(refId);
        if (currentAnalysis) renderReferentiel(currentAnalysis.par_referentiel);
        return;
    }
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

let currentModalItemId = null;

function openModal(item, referentiel) {
    currentModalItemId = item.id;
    const revFb = document.getElementById('review-feedback');
    if (revFb) revFb.textContent = '';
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
    if (tabName === 'graph') setTimeout(() => resizeGraph(), 50);
    if (tabName === 'dossier') renderDossierPanel();
    if (tabName === 'sources' && !sourcesLoaded) loadSourcesTab();
    if (tabName === 'glossary' && !glossaryLoaded) loadGlossaryTab();
}

async function openResourceModal(kind) {
    const modal = document.getElementById('resource-modal');
    const title = document.getElementById('resource-modal-title');
    const body = document.getElementById('resource-modal-body');
    if (!modal || !title || !body) return;

    title.textContent = kind === 'sources' ? 'Sources & couverture' : 'Glossaire canonique';
    body.textContent = 'Chargement…';
    modal.showModal();

    try {
        if (kind === 'sources') {
            const r = await fetch(`${API_BASE}/sources`);
            const rows = await r.json();
            body.innerHTML = `<table class="resource-table">
                <thead><tr><th>Source</th><th>Version</th><th>Statut</th><th>Chargé</th><th>Attendu</th></tr></thead>
                <tbody>${rows.map(s => `<tr>
                    <td><strong>${escapeHtml(REFERENTIEL_LABELS[s.source_id] || s.source_id)}</strong><br><small style="color:#64748b;">${escapeHtml(s.source_id)}</small></td>
                    <td>${escapeHtml(s.version)}</td>
                    <td><span class="badge ${s.status === 'loaded' ? 'badge-validated' : 'badge-unreviewed'}">${escapeHtml(s.status)}</span></td>
                    <td><strong>${s.loaded_count}</strong></td>
                    <td style="color:#94a3b8;">${escapeHtml(s.expected_count)}</td>
                </tr>`).join('')}</tbody>
            </table>`;
        } else {
            const r = await fetch(`${API_BASE}/glossary`);
            const items = await r.json();
            body.innerHTML = items.map(g => `<div style="margin-bottom:0.75rem;padding-bottom:0.65rem;border-bottom:1px solid rgba(148,163,184,0.16);">
                <strong>${escapeHtml(g.label_fr)}</strong> ${g.label_en ? `<em style="color:#94a3b8;">(${escapeHtml(g.label_en)})</em>` : ''}
                <code style="font-size:0.72rem;color:#38bdf8;margin-left:0.4rem;">${escapeHtml(g.id)}</code>
                <div style="font-size:0.83rem;color:#cbd5e1;margin-top:0.2rem;">${escapeHtml(g.definition || '')}</div>
                ${g.rationale ? `<small style="color:#64748b;">Motif : ${escapeHtml(g.rationale)}</small>` : ''}
            </div>`).join('');
        }
    } catch {
        body.textContent = 'Erreur lors du chargement.';
    }
}

async function loadSourcesTab() {
    await openResourceModal('sources');
}

async function loadGlossaryTab() {
    await openResourceModal('glossary');
}

// ===== PANNEAU DÉTAIL GRAPHE AGRÉGÉ (CODE COULEUR PAR RÉFÉRENTIEL) =====
function resetGraphDetailPanel() {
    const panel = document.getElementById('graph-detail-panel');
    if (!panel) return;
    panel.innerHTML = `
        <div class="graph-detail-empty">
            <strong>Détail des interactions</strong>
            <p style="margin-top:0.5rem;">Cliquez sur une <strong>liaison chiffrée</strong> entre deux familles (ex. <em>Volet Défense → Volet Attaque</em>) ou sur une <strong>famille</strong> dans le graphe pour voir la liste exacte des liens avec leur code couleur par référentiel.</p>
        </div>
    `;
}

function renderEdgeDetailPanel(edgeData, activeRefFilter = null) {
    const panel = document.getElementById('graph-detail-panel');
    if (!panel || !edgeData) return;

    const sfLabel = FAMILY_LABELS[edgeData.sourceFamily] || edgeData.sourceFamily;
    const tfLabel = FAMILY_LABELS[edgeData.targetFamily] || edgeData.targetFamily;
    const allEdges = edgeData.detailEdges || [];
    const bySource = edgeData.bySource || {};

    const filtered = activeRefFilter ? allEdges.filter(e => e.referentiel === activeRefFilter) : allEdges;

    const pillsHtml = Object.entries(bySource)
        .sort((a, b) => b[1] - a[1])
        .map(([refId, cnt]) => {
            const col = REFERENTIEL_COLORS[refId] || '#475569';
            const lbl = REFERENTIEL_LABELS[refId] || refId;
            const cls = activeRefFilter && activeRefFilter !== refId ? 'ref-pill inactive' : 'ref-pill';
            return `<button type="button" class="${cls}" style="background:${col};" data-ref-filter="${escapeHtml(refId)}">${escapeHtml(lbl)} (${cnt})</button>`;
        }).join('');

    const cardsHtml = filtered.map(e => {
        const col = REFERENTIEL_COLORS[e.referentiel] || '#475569';
        const lbl = REFERENTIEL_LABELS[e.referentiel] || e.referentiel;
        return `
            <div class="edge-detail-card" style="border-left-color:${col};" data-src-id="${escapeHtml(e.source)}" data-tgt-id="${escapeHtml(e.target)}">
                <div class="edge-detail-meta">
                    <span class="ref-pill" style="background:${col};cursor:default;">${escapeHtml(lbl)}</span>
                    <span class="edge-detail-rel">${escapeHtml(e.type)}</span>
                    ${e.is_unreviewed ? '<span class="badge badge-unreviewed">non revu</span>' : ''}
                </div>
                <div class="edge-detail-nodes">
                    ${escapeHtml(e.sourceLabel)} <span style="color:#64748b;">→</span> ${escapeHtml(e.targetLabel)}
                </div>
            </div>
        `;
    }).join('');

    panel.innerHTML = `
        <div class="graph-detail-header">
            <h4>${escapeHtml(sfLabel)} → ${escapeHtml(tfLabel)} (${filtered.length}/${allEdges.length})</h4>
            ${activeRefFilter ? '<button type="button" class="ref-toggle-btn" id="clear-ref-filter">Tous</button>' : ''}
        </div>
        <div class="ref-filter-bar">${pillsHtml}</div>
        <div class="edge-detail-list">${cardsHtml || '<p style="font-size:0.85rem;color:#64748b;">Aucun lien pour ce filtre.</p>'}</div>
    `;

    panel.querySelectorAll('[data-ref-filter]').forEach(btn => {
        btn.addEventListener('click', () => {
            const r = btn.dataset.refFilter;
            renderEdgeDetailPanel(edgeData, activeRefFilter === r ? null : r);
        });
    });
    const clearBtn = panel.querySelector('#clear-ref-filter');
    if (clearBtn) clearBtn.addEventListener('click', () => renderEdgeDetailPanel(edgeData, null));

    panel.querySelectorAll('.edge-detail-card').forEach(card => {
        card.addEventListener('click', () => {
            const found = itemsById.get(card.dataset.srcId) || itemsById.get(card.dataset.tgtId);
            if (found) openModal(found.item, found.referentiel);
        });
    });
}

function renderFamilyDetailPanel(famData, activeRefFilter = null) {
    const panel = document.getElementById('graph-detail-panel');
    if (!panel || !famData) return;

    const famLabel = FAMILY_LABELS[famData.family] || famData.family;
    const allNodes = (famData.nodesList || []).filter(n => !n.is_input_entity);
    const bySource = {};
    for (const n of allNodes) {
        const refId = n.source_id || 'terminologie-v0.1';
        bySource[refId] = (bySource[refId] || 0) + 1;
    }
    const filtered = activeRefFilter ? allNodes.filter(n => (n.source_id || 'terminologie-v0.1') === activeRefFilter) : allNodes;

    const pillsHtml = Object.entries(bySource)
        .sort((a, b) => b[1] - a[1])
        .map(([refId, cnt]) => {
            const col = REFERENTIEL_COLORS[refId] || '#475569';
            const lbl = REFERENTIEL_LABELS[refId] || refId;
            const cls = activeRefFilter && activeRefFilter !== refId ? 'ref-pill inactive' : 'ref-pill';
            return `<button type="button" class="${cls}" style="background:${col};" data-ref-filter="${escapeHtml(refId)}">${escapeHtml(lbl)} (${cnt})</button>`;
        }).join('');

    const cardsHtml = filtered.map(n => {
        const refId = n.source_id || 'terminologie-v0.1';
        const col = REFERENTIEL_COLORS[refId] || '#475569';
        const lbl = REFERENTIEL_LABELS[refId] || refId;
        return `
            <div class="edge-detail-card" style="border-left-color:${col};" data-node-id="${escapeHtml(n.id)}">
                <div class="edge-detail-meta">
                    <span class="ref-pill" style="background:${col};cursor:default;">${escapeHtml(lbl)}</span>
                    <span class="edge-detail-rel">${escapeHtml(n.kind)}</span>
                </div>
                <div class="edge-detail-nodes">${escapeHtml(n.label)}</div>
            </div>
        `;
    }).join('');

    panel.innerHTML = `
        <div class="graph-detail-header">
            <h4>Famille ${escapeHtml(famLabel)} (${filtered.length} nœuds)</h4>
            ${activeRefFilter ? '<button type="button" class="ref-toggle-btn" id="clear-ref-filter">Tous</button>' : ''}
        </div>
        <div class="ref-filter-bar">${pillsHtml}</div>
        <div class="edge-detail-list">${cardsHtml || '<p style="font-size:0.85rem;color:#64748b;">Aucun nœud dans cette famille pour cette saisie.</p>'}</div>
    `;

    panel.querySelectorAll('[data-ref-filter]').forEach(btn => {
        btn.addEventListener('click', () => {
            const r = btn.dataset.refFilter;
            renderFamilyDetailPanel(famData, activeRefFilter === r ? null : r);
        });
    });
    const clearBtn = panel.querySelector('#clear-ref-filter');
    if (clearBtn) clearBtn.addEventListener('click', () => renderFamilyDetailPanel(famData, null));

    panel.querySelectorAll('.edge-detail-card').forEach(card => {
        card.addEventListener('click', () => {
            const found = itemsById.get(card.dataset.nodeId);
            if (found) openModal(found.item, found.referentiel);
        });
    });
}

// ===== LEGEND (CODE COULEUR PAR RÉFÉRENTIEL) =====
function renderLegend(graphData) {
    const legend = document.getElementById('graph-legend');
    if (!legend || !graphData) return;
    const refsPresent = new Set();
    for (const n of graphData.nodes || []) {
        if (n.source_id) refsPresent.add(n.source_id);
    }
    for (const e of graphData.edges || []) {
        if (e.source_id) refsPresent.add(e.source_id);
    }
    legend.innerHTML = Array.from(refsPresent).sort().map(refId => {
        const col = REFERENTIEL_COLORS[refId] || '#475569';
        const lbl = REFERENTIEL_LABELS[refId] || refId;
        return `
            <span class="legend-item">
                <span class="legend-color" style="background:${col}"></span>
                ${escapeHtml(lbl)}
            </span>
        `;
    }).join('');
}

async function validateCurrentModalItem() {
    if (!currentModalItemId) return;
    const fb = document.getElementById('review-feedback');
    try {
        const resp = await fetch(`${API_BASE}/review`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ target_id: currentModalItemId, decision: 'validated', reviewer: 'human-ui' }),
        });
        if (!resp.ok) throw new Error('Erreur revue');
        document.getElementById('modal-status').textContent = 'Statut de revue: validated';
        if (fb) fb.textContent = 'Enregistré dans human_reviews.yaml';
    } catch {
        if (fb) fb.textContent = 'Impossible d\'enregistrer la revue.';
    }
}

function downloadFile(filename, content, mime) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
}

function exportJson() {
    if (!currentAnalysis) return;
    downloadFile('cartographe-analyse.json', JSON.stringify(currentAnalysis, null, 2), 'application/json');
}

function exportMarkdown() {
    if (!currentAnalysis) return;
    const a = currentAnalysis;
    const lines = [
        '# Analyse Cartographe — IA × Cyber',
        '',
        '> **Aide à l\'analyse, pas un avis juridique.**',
        '',
        `## Synthèse`,
        a.summary || '',
        '',
        `- Couverture : ${a.coverage.exact} reconnu(s), ${a.coverage.approx} approximé(s), ${a.coverage.non_couvert} non couvert(s)`,
        `- Directions : ${(a.situation?.directions || []).join(', ') || '—'}`,
        '',
        '## Résultats par référentiel',
        '',
    ];
    const keys = [
        ['obligations_exigences', 'Obligations & exigences'],
        ['recommandations_methodes', 'Recommandations & méthodes'],
        ['risques_techniques_attaque', 'Risques & techniques d\'attaque'],
        ['vulnerabilites', 'Vulnérabilités'],
        ['dommages', 'Dommages'],
        ['objectifs_controle', 'Objectifs de contrôle'],
        ['mesures', 'Mesures'],
        ['sanctions_echeances', 'Sanctions & échéances'],
    ];
    for (const ref of a.par_referentiel || []) {
        lines.push(`### ${REFERENTIEL_LABELS[ref.referentiel] || ref.referentiel} (v${ref.version})`);
        lines.push('');
        for (const [k, label] of keys) {
            const items = ref[k] || [];
            if (!items.length) continue;
            lines.push(`#### ${label} (${items.length})`);
            for (const it of items) {
                lines.push(`- **${it.title}** (${it.source_ref || it.id}) — ${it.short_summary || it.relevance_phrase}${it.source_url ? ` ([source](${it.source_url}))` : ''}`);
            }
            lines.push('');
        }
    }
    if (a.questions?.length) {
        lines.push('## Questions pour affiner', '');
        for (const q of a.questions) lines.push(`- ${q}`);
    }
    const allActions = (a.technical_playbook || []).flatMap(l => l.actions || []);
    if (allActions.length) {
        const done = allActions.filter(x => implementedMeasures.has(x.id));
        const todo = allActions.filter(x => !implementedMeasures.has(x.id));
        lines.push('', `## Gap Analysis (${done.length}/${allActions.length} mesures déjà en place)`, '');
        lines.push('### ✅ Mesures déjà en place', '');
        if (done.length) done.forEach(x => lines.push(`- [x] **${x.title}** (${REFERENTIEL_LABELS[x.referentiel] || x.referentiel})`));
        else lines.push('- *(aucune cochée)*');
        lines.push('', '### 🚧 Plan d\'action restant', '');
        if (todo.length) todo.forEach(x => lines.push(`- [ ] **${x.title}** (${REFERENTIEL_LABELS[x.referentiel] || x.referentiel}) — ${x.short_summary}`));
        else lines.push('- *(toutes les mesures listées sont cochées)*');
    }
    downloadFile('cartographe-analyse.md', lines.join('\n') + '\n', 'text/markdown;charset=utf-8');
}

function renderDossierPanel() {
    const box = document.getElementById('dossier-preview');
    if (!box || !currentAnalysis) return;
    const a = currentAnalysis;
    const exec = a.executive_summary || {};
    const allActions = (a.technical_playbook || []).flatMap(l => l.actions || []);
    const done = allActions.filter(x => implementedMeasures.has(x.id));
    const todo = allActions.filter(x => !implementedMeasures.has(x.id));
    const pct = allActions.length ? Math.round((done.length / allActions.length) * 100) : 0;

    box.innerHTML = `
        <div class="dossier-hero">
            <div>
                <h3 style="margin-bottom:0.2rem;font-size:0.98rem;">Dossier d'analyse prêt à partager</h3>
                <p style="font-size:0.82rem;color:var(--text-2);">Intègre la synthèse exécutive, les référentiels concernés et votre avancement Gap Analysis.</p>
            </div>
            <div class="dossier-actions">
                <button type="button" id="btn-print-dossier" class="btn-primary">Ouvrir le dossier imprimable (PDF)</button>
                <button type="button" id="btn-dossier-md" class="btn-subtle">Markdown (avec Gap)</button>
                <button type="button" id="btn-dossier-json" class="btn-subtle">JSON</button>
            </div>
        </div>
        <div class="dossier-kpis">
            <div class="dossier-kpi"><strong>${a.par_referentiel?.length || 0}</strong><span>Référentiels concernés</span></div>
            <div class="dossier-kpi"><strong>${done.length} / ${allActions.length}</strong><span>Mesures déjà en place (${pct}%)</span></div>
            <div class="dossier-kpi"><strong>${todo.length}</strong><span>Actions restantes</span></div>
            <div class="dossier-kpi"><strong>${escapeHtml(exec.role || 'Non précisé')}</strong><span>Rôle détecté</span></div>
        </div>
        <div class="dossier-lists">
            <div class="dossier-box">
                <h4>Déjà en place (${done.length})</h4>
                ${done.length ? `<ul>${done.map(x => `<li><strong>${escapeHtml(x.title)}</strong> <small style="color:#6B7280;">(${escapeHtml(REFERENTIEL_LABELS[x.referentiel] || x.referentiel)})</small></li>`).join('')}</ul>` : '<p style="font-size:0.8rem;color:#6B7280;">Cochez vos mesures existantes à l\'étape 3 pour les voir ici.</p>'}
            </div>
            <div class="dossier-box">
                <h4>Reste à faire prioritaire (${todo.length})</h4>
                ${todo.length ? `<ul>${todo.slice(0, 12).map(x => `<li><strong>${escapeHtml(x.title)}</strong> <small style="color:#6B7280;">(${escapeHtml(REFERENTIEL_LABELS[x.referentiel] || x.referentiel)})</small></li>`).join('')}</ul>` : '<p style="font-size:0.8rem;color:#34D399;">Toutes les mesures listées sont cochées.</p>'}
            </div>
        </div>
    `;

    box.querySelector('#btn-print-dossier')?.addEventListener('click', openPrintableDossier);
    box.querySelector('#btn-dossier-md')?.addEventListener('click', exportMarkdown);
    box.querySelector('#btn-dossier-json')?.addEventListener('click', exportJson);
}

function openPrintableDossier() {
    if (!currentAnalysis) return;
    const a = currentAnalysis;
    const exec = a.executive_summary || {};
    const allActions = (a.technical_playbook || []).flatMap(l => l.actions || []);
    const done = allActions.filter(x => implementedMeasures.has(x.id));
    const todo = allActions.filter(x => !implementedMeasures.has(x.id));
    const pct = allActions.length ? Math.round((done.length / allActions.length) * 100) : 0;
    const now = new Date().toLocaleString('fr-FR');

    const html = `<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><title>Dossier d'analyse Cartographe</title>
    <style>
      body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;color:#0f172a;max-width:960px;margin:2rem auto;padding:0 1.5rem;line-height:1.55;}
      header{border-bottom:2px solid #0284c7;padding-bottom:1rem;margin-bottom:1.5rem;display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:1rem;}
      h1{margin:0;font-size:1.6rem;} .disc{background:#fef3c7;border:1px solid #f59e0b;color:#92400e;padding:0.4rem 0.75rem;border-radius:6px;font-size:0.82rem;font-weight:600;}
      .kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:0.75rem;margin-bottom:1.5rem;}
      .kpi{border:1px solid #cbd5e1;border-radius:8px;padding:0.75rem;background:#f8fafc;} .kpi strong{display:block;font-size:1.25rem;} .kpi span{font-size:0.78rem;color:#475569;}
      h2{font-size:1.1rem;border-bottom:1px solid #e2e8f0;padding-bottom:0.3rem;margin-top:1.5rem;}
      ul{padding-left:1.25rem;} li{margin-bottom:0.35rem;font-size:0.9rem;}
      .badge{display:inline-block;font-size:0.72rem;background:#e2e8f0;padding:0.1rem 0.45rem;border-radius:999px;margin-left:0.35rem;}
      .print-btn{background:#0284c7;color:#fff;border:none;padding:0.5rem 1rem;border-radius:6px;cursor:pointer;font-weight:600;}
      @media print{.print-btn{display:none;}}
    </style></head><body>
    <header>
      <div><h1>Dossier d'analyse IA × Cyber — Cartographe</h1><div style="color:#475569;font-size:0.85rem;">Généré le ${escapeHtml(now)}</div></div>
      <div style="display:flex;gap:0.6rem;align-items:center;"><span class="disc">Aide à l'analyse, pas un avis juridique</span><button class="print-btn" onclick="window.print()">🖨️ Imprimer / Enregistrer PDF</button></div>
    </header>
    <div class="kpis">
      <div class="kpi"><strong>${escapeHtml(exec.role || 'Non précisé')}</strong><span>Rôle détecté</span></div>
      <div class="kpi"><strong>${a.par_referentiel?.length || 0}</strong><span>Référentiels projetés</span></div>
      <div class="kpi"><strong>${done.length} / ${allActions.length} (${pct}%)</strong><span>Mesures déjà en place</span></div>
      <div class="kpi"><strong>${todo.length}</strong><span>Actions restantes</span></div>
    </div>
    <p><strong>Indice de qualification (non juridique) :</strong> ${escapeHtml(exec.qualification_hint || '—')}</p>
    <p>${escapeHtml(a.summary || '')}</p>
    <h2>⚖️ Principales obligations & sanctions</h2>
    <ul>${[...(exec.top_obligations || []), ...(exec.top_sanctions || [])].map(x => `<li><strong>${escapeHtml(x.title)}</strong> <span class="badge">${escapeHtml(REFERENTIEL_LABELS[x.referentiel] || x.referentiel)}</span></li>`).join('') || '<li>Aucune obligation directe remontée</li>'}</ul>
    <h2>⚔️ Principaux risques & techniques d'attaque</h2>
    <ul>${(exec.top_risks || []).map(x => `<li><strong>${escapeHtml(x.title)}</strong> <span class="badge">${escapeHtml(REFERENTIEL_LABELS[x.referentiel] || x.referentiel)}</span></li>`).join('') || '<li>Aucun risque direct remonté</li>'}</ul>
    <h2>✅ Mesures déjà en place (${done.length})</h2>
    <ul>${done.map(x => `<li><strong>${escapeHtml(x.title)}</strong> <span class="badge">${escapeHtml(REFERENTIEL_LABELS[x.referentiel] || x.referentiel)}</span></li>`).join('') || '<li>Aucune mesure cochée comme déjà en place</li>'}</ul>
    <h2>🚧 Plan d'action restant (${todo.length})</h2>
    <ul>${todo.map(x => `<li><strong>${escapeHtml(x.title)}</strong> <span class="badge">${escapeHtml(REFERENTIEL_LABELS[x.referentiel] || x.referentiel)}</span> — ${escapeHtml(x.short_summary)}</li>`).join('') || '<li>Toutes les mesures listées sont couvertes</li>'}</ul>
    </body></html>`;

    const w = window.open('', '_blank');
    if (w) {
        w.document.open();
        w.document.write(html);
        w.document.close();
    }
}

async function runDiffAnalysis(textBefore) {
    const afterEl = document.getElementById('input-text-after');
    const textAfter = (afterEl?.value || '').trim();
    if (!textAfter) {
        inputError.textContent = 'Veuillez saisir une Architecture B pour comparer.';
        inputError.hidden = false;
        return;
    }

    btnAnalyze.disabled = true;
    btnAnalyze.querySelector('.btn-text').textContent = 'Comparaison…';
    btnAnalyze.querySelector('.btn-loader').hidden = false;
    inputError.hidden = true;
    resultsSection.hidden = true;

    try {
        const resp = await fetch(`${API_BASE}/diff`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                text_before: textBefore,
                text_after: textAfter,
                options: {
                    depth: parseInt(document.getElementById('opt-depth').value),
                    as_of: document.getElementById('opt-asof').value || undefined,
                    include_unreviewed: document.getElementById('opt-unreviewed').checked,
                    language: 'fr',
                },
            }),
        });
        if (!resp.ok) throw new Error('Erreur lors de la comparaison');
        const diff = await resp.json();
        renderDiffResults(diff);
    } catch (err) {
        inputError.textContent = err.message;
        inputError.hidden = false;
    } finally {
        btnAnalyze.disabled = false;
        btnAnalyze.querySelector('.btn-text').textContent = 'Comparer (Diff)';
        btnAnalyze.querySelector('.btn-loader').hidden = true;
    }
}

function renderDiffResults(diff) {
    const box = document.getElementById('diff-results');
    if (!box) return;
    const renderCol = (title, items) => `
        <div class="diff-col">
            <h4>${title} (+${items.length})</h4>
            ${items.length ? items.slice(0, 8).map(it => {
                const col = REFERENTIEL_COLORS[it.referentiel] || '#818cf8';
                const lbl = REFERENTIEL_LABELS[it.referentiel] || it.referentiel;
                return `<div class="diff-item" style="border-left-color:${col};">
                    <strong>${escapeHtml(it.title)}</strong>
                    <small>${escapeHtml(lbl)} · ${escapeHtml(it.source_ref || '')}</small>
                </div>`;
            }).join('') : '<p style="font-size:0.78rem;color:#64748b;">Aucun nouvel élément</p>'}
        </div>
    `;
    box.innerHTML = `
        <div class="diff-headline">⚖️ ${escapeHtml(diff.delta_headline)}</div>
        <div class="diff-grid">
            ${renderCol('⚔️ Nouveaux risques & attaques', diff.added_risks || [])}
            ${renderCol('⚖️ Nouvelles obligations', diff.added_obligations || [])}
            ${renderCol('🛡️ Nouvelles mesures requises', diff.added_measures || [])}
            ${renderCol('🚨 Nouvelles sanctions / jalons', diff.added_sanctions || [])}
        </div>
    `;
    box.hidden = false;
}

function renderTechnicalPlaybook(playbook) {
    const container = document.getElementById('playbook-content');
    const gapBar = document.getElementById('gap-summary-bar');
    if (!container || !gapBar) return;

    const allActions = playbook.flatMap(l => l.actions || []);
    const total = allActions.length;
    const done = allActions.filter(a => implementedMeasures.has(a.id)).length;
    const pct = total ? Math.round((done / total) * 100) : 0;

    gapBar.innerHTML = `
        <div>
            <strong>Gap Analysis :</strong> cochez les mesures déjà en place —
            <strong>${done} / ${total}</strong> couvertes (${total - done} restante${total - done > 1 ? 's' : ''})
        </div>
        <div style="display:flex;align-items:center;gap:0.6rem;">
            <div class="gap-progress"><div class="gap-progress-fill" style="width:${pct}%;"></div></div>
            <span style="font-family:var(--font-mono);font-size:0.76rem;">${pct}%</span>
        </div>
    `;

    if (!playbook.length) {
        container.innerHTML = '<div class="reasoning-section"><p>Aucune mesure technique remontée pour cette saisie.</p></div>';
        return;
    }

    container.innerHTML = playbook.map(layer => `
        <div class="playbook-card">
            <div class="playbook-card-header">
                <h4>${escapeHtml(layer.layer)} (${layer.actions.length})</h4>
                <p>${escapeHtml(layer.focus)}</p>
            </div>
            <div class="playbook-actions">
                ${layer.actions.map(act => {
                    const col = REFERENTIEL_COLORS[act.referentiel] || '#38bdf8';
                    const lbl = REFERENTIEL_LABELS[act.referentiel] || act.referentiel;
                    const checked = implementedMeasures.has(act.id);
                    return `
                        <div class="playbook-action ${checked ? 'implemented' : ''}" style="border-left-color:${checked ? '#34d399' : col};">
                            <input type="checkbox" class="gap-check" data-gap-id="${escapeHtml(act.id)}" ${checked ? 'checked' : ''} title="Marquer comme déjà en place">
                            <div class="pb-body" data-pb-id="${escapeHtml(act.id)}">
                                <div class="pb-title">${escapeHtml(act.title)}</div>
                                <div class="pb-sub"><span style="color:${col};font-weight:600;">${escapeHtml(lbl)}</span> · ${escapeHtml(act.short_summary)}</div>
                                ${act.mitigates?.length ? `<div class="pb-mitigates">Atténue : ${escapeHtml(act.mitigates.join(' · '))}</div>` : ''}
                                ${(act.covered_referentiels?.length || 0) >= 2 ? `<span class="pb-leverage">Couvre ${act.covered_referentiels.length} référentiels · ${escapeHtml(act.covered_referentiels.map(r => REFERENTIEL_LABELS[r] || r).join(', '))}</span>` : ''}
                            </div>
                        </div>
                    `;
                }).join('')}
            </div>
        </div>
    `).join('');

    container.querySelectorAll('.gap-check').forEach(cb => {
        cb.addEventListener('change', () => {
            const id = cb.dataset.gapId;
            if (cb.checked) implementedMeasures.add(id);
            else implementedMeasures.delete(id);
            saveGapState();
            renderTechnicalPlaybook(playbook);
            renderDossierPanel();
        });
    });
    container.querySelectorAll('.pb-body').forEach(el => {
        el.addEventListener('click', () => {
            const found = itemsById.get(el.dataset.pbId);
            if (found) openModal(found.item, found.referentiel);
        });
    });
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