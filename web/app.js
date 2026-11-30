// web/app.js — Cartographe UI principal (Architectural Editorial Workbench)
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
let activePrioFilter = 'all';
let activeOwnerFilter = 'all';
let diffMode = false;
let activeIntent = 'assess'; // 'assess' | 'diff' | 'audit'
let activeAnalysisToken = 0;
const builderState = { role: '', sys: '', data: '', human: '' };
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
    checkAPIHealth();
});

function setupEventListeners() {
    inputText.addEventListener('input', updateCharCount);
    inputText.addEventListener('keydown', e => {
        if ((e.metaKey || e.ctrlKey) && e.key === 'Enter' && !btnAnalyze.disabled) {
            e.preventDefault();
            runAnalysis();
        }
    });
    btnAnalyze.addEventListener('click', runAnalysis);

    // Barre de requête compacte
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
    if (brandReset) {
        brandReset.addEventListener('click', resetToHome);
        brandReset.addEventListener('keydown', e => {
            if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); resetToHome(); }
        });
    }

    // Navigation par étapes
    tabBtns.forEach(btn => btn.addEventListener('click', () => switchTab(btn.dataset.tab)));
    document.querySelectorAll('[data-goto-tab]').forEach(btn => {
        btn.addEventListener('click', () => {
            switchTab(btn.dataset.gotoTab);
            resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        });
    });

    // Modales
    modalClose.addEventListener('click', () => itemModal.close());
    itemModal.addEventListener('click', e => { if (e.target === itemModal) itemModal.close(); });
    const resModal = document.getElementById('resource-modal');
    const resClose = document.getElementById('resource-modal-close');
    if (resClose && resModal) {
        resClose.addEventListener('click', () => resModal.close());
        resModal.addEventListener('click', e => { if (e.target === resModal) resModal.close(); });
    }
    document.getElementById('nav-sources')?.addEventListener('click', () => openResourceModal('sources'));
    document.getElementById('nav-glossary')?.addEventListener('click', () => openResourceModal('glossary'));
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape') {
            itemModal.close();
            if (resModal) resModal.close();
        }
    });

    // Contrôles graphe
    maxNodesInput.addEventListener('input', e => {
        maxNodesVal.textContent = e.target.value;
        if (currentGraphData) updateGraph(currentGraphData, { maxNodes: parseInt(e.target.value, 10) });
    });
    familyFilters.forEach(cb => cb.addEventListener('change', applyFamilyFilters));
    viewBtns.ontology.addEventListener('click', () => switchGraphView('ontology'));
    viewBtns.detail.addEventListener('click', () => switchGraphView('detail'));

    // Exemples, 3 portes d'entrée métier & constructeur guidé 4 clics
    document.querySelectorAll('.example-btn[data-example]').forEach(btn => {
        btn.addEventListener('click', () => loadExample(btn.dataset.example));
    });
    const setDiffMode = (enabled) => {
        diffMode = enabled;
        const btnDiff = document.getElementById('btn-toggle-diff');
        if (btnDiff) btnDiff.classList.toggle('active', diffMode);
        const wrap = document.getElementById('diff-after-wrap');
        if (wrap) wrap.hidden = !diffMode;
        btnAnalyze.querySelector('.btn-text').textContent = diffMode ? 'Comparer A → B' : 'Analyser';
        if (diffMode && !inputText.value.trim()) {
            inputText.value = 'Chatbot RAG interne en lecture seule basé sur un LLM et une base documentaire interne.';
            const afterEl = document.getElementById('input-text-after');
            if (afterEl) afterEl.value = 'Agent IA autonome connecté en écriture à notre ERP via un serveur MCP, avec mémoire persistante et lecture d\'emails entrants.';
            updateCharCount();
        }
    };
    document.getElementById('btn-toggle-diff')?.addEventListener('click', () => setDiffMode(!diffMode));

    document.querySelectorAll('.intent-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            activeIntent = btn.dataset.intent || 'assess';
            document.querySelectorAll('.intent-btn').forEach(b => {
                const on = b === btn;
                b.classList.toggle('active', on);
                b.setAttribute('aria-selected', on);
            });
            setDiffMode(activeIntent === 'diff');
        });
    });

    // Constructeur 4 clics : assemble automatiquement une phrase naturelle claire dans #input-text
    document.querySelectorAll('#guided-builder .builder-chips').forEach(groupEl => {
        const group = groupEl.dataset.group;
        groupEl.querySelectorAll('.b-chip').forEach(chip => {
            chip.addEventListener('click', () => {
                const isAlready = chip.classList.contains('selected');
                groupEl.querySelectorAll('.b-chip').forEach(c => c.classList.remove('selected'));
                if (isAlready) {
                    builderState[group] = '';
                } else {
                    chip.classList.add('selected');
                    builderState[group] = chip.dataset.val || '';
                }
                const parts = [];
                if (builderState.role && builderState.sys) {
                    parts.push(`${builderState.role} ${builderState.sys}${builderState.data ? ' ' + builderState.data : ''}.`);
                } else if (builderState.sys) {
                    parts.push(`Nous déployons ${builderState.sys}${builderState.data ? ' ' + builderState.data : ''}.`);
                } else if (builderState.role) {
                    parts.push(`${builderState.role} d'un système d'IA${builderState.data ? ' ' + builderState.data : ''}.`);
                } else if (builderState.data) {
                    parts.push(`Système d'IA ${builderState.data}.`);
                }
                if (builderState.human) parts.push(builderState.human);
                if (parts.length) {
                    parts.push('Quelles obligations AI Act, quels risques cyber et quelles mesures prioritaires appliquer ?');
                    inputText.value = parts.join(' ');
                    updateCharCount();
                }
            });
        });
    });

    // Filtres Référentiels
    document.querySelectorAll('.profile-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            activeProfileFilter = btn.dataset.profile || 'all';
            document.querySelectorAll('.profile-btn').forEach(b => b.classList.toggle('active', b === btn));
            if (currentAnalysis) renderReferentiel(currentAnalysis.par_referentiel);
        });
    });
    document.getElementById('ref-search')?.addEventListener('input', e => {
        activeSearchQuery = (e.target.value || '').trim().toLowerCase();
        if (currentAnalysis) renderReferentiel(currentAnalysis.par_referentiel);
    });

    // Filtres Playbook (Priorité + Propriétaire)
    document.querySelectorAll('.prio-filter-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            activePrioFilter = btn.dataset.prio || 'all';
            document.querySelectorAll('.prio-filter-btn').forEach(b => b.classList.toggle('active', b === btn));
            if (currentAnalysis) renderTechnicalPlaybook(currentAnalysis.technical_playbook || []);
        });
    });
    document.getElementById('owner-filter')?.addEventListener('change', e => {
        activeOwnerFilter = e.target.value || 'all';
        if (currentAnalysis) renderTechnicalPlaybook(currentAnalysis.technical_playbook || []);
    });

    // Exports & revue humaine
    document.getElementById('btn-export-csv')?.addEventListener('click', exportCsv);
    document.getElementById('btn-playbook-csv')?.addEventListener('click', exportCsv);
    document.getElementById('btn-export-md')?.addEventListener('click', exportMarkdown);
    document.getElementById('btn-export-json')?.addEventListener('click', exportJson);
    document.getElementById('btn-validate-item')?.addEventListener('click', validateCurrentModalItem);

    // Interactions graphe -> inspecteur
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
    question: "Nous développons en tant que fournisseur un système IA de pré-sélection et scoring de CV pour les équipes RH en Europe. Quelles obligations AI Act, clauses ISO 42001, risques et sanctions s'appliquent ?",
    architecture: "Nous sommes déployeur d'un chatbot RAG interne (LLM + index vectoriel FAISS) interrogé via API REST sur des contrats juridiques internes. Un humain valide les réponses avant envoi client. Quels risques et mesures ?",
    precise: "Nous sommes une banque française (déployeur). Un agent IA lit les emails entrants, interroge notre base vectorielle de contrats et appelle notre API ERP en écriture via un serveur MCP. Un humain valide uniquement les paiements > 10k€. Quels risques cyber, obligations AI Act et mesures techniques ?",
    defense: "Notre SOC déploie un assistant LLM connecté au SIEM pour trier les alertes, enrichir avec de la CTI et proposer des playbooks de confinement EDR. Quels risques et quelles mesures D3FEND / NIST 800-53 mettre en place ?",
};

function loadExample(key) {
    const text = EXAMPLES[key];
    if (text) {
        inputText.value = text;
        updateCharCount();
        inputText.focus();
    }
}

// ===== HELPERS DE TRUST / BADGES =====
function renderTrustTag(badges) {
    const tier = badges?.trust_tier || (badges?.review_status === 'validated' ? 'validated' : (badges?.asserted_by === 'source' ? 'official' : 'inferred'));
    const lbl = badges?.trust_label || (tier === 'validated' ? 'Validé humain' : tier === 'official' ? 'Source officielle' : 'Lien inféré');
    return `<span class="tag tag-${tier}">${escapeHtml(lbl)}</span>`;
}

function renderPrioTag(priority, label) {
    const p = (priority || 'P2').toLowerCase();
    return `<span class="tag tag-${p}">${escapeHtml(label || priority || 'P2')}</span>`;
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
    btnAnalyze.querySelector('.btn-text').textContent = 'Analyse en cours…';
    btnAnalyze.querySelector('.btn-loader').hidden = false;
    inputError.hidden = true;
    resultsSection.hidden = true;

    const token = ++activeAnalysisToken;
    const reqPayload = {
        text,
        options: {
            depth: parseInt(document.getElementById('opt-depth').value, 10),
            as_of: document.getElementById('opt-asof').value || undefined,
            include_unreviewed: document.getElementById('opt-unreviewed').checked,
            include_brief: false,
            language: 'fr',
        },
    };

    try {
        const resp = await fetch(`${API_BASE}/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(reqPayload),
        });

        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.detail || 'Erreur lors de l\'analyse');
        }

        currentAnalysis = await resp.json();
        const needsBrief = !currentAnalysis.situation?.contexte?.out_of_scope && (currentAnalysis.par_referentiel?.length || 0) > 0;
        displayResults(currentAnalysis, { briefLoading: needsBrief });

        // Chargement progressif non-bloquant de la synthèse exécutive LLM local
        if (needsBrief) {
            fetchExecutiveBrief(reqPayload, token);
        }
    } catch (err) {
        inputError.textContent = err.message;
        inputError.hidden = false;
    } finally {
        btnAnalyze.disabled = false;
        btnAnalyze.querySelector('.btn-text').textContent = 'Analyser';
        btnAnalyze.querySelector('.btn-loader').hidden = true;
    }
}

async function fetchExecutiveBrief(reqPayload, token) {
    try {
        const resp = await fetch(`${API_BASE}/brief`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(reqPayload),
        });
        if (token !== activeAnalysisToken || !currentAnalysis) return;
        if (!resp.ok) {
            renderExecutiveSummary(currentAnalysis.executive_summary, false);
            return;
        }
        const data = await resp.json();
        if (token !== activeAnalysisToken || !currentAnalysis) return;
        if (data.llm_brief) {
            currentAnalysis.executive_summary.llm_brief = data.llm_brief;
            currentAnalysis.executive_summary.llm_used = true;
            currentAnalysis.executive_summary.llm_model = data.llm_model || 'local';
            currentAnalysis.executive_summary.brief_elapsed_ms = data.elapsed_ms;
        }
        renderExecutiveSummary(currentAnalysis.executive_summary, false);
        renderDossierPanel();
    } catch {
        if (token === activeAnalysisToken && currentAnalysis) {
            renderExecutiveSummary(currentAnalysis.executive_summary, false);
        }
    }
}

function displayResults(analysis, { briefLoading = false } = {}) {
    currentAnalysis = analysis;
    resultsSection.hidden = false;

    // Replier la saisie dans la barre compacte
    const inputSec = document.getElementById('input-section');
    const activeBar = document.getElementById('active-query-bar');
    const preview = document.getElementById('active-query-preview');
    if (inputSec && activeBar && preview) {
        preview.textContent = inputText.value.trim();
        inputSec.hidden = true;
        activeBar.hidden = false;
    }

    // Métadonnées de couverture
    covExact.textContent = analysis.coverage.exact;
    covApprox.textContent = analysis.coverage.approx;
    covUncovered.textContent = analysis.coverage.non_couvert;

    directionsEl.textContent = '';
    roleEl.textContent = '';
    warningsEl.textContent = '';
    warningsEl.hidden = true;

    if (analysis.coverage.concepts_non_couverts?.length) {
        const top = analysis.coverage.concepts_non_couverts
            .slice(0, 3)
            .map(c => c.term || c.concept_le_plus_proche)
            .filter(Boolean)
            .join(', ');
        if (top) directionsEl.textContent = `· Non couverts : ${top}`;
    }

    if (analysis.warnings?.length) {
        warningsEl.textContent = analysis.warnings.join(' · ');
        warningsEl.hidden = false;
    }

    // Indexer les items par ID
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

    // Rendu de toutes les vues
    renderExecutiveSummary(analysis.executive_summary, briefLoading);
    renderDecisionCockpit(analysis);
    renderAttackChains(analysis.attack_chains || []);
    renderTechnicalPlaybook(analysis.technical_playbook || []);
    renderDossierPanel();
    renderReferentiel(analysis.par_referentiel);

    // Graphe préparé ; onglet par défaut = 01 Décision (ou 06 Dossier si intention "Préparer un comité / audit")
    currentGraphData = analysis.graph;
    viewBtns.ontology.classList.add('active');
    viewBtns.detail.classList.remove('active');
    initGraph('cy-graph', analysis.graph);
    renderLegend(analysis.graph);
    resetGraphDetailPanel();

    const defaultTab = activeIntent === 'audit' ? 'dossier' : 'decision';
    switchTab(defaultTab);

    // Trace technique
    document.getElementById('reasoning-situation').textContent = JSON.stringify(analysis.situation, null, 2);
    renderAnchors(analysis.situation?.entities || []);
    document.getElementById('reasoning-trace').textContent = JSON.stringify(analysis.trace, null, 2);

    // Affinage contextuel
    if (analysis.questions?.length) {
        questionsSection.hidden = false;
        questionsList.innerHTML = analysis.questions.map(q => `<li>${escapeHtml(q)}</li>`).join('');
        renderQuickRefineChips(analysis.situation?.inconnues || []);
    } else {
        questionsSection.hidden = true;
    }
}

// ===== 1. SYNTHÈSE EXÉCUTIVE =====
function renderExecutiveSummary(exec, briefLoading = false) {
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
                <h4>${escapeHtml(title)}</h4>
                ${items.map(it => {
                    const col = REFERENTIEL_COLORS[it.referentiel] || '#475569';
                    const lbl = REFERENTIEL_LABELS[it.referentiel] || it.referentiel;
                    const shortT = (it.title || '').length > 74 ? it.title.slice(0, 71) + '…' : it.title;
                    return `<button type="button" class="exec-item" data-exec-id="${escapeHtml(it.id)}">
                        <span>${escapeHtml(shortT)}</span>
                        <span class="exec-item-meta">
                            <span class="ref-dot" style="background:${col};"></span>
                            <span>${escapeHtml(lbl)}</span>
                            <span>· ${escapeHtml(it.source_ref || '')}</span>
                        </span>
                    </button>`;
                }).join('')}
            </div>
        `;
    };

    const brief = exec.llm_brief;
    const refCount = currentAnalysis?.par_referentiel?.length || 0;
    const modelName = exec.llm_model || 'qwen2.5:3b';
    let briefBlock;
    if (brief) {
        briefBlock = `
            ${brief.en_bref ? `<p class="brief-lead">${escapeHtml(brief.en_bref)}</p>` : ''}
            <div class="brief-pillars">
                ${brief.gouvernance ? `<div class="brief-pillar"><div class="brief-pillar-label">Gouvernance &amp; Conformité</div><p>${escapeHtml(brief.gouvernance)}</p></div>` : ''}
                ${brief.risques ? `<div class="brief-pillar"><div class="brief-pillar-label">Risques majeurs</div><p>${escapeHtml(brief.risques)}</p></div>` : ''}
                ${brief.mesures ? `<div class="brief-pillar"><div class="brief-pillar-label">Priorités d'action</div><p>${escapeHtml(brief.mesures)}</p></div>` : ''}
            </div>
        `;
    } else if (briefLoading) {
        briefBlock = `
            <div class="brief-skeleton" aria-busy="true">
                <div class="skel-line skel-lead"></div>
                <div class="skel-line skel-lead-short"></div>
                <div class="brief-pillars">
                    <div class="brief-pillar"><div class="brief-pillar-label">Gouvernance &amp; Conformité</div><div class="skel-line"></div></div>
                    <div class="brief-pillar"><div class="brief-pillar-label">Risques majeurs</div><div class="skel-line"></div></div>
                    <div class="brief-pillar"><div class="brief-pillar-label">Priorités d'action</div><div class="skel-line"></div></div>
                </div>
            </div>
        `;
    } else {
        briefBlock = `<p class="brief-lead">${escapeHtml(currentAnalysis?.summary || '')}</p>`;
    }

    const topCount = (exec.top_obligations?.length || 0) + (exec.top_risks?.length || 0) + (exec.top_measures?.length || 0) + (exec.top_sanctions?.length || 0);
    const noteText = brief
        ? `Ancrée sur le graphe (${modelName}${exec.brief_elapsed_ms != null ? ` · ${(exec.brief_elapsed_ms / 1000).toFixed(1)} s` : ''}) · ${refCount} référentiel${refCount > 1 ? 's' : ''}`
        : briefLoading
            ? `Rédaction de la synthèse locale en cours… · ${refCount} référentiel${refCount > 1 ? 's' : ''} déjà prêts`
            : `${refCount} référentiel${refCount > 1 ? 's' : ''}`;

    box.innerHTML = `
        <div class="brief-top">
            <span class="brief-kicker">Synthèse exécutive</span>
            <span class="brief-source-note">${escapeHtml(noteText)}</span>
        </div>
        ${briefBlock}
        <div class="brief-facts">
            <span>Rôle : <strong>${escapeHtml(exec.role || 'Non précisé')}</strong></span>
            <span>Qualification indicative : <strong>${escapeHtml(exec.qualification_hint || '—')}</strong></span>
            ${exec.llm_used ? `<span>Moteur : <strong>${escapeHtml(modelName)} (local)</strong></span>` : ''}
        </div>
        <details class="brief-details-toggle">
            <summary>Consulter les ${topCount} éléments sources prioritaires</summary>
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

// ===== ÉTAPE 01 : COCKPIT DÉCISION & PILOTAGE (READINESS + QUI FAIT QUOI + SIMULATEUR ET SI) =====
function renderDecisionCockpit(analysis, { keepWhatIf = false } = {}) {
    const strip = document.getElementById('readiness-strip');
    const teamGrid = document.getElementById('team-dispatch-grid');
    if (!strip || !teamGrid || !analysis) return;

    const allActions = (analysis.technical_playbook || []).flatMap(l => (l.actions || []).map(a => ({ ...a, _layer: l.layer })));
    const total = allActions.length;
    const done = allActions.filter(a => implementedMeasures.has(a.id)).length;
    const p0Todo = allActions.filter(a => a.priority === 'P0' && !implementedMeasures.has(a.id)).length;
    const todo = total - done;
    const pct = total ? Math.round((done / total) * 100) : 0;

    let dotCls = 'status-ready';
    let statusTitle = 'Prérequis techniques couverts — prêt pour revue interne';
    let statusSub = 'Toutes les mesures prioritaires listées sont marquées en place. Pensez à archiver le dossier CODIR.';
    if (total === 0) {
        dotCls = 'status-warn';
        statusTitle = 'Cadrage à affiner';
        statusSub = 'Précisez les composants techniques (modèle, données, outils) pour calculer la liste de prérequis.';
    } else if (p0Todo > 0) {
        dotCls = 'status-block';
        statusTitle = `Mise en production sous conditions · ${p0Todo} prérequis P0 bloquant${p0Todo > 1 ? 's' : ''}`;
        statusSub = `${done} sur ${total} mesures déjà en place. Sécurisez en priorité les actions P0 ci-dessous (préparation opérationnelle, pas un avis juridique).`;
    } else if (todo > 0) {
        dotCls = 'status-warn';
        statusTitle = `En cours de durcissement · ${todo} action${todo > 1 ? 's' : ''} P1/P2 restante${todo > 1 ? 's' : ''}`;
        statusSub = `Tous les prérequis bloquants P0 sont couverts (${done}/${total} mesures en place).`;
    }

    strip.innerHTML = `
        <div class="readiness-left">
            <span class="readiness-dot ${dotCls}" aria-hidden="true"></span>
            <div>
                <div class="readiness-title">${escapeHtml(statusTitle)}</div>
                <div class="readiness-sub">${escapeHtml(statusSub)}</div>
            </div>
        </div>
        <div class="readiness-meter">
            <div class="gap-progress" style="width:150px;"><div class="gap-progress-fill" style="width:${pct}%;"></div></div>
            <span class="readiness-pct">${pct}%</span>
        </div>
    `;

    // Répartition "Qui fait quoi cette semaine" en 3 équipes claires
    const techItems = allActions.filter(a => a.owner === 'Dev IA / Architecte' || a.owner === 'Data / Dev IA');
    const secItems = allActions.filter(a => a.owner === 'RSSI / SecOps' || a.owner === 'Infra / Cloud & RSSI');
    const govActions = allActions.filter(a => a.owner === 'DPO / Gouvernance IA');
    const topObls = (analysis.executive_summary?.top_obligations || []).map(o => ({
        id: o.id,
        title: o.title,
        priority: 'P1',
        priority_label: 'Obligation',
        referentiel: o.referentiel,
        source_ref: o.source_ref,
        isObligation: true,
    }));
    const govItems = [...govActions, ...topObls.filter(o => !govActions.some(g => g.id === o.id))];

    const teams = [
        { name: 'Tech & Dev IA', items: techItems.slice(0, 4) },
        { name: 'Sécurité & Infra', items: secItems.slice(0, 4) },
        { name: 'Gouvernance & DPO', items: govItems.slice(0, 4) },
    ];

    teamGrid.innerHTML = teams.map(team => `
        <div class="team-card">
            <div class="team-card-head">
                <strong>${escapeHtml(team.name)}</strong>
                <span class="team-count">${team.items.length} priorité${team.items.length > 1 ? 's' : ''}</span>
            </div>
            <div class="team-list">
                ${team.items.length ? team.items.map(it => {
                    const checked = implementedMeasures.has(it.id);
                    const col = REFERENTIEL_COLORS[it.referentiel] || '#475569';
                    const lbl = REFERENTIEL_LABELS[it.referentiel] || it.referentiel;
                    return `
                        <div class="team-item ${checked ? 'done' : ''}">
                            <input type="checkbox" class="gap-check team-gap-check" data-gap-id="${escapeHtml(it.id)}" ${checked ? 'checked' : ''} title="Marquer comme déjà en place">
                            <div class="team-item-body" data-open-id="${escapeHtml(it.id)}">
                                <div class="team-item-title">${escapeHtml(it.title)}</div>
                                <div class="team-item-meta">
                                    ${renderPrioTag(it.priority, it.priority_label || it.priority)}
                                    <span class="ref-dot" style="background:${col};"></span>
                                    <span>${escapeHtml(lbl)}</span>
                                </div>
                            </div>
                        </div>
                    `;
                }).join('') : '<div style="padding:0.9rem;font-size:0.79rem;color:var(--ink-3);">Aucune action spécifique détectée pour cette équipe.</div>'}
            </div>
        </div>
    `).join('');

    teamGrid.querySelectorAll('.team-gap-check').forEach(cb => {
        cb.addEventListener('change', () => {
            const id = cb.dataset.gapId;
            if (cb.checked) implementedMeasures.add(id);
            else implementedMeasures.delete(id);
            saveGapState();
            renderDecisionCockpit(analysis, { keepWhatIf: true });
            renderTechnicalPlaybook(analysis.technical_playbook || []);
            renderDossierPanel();
        });
    });
    teamGrid.querySelectorAll('[data-open-id]').forEach(el => {
        el.addEventListener('click', () => {
            const found = itemsById.get(el.dataset.openId);
            if (found) openModal(found.item, found.referentiel);
        });
    });

    if (!keepWhatIf) {
        renderWhatIfSimulator(inputText.value.trim());
    }
}

function buildWhatIfScenarios(currentText) {
    const low = (currentText || '').toLowerCase();
    const scenarios = [];

    if (/\b(agent|mcp|erp|écriture|ecriture|autonome|virement|paiement)\b/.test(low)) {
        scenarios.push({
            label: 'Passer en lecture seule (retirer les outils MCP / écriture ERP)',
            targetText: 'Nous sommes déployeur en interne. Un assistant RAG basé sur un LLM interroge en lecture seule notre base documentaire interne. Aucun appel d\'API en écriture ni serveur MCP. Un humain valide chaque réponse avant usage.',
        });
    } else {
        scenarios.push({
            label: 'Ajouter un agent connecté en écriture à l\'ERP via MCP',
            targetText: `${currentText} Évolution : l'assistant devient un agent IA autonome capable d'appeler nos APIs ERP en écriture via un serveur MCP et de lire des emails entrants.`,
        });
    }

    if (/\b(recrutement|cv|rh|scoring|crédit|credit|embauche)\b/.test(low)) {
        scenarios.push({
            label: 'Limiter à une aide rédactionnelle interne (sortir du périmètre Annexe III)',
            targetText: 'Nous sommes déployeur en interne d\'un assistant LLM d\'aide à la rédaction de textes et de synthèses documentaires à usage interne général, avec validation humaine systématique.',
        });
    } else {
        scenarios.push({
            label: 'Ajouter un usage RH / scoring de CV (impact Annexe III)',
            targetText: `${currentText} Le système est également utilisé comme outil de pré-sélection et scoring de CV pour les équipes RH en Europe.`,
        });
    }

    if (!/\bd3fend\b|\b800-53\b|\bsoc\b/.test(low)) {
        scenarios.push({
            label: 'Connecter au SOC / SIEM (D3FEND & NIST 800-53)',
            targetText: `${currentText} Le système est supervisé par notre SOC avec journalisation SIEM, contrôles NIST 800-53 et contre-mesures MITRE D3FEND.`,
        });
    } else {
        scenarios.push({
            label: 'Imposer une validation humaine systématique (sans confinement auto)',
            targetText: 'Notre SOC utilise un assistant LLM en lecture seule pour résumer les alertes SIEM et la CTI. Un analyste humain valide et exécute manuellement chaque action de confinement EDR.',
        });
    }

    return scenarios;
}

function renderWhatIfSimulator(currentText) {
    const btnWrap = document.getElementById('whatif-buttons');
    const resBox = document.getElementById('whatif-result');
    if (!btnWrap || !resBox) return;

    resBox.hidden = true;
    resBox.innerHTML = '';
    const scenarios = buildWhatIfScenarios(currentText);

    btnWrap.innerHTML = scenarios.map((sc, idx) =>
        `<button type="button" class="whatif-btn" data-wi-idx="${idx}">Et si : ${escapeHtml(sc.label)}</button>`
    ).join('');

    btnWrap.querySelectorAll('.whatif-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const sc = scenarios[parseInt(btn.dataset.wiIdx, 10)];
            if (!sc) return;
            btnWrap.querySelectorAll('.whatif-btn').forEach(b => b.classList.toggle('active', b === btn));
            resBox.hidden = false;
            resBox.innerHTML = '<div style="font-size:0.81rem;color:var(--ink-2);">Simulation de l\'arbitrage en cours…</div>';

            try {
                const t0 = performance.now();
                const resp = await fetch(`${API_BASE}/diff`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        text_before: currentText,
                        text_after: sc.targetText,
                        options: {
                            depth: parseInt(document.getElementById('opt-depth').value, 10),
                            include_unreviewed: document.getElementById('opt-unreviewed').checked,
                            include_brief: false,
                            language: 'fr',
                        },
                    }),
                });
                if (!resp.ok) throw new Error('Erreur simulation');
                const diff = await resp.json();
                const ms = Math.round(performance.now() - t0);

                const remRisks = diff.removed_risks || [];
                const addRisks = diff.added_risks || [];
                const remObls = diff.removed_obligations || [];
                const addObls = diff.added_obligations || [];
                const avoided = [...remRisks, ...remObls].slice(0, 6);
                const introduced = [...addRisks, ...addObls].slice(0, 6);

                resBox.innerHTML = `
                    <div class="whatif-banner">
                        <div>
                            <strong>${escapeHtml(diff.delta_headline)}</strong>
                            <div style="font-size:0.74rem;color:var(--ink-3);margin-top:0.15rem;">Simulé en ${ms} ms · Qualification cible : ${escapeHtml(diff.after_summary?.qualification_hint || '—')}</div>
                        </div>
                        <button type="button" class="btn-secondary" id="btn-apply-whatif">Adopter ce scénario</button>
                    </div>
                    <div class="whatif-cols">
                        <div class="whatif-col good">
                            <h4>Évités / supprimés (-${remRisks.length} risques · -${remObls.length} obligations)</h4>
                            ${avoided.length ? `<ul>${avoided.map(it => `<li>${escapeHtml(it.title)}<small>${escapeHtml(REFERENTIEL_LABELS[it.referentiel] || it.referentiel)} · ${escapeHtml(it.source_ref || '')}</small></li>`).join('')}</ul>` : '<p style="font-size:0.78rem;color:var(--ink-3);">Aucun risque ou obligation supprimé.</p>'}
                        </div>
                        <div class="whatif-col risk">
                            <h4>Nouveaux / ajoutés (+${addRisks.length} risques · +${addObls.length} obligations)</h4>
                            ${introduced.length ? `<ul>${introduced.map(it => `<li>${escapeHtml(it.title)}<small>${escapeHtml(REFERENTIEL_LABELS[it.referentiel] || it.referentiel)} · ${escapeHtml(it.source_ref || '')}</small></li>`).join('')}</ul>` : '<p style="font-size:0.78rem;color:var(--ink-3);">Aucun nouveau risque ni obligation ajouté.</p>'}
                        </div>
                    </div>
                `;
                resBox.querySelector('#btn-apply-whatif')?.addEventListener('click', () => {
                    inputText.value = sc.targetText;
                    updateCharCount();
                    runAnalysis();
                });
            } catch {
                resBox.innerHTML = '<div style="font-size:0.81rem;color:var(--p0-ink);">Impossible de simuler ce scénario.</div>';
            }
        });
    });
}

// ===== ÉTAPE 02 : CHAÎNES D'ATTAQUE -> CONTRE-MESURES =====
function renderAttackChains(chains) {
    const box = document.getElementById('attack-chains-content');
    if (!box) return;
    if (!chains || !chains.length) {
        box.innerHTML = `<div class="trace-card"><p style="color:var(--ink-2);font-size:0.84rem;">Aucune chaîne d'attaque directe détectée pour cette saisie. Consultez le graphe ontologique ou précisez les composants techniques (LLM, RAG, agent, API).</p></div>`;
        return;
    }

    box.innerHTML = chains.map(c => {
        const t = c.threat || {};
        const tCol = REFERENTIEL_COLORS[t.referentiel] || '#475569';
        const tLbl = REFERENTIEL_LABELS[t.referentiel] || t.referentiel || '';
        const obl = c.obligation;
        const oblCol = obl ? (REFERENTIEL_COLORS[obl.referentiel] || '#475569') : '';
        const barriers = c.barriers || [];

        return `
            <div class="chain-row">
                <div class="chain-col chain-surface">
                    <div class="chain-col-label">Surface exposée</div>
                    <div class="chain-surface-name">${escapeHtml(c.surface)}</div>
                    ${obl ? `
                        <div class="chain-obl-box">
                            <div class="chain-col-label">Obligation liée</div>
                            <button type="button" class="chain-click" data-open-id="${escapeHtml(obl.id)}">
                                <div style="font-size:0.78rem;font-weight:500;color:var(--ink-1);line-height:1.35;">${escapeHtml(obl.title)}</div>
                                <div class="chain-meta">
                                    <span class="ref-dot" style="background:${oblCol};"></span>
                                    <span>${escapeHtml(obl.source_ref || '')}</span>
                                </div>
                            </button>
                        </div>
                    ` : ''}
                </div>
                <div class="chain-col">
                    <div class="chain-col-label">Scénario d'attaque / risque</div>
                    <button type="button" class="chain-click" data-open-id="${escapeHtml(t.id)}">
                        <div class="chain-title">${escapeHtml(t.title || '')}</div>
                        ${t.short_summary && t.short_summary !== t.title ? `<div class="chain-summary">${escapeHtml(t.short_summary)}</div>` : ''}
                        <div class="chain-meta">
                            <span class="ref-dot" style="background:${tCol};"></span>
                            <span>${escapeHtml(tLbl)}</span>
                            <span>· ${escapeHtml(t.source_ref || '')}</span>
                        </div>
                    </button>
                </div>
                <div class="chain-col">
                    <div class="chain-col-label">Barrières techniques (${barriers.length})</div>
                    ${barriers.length ? barriers.map(b => {
                        const bCol = REFERENTIEL_COLORS[b.referentiel] || '#475569';
                        const bLbl = REFERENTIEL_LABELS[b.referentiel] || b.referentiel;
                        return `
                            <button type="button" class="chain-barrier" data-open-id="${escapeHtml(b.id)}">
                                <div class="chain-barrier-top">
                                    <span class="chain-barrier-title">${escapeHtml(b.title)}</span>
                                    ${renderPrioTag(b.priority, b.priority)}
                                </div>
                                <div class="chain-meta" style="margin-top:0.2rem;">
                                    <span class="ref-dot" style="background:${bCol};"></span>
                                    <span>${escapeHtml(bLbl)}</span>
                                    <span>· ${escapeHtml(b.owner || '')}</span>
                                </div>
                            </button>
                        `;
                    }).join('') : '<p style="font-size:0.8rem;color:var(--ink-3);">Aucune contre-mesure directe reliée.</p>'}
                </div>
            </div>
        `;
    }).join('');

    box.querySelectorAll('[data-open-id]').forEach(el => {
        el.addEventListener('click', () => {
            const found = itemsById.get(el.dataset.openId);
            if (found) openModal(found.item, found.referentiel);
        });
    });
}

// ===== ÉTAPE 03 : PAR RÉFÉRENTIEL =====
function renderReferentiel(parReferentiel) {
    referentielContent.innerHTML = '';
    if (!parReferentiel || !parReferentiel.length) {
        referentielContent.innerHTML = '<div class="trace-card"><p style="color:var(--ink-2);">Aucun référentiel projeté pour cette saisie.</p></div>';
        return;
    }

    const lists = [
        { key: 'obligations_exigences', label: 'Obligations & exigences' },
        { key: 'recommandations_methodes', label: 'Recommandations & méthodes' },
        { key: 'risques_techniques_attaque', label: 'Risques & techniques d\'attaque' },
        { key: 'vulnerabilites', label: 'Vulnérabilités' },
        { key: 'dommages', label: 'Dommages' },
        { key: 'objectifs_controle', label: 'Objectifs de contrôle' },
        { key: 'mesures', label: 'Mesures' },
        { key: 'sanctions_echeances', label: 'Sanctions & échéances' },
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
                    <div class="referentiel-list">
                        <h4>${list.label} (${items.length})</h4>
                        ${items.map(item => renderItemRow(item, ref.referentiel)).join('')}
                    </div>
                `;
            } else {
                bodyHtml += `
                    <div class="compact-group">
                        <div class="compact-group-title">${list.label} (${items.length})</div>
                        <div class="compact-chips">
                            ${items.map(item => renderCompactChip(item, ref.referentiel)).join('')}
                        </div>
                    </div>
                `;
            }
        }

        if (totalCount === 0) continue;

        const block = document.createElement('div');
        block.className = 'referentiel-block';
        block.innerHTML = `
            <div class="referentiel-header">
                <div class="ref-header-left">
                    <span class="ref-dot" style="background:${refColor};width:9px;height:9px;"></span>
                    <strong>${escapeHtml(refLabel)}</strong>
                    <span class="referentiel-version">v${escapeHtml(ref.version)} · ${totalCount} élément${totalCount > 1 ? 's' : ''}</span>
                </div>
                <button type="button" class="ref-toggle-btn" data-ref="${escapeHtml(ref.referentiel)}">
                    ${isExpanded ? 'Vue compacte' : 'Vue détaillée'}
                </button>
            </div>
            <div class="referentiel-lists">${bodyHtml}</div>
        `;
        referentielContent.appendChild(block);
    }

    if (!referentielContent.children.length) {
        referentielContent.innerHTML = '<div class="trace-card"><p style="color:var(--ink-2);">Aucun élément ne correspond à ce filtre.</p></div>';
    }
}

function renderQuickRefineChips(inconnues) {
    const bar = document.getElementById('quick-refine-bar');
    if (!bar) return;
    const chips = [];
    if (inconnues.includes('role_acteur')) {
        chips.push({ label: '+ Rôle : Fournisseur', append: ' Nous sommes fournisseur du système.' });
        chips.push({ label: '+ Rôle : Déployeur', append: ' Nous sommes déployeur en interne.' });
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

function renderCompactChip(item, referentielName) {
    const shortLine = item.short_summary && item.short_summary !== item.title ? item.short_summary : '';
    const shortTitle = item.title.length > 74 ? item.title.slice(0, 71) + '…' : item.title;
    return `
        <button type="button" class="compact-chip item-row"
            data-item='${JSON.stringify(item).replace(/'/g, "&apos;")}'
            data-referentiel="${escapeHtml(referentielName)}">
            <span class="compact-chip-top">
                <span class="compact-chip-title">${escapeHtml(shortTitle)}</span>
            </span>
            ${shortLine ? `<span class="compact-chip-sub">${escapeHtml(shortLine)}</span>` : ''}
            <span class="chain-meta" style="margin-top:0.2rem;">
                <span>${escapeHtml(item.source_ref || '')}</span>
                ${renderTrustTag(item.badges)}
            </span>
        </button>
    `;
}

function renderItemRow(item, referentielName) {
    const badges = [];
    if (item.badges.force) badges.push(`<span class="tag">${escapeHtml(item.badges.force)}</span>`);
    badges.push(renderTrustTag(item.badges));
    if (item.source_ref) badges.push(`<span class="tag">${escapeHtml(item.source_ref)}</span>`);

    return `
        <div class="item-row item-row-full" tabindex="0" role="button" data-item='${JSON.stringify(item).replace(/'/g, "&apos;")}' data-referentiel="${escapeHtml(referentielName)}">
            <div class="item-main">
                <div class="item-title">${escapeHtml(item.title)}</div>
                <div class="item-relevance">${escapeHtml(item.short_summary || item.relevance_phrase)}</div>
                <div class="item-badges">${badges.join('')}</div>
            </div>
            <button type="button" class="btn-pourquoi" aria-label="Voir le chemin dans le graphe">Source</button>
        </div>
    `;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text ?? '';
    return div.innerHTML;
}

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
    if (row) {
        openModal(JSON.parse(row.dataset.item.replace(/&apos;/g, "'")), row.dataset.referentiel);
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

// ===== MODALE PROVENANCE =====
let currentModalItemId = null;

function openModal(item, referentiel) {
    currentModalItemId = item.id;
    const revFb = document.getElementById('review-feedback');
    if (revFb) revFb.textContent = '';
    document.getElementById('modal-title').textContent = item.title;

    const officialSub = document.getElementById('modal-official-sub');
    if (officialSub) {
        if (item.badges?.official_title) {
            officialSub.textContent = `Intitulé source : ${item.badges.official_title}`;
            officialSub.hidden = false;
        } else {
            officialSub.hidden = true;
        }
    }

    document.getElementById('modal-badges').innerHTML = `
        <span class="tag">${escapeHtml(REFERENTIEL_LABELS[referentiel] || referentiel)}</span>
        ${item.badges?.force ? `<span class="tag">${escapeHtml(item.badges.force)}</span>` : ''}
        ${renderTrustTag(item.badges)}
    `;
    document.getElementById('modal-relevance').textContent = item.relevance_phrase;
    document.getElementById('modal-excerpt').textContent = item.source_excerpt || 'Extrait non affiché (licence restrictive ou référence d\'indexation uniquement).';
    document.getElementById('modal-ref').textContent = `Réf. : ${item.source_ref || '—'}`;
    document.getElementById('modal-version').textContent = `Version : ${item.badges?.version || '—'}`;
    document.getElementById('modal-date').textContent = `Récupéré : ${(item.retrieved_at || '—').slice(0, 10)}`;

    const urlLink = document.getElementById('modal-url');
    if (item.source_url) {
        urlLink.href = item.source_url;
        urlLink.hidden = false;
    } else {
        urlLink.hidden = true;
    }
    document.getElementById('modal-status').textContent = `Statut : ${item.badges?.trust_label || item.review_status || '—'}`;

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

// ===== GRAPHE & TABS =====
function switchGraphView(view) {
    viewBtns.ontology.classList.toggle('active', view === 'ontology');
    viewBtns.detail.classList.toggle('active', view === 'detail');
    if (view === 'ontology') showOntologyView(currentGraphData);
    else showDetailView(currentGraphData);
}

function applyFamilyFilters() {
    const activeFamilies = Array.from(familyFilters).filter(cb => cb.checked).map(cb => cb.value);
    if (currentGraphData) updateGraph(currentGraphData, { families: activeFamilies });
}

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
}

async function openResourceModal(kind) {
    const modal = document.getElementById('resource-modal');
    const title = document.getElementById('resource-modal-title');
    const body = document.getElementById('resource-modal-body');
    if (!modal || !title || !body) return;

    title.textContent = kind === 'sources' ? 'Sources officielles & couverture' : 'Glossaire canonique (terminologie v4)';
    body.textContent = 'Chargement…';
    modal.showModal();

    try {
        if (kind === 'sources') {
            const r = await fetch(`${API_BASE}/sources`);
            const rows = await r.json();
            body.innerHTML = `<table class="resource-table">
                <thead><tr><th>Référentiel</th><th>Version</th><th>Statut</th><th>Chargé</th><th>Attendu</th></tr></thead>
                <tbody>${rows.map(s => `<tr>
                    <td><strong>${escapeHtml(REFERENTIEL_LABELS[s.source_id] || s.source_id)}</strong><br><small style="color:var(--ink-3);font-family:var(--font-mono);">${escapeHtml(s.source_id)}</small></td>
                    <td style="font-family:var(--font-mono);font-size:0.75rem;">${escapeHtml(s.version)}</td>
                    <td><span class="tag ${s.status === 'loaded' ? 'tag-validated' : 'tag-inferred'}">${escapeHtml(s.status)}</span></td>
                    <td style="font-family:var(--font-mono);"><strong>${s.loaded_count}</strong></td>
                    <td style="color:var(--ink-3);font-size:0.76rem;">${escapeHtml(s.expected_count)}</td>
                </tr>`).join('')}</tbody>
            </table>`;
        } else {
            const r = await fetch(`${API_BASE}/glossary`);
            const items = await r.json();
            body.innerHTML = items.map(g => `<div style="margin-bottom:0.8rem;padding-bottom:0.7rem;border-bottom:1px solid var(--border);">
                <strong>${escapeHtml(g.label_fr)}</strong> ${g.label_en ? `<em style="color:var(--ink-3);">(${escapeHtml(g.label_en)})</em>` : ''}
                <code style="font-family:var(--font-mono);font-size:0.7rem;color:var(--ink-3);margin-left:0.4rem;">${escapeHtml(g.id)}</code>
                <div style="font-size:0.82rem;color:var(--ink-2);margin-top:0.2rem;">${escapeHtml(g.definition || '')}</div>
            </div>`).join('');
        }
    } catch {
        body.textContent = 'Erreur lors du chargement.';
    }
}

// ===== INSPECTEUR DE GRAPHE =====
function resetGraphDetailPanel() {
    const panel = document.getElementById('graph-detail-panel');
    if (!panel) return;
    panel.innerHTML = `
        <div class="inspector-empty">
            <strong>Inspecteur de liaisons</strong>
            <p>Cliquez sur un compteur entre deux familles (ex. Volet Défense → Volet Attaque) ou sur une famille pour afficher les relations exactes et leur référentiel source.</p>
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
            return `<button type="button" class="${cls}" data-ref-filter="${escapeHtml(refId)}"><span class="ref-dot" style="background:${col};"></span>${escapeHtml(lbl)} (${cnt})</button>`;
        }).join('');

    const cardsHtml = filtered.map(e => {
        const col = REFERENTIEL_COLORS[e.referentiel] || '#475569';
        const lbl = REFERENTIEL_LABELS[e.referentiel] || e.referentiel;
        return `
            <div class="edge-detail-card" data-src-id="${escapeHtml(e.source)}" data-tgt-id="${escapeHtml(e.target)}">
                <div class="edge-detail-meta">
                    <span class="ref-dot" style="background:${col};"></span>
                    <span style="font-size:0.72rem;font-weight:600;color:var(--ink-1);">${escapeHtml(lbl)}</span>
                    <span class="edge-detail-rel">${escapeHtml(e.type)}</span>
                </div>
                <div class="edge-detail-nodes">
                    ${escapeHtml(e.sourceLabel)} <span style="color:var(--ink-3);">→</span> ${escapeHtml(e.targetLabel)}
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
        <div class="edge-detail-list">${cardsHtml || '<p style="font-size:0.82rem;color:var(--ink-3);">Aucun lien pour ce filtre.</p>'}</div>
    `;

    panel.querySelectorAll('[data-ref-filter]').forEach(btn => {
        btn.addEventListener('click', () => {
            const r = btn.dataset.refFilter;
            renderEdgeDetailPanel(edgeData, activeRefFilter === r ? null : r);
        });
    });
    panel.querySelector('#clear-ref-filter')?.addEventListener('click', () => renderEdgeDetailPanel(edgeData, null));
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
            return `<button type="button" class="${cls}" data-ref-filter="${escapeHtml(refId)}"><span class="ref-dot" style="background:${col};"></span>${escapeHtml(lbl)} (${cnt})</button>`;
        }).join('');

    const cardsHtml = filtered.map(n => {
        const refId = n.source_id || 'terminologie-v0.1';
        const col = REFERENTIEL_COLORS[refId] || '#475569';
        const lbl = REFERENTIEL_LABELS[refId] || refId;
        return `
            <div class="edge-detail-card" data-node-id="${escapeHtml(n.id)}">
                <div class="edge-detail-meta">
                    <span class="ref-dot" style="background:${col};"></span>
                    <span style="font-size:0.72rem;font-weight:600;color:var(--ink-1);">${escapeHtml(lbl)}</span>
                    <span class="edge-detail-rel">${escapeHtml(n.kind)}</span>
                </div>
                <div class="edge-detail-nodes">${escapeHtml(n.label)}</div>
            </div>
        `;
    }).join('');

    panel.innerHTML = `
        <div class="graph-detail-header">
            <h4>Famille ${escapeHtml(famLabel)} (${filtered.length})</h4>
            ${activeRefFilter ? '<button type="button" class="ref-toggle-btn" id="clear-ref-filter">Tous</button>' : ''}
        </div>
        <div class="ref-filter-bar">${pillsHtml}</div>
        <div class="edge-detail-list">${cardsHtml || '<p style="font-size:0.82rem;color:var(--ink-3);">Aucun nœud dans cette famille.</p>'}</div>
    `;

    panel.querySelectorAll('[data-ref-filter]').forEach(btn => {
        btn.addEventListener('click', () => {
            const r = btn.dataset.refFilter;
            renderFamilyDetailPanel(famData, activeRefFilter === r ? null : r);
        });
    });
    panel.querySelector('#clear-ref-filter')?.addEventListener('click', () => renderFamilyDetailPanel(famData, null));
    panel.querySelectorAll('.edge-detail-card').forEach(card => {
        card.addEventListener('click', () => {
            const found = itemsById.get(card.dataset.nodeId);
            if (found) openModal(found.item, found.referentiel);
        });
    });
}

function renderLegend(graphData) {
    const legend = document.getElementById('graph-legend');
    if (!legend || !graphData) return;
    const refsPresent = new Set();
    for (const n of graphData.nodes || []) { if (n.source_id) refsPresent.add(n.source_id); }
    for (const e of graphData.edges || []) { if (e.source_id) refsPresent.add(e.source_id); }
    legend.innerHTML = Array.from(refsPresent).sort().map(refId => {
        const col = REFERENTIEL_COLORS[refId] || '#475569';
        const lbl = REFERENTIEL_LABELS[refId] || refId;
        return `<span class="legend-item"><span class="legend-color" style="background:${col}"></span>${escapeHtml(lbl)}</span>`;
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
        document.getElementById('modal-status').textContent = 'Statut : Validé humain';
        if (fb) fb.textContent = 'Enregistré dans human_reviews.yaml';
    } catch {
        if (fb) fb.textContent = 'Impossible d\'enregistrer la revue.';
    }
}

// ===== EXPORTS (CSV JIRA / MARKDOWN / JSON) =====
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

function exportCsv() {
    if (!currentAnalysis) return;
    const rows = [
        ['Priorite', 'Couche', 'Proprietaire', 'Statut_Gap', 'Action', 'Referentiel', 'Reference', 'Critere_Acceptation'],
    ];
    const esc = v => `"${String(v ?? '').replace(/"/g, '""')}"`;
    for (const layer of currentAnalysis.technical_playbook || []) {
        for (const act of layer.actions || []) {
            rows.push([
                act.priority || 'P2',
                layer.layer,
                act.owner || '',
                implementedMeasures.has(act.id) ? 'En place' : 'A faire',
                act.title,
                REFERENTIEL_LABELS[act.referentiel] || act.referentiel,
                act.source_ref || '',
                act.acceptance_criterion || '',
            ]);
        }
    }
    const csv = '\uFEFF' + rows.map(r => r.map(esc).join(',')).join('\n');
    downloadFile('cartographe-plan-action.csv', csv, 'text/csv;charset=utf-8');
}

function exportMarkdown() {
    if (!currentAnalysis) return;
    const a = currentAnalysis;
    const exec = a.executive_summary || {};
    const lines = [
        '# Dossier d\'analyse Cartographe — IA × Cyber',
        '',
        '> **Aide à l\'analyse, pas un avis juridique.**',
        '',
        '## Synthèse exécutive',
        exec.llm_brief?.en_bref || a.summary || '',
        '',
        `- Rôle détecté : ${exec.role || 'Non précisé'}`,
        `- Qualification indicative : ${exec.qualification_hint || '—'}`,
        `- Couverture : ${a.coverage.exact} reconnu(s), ${a.coverage.approx} approximé(s), ${a.coverage.non_couvert} non couvert(s)`,
        '',
    ];
    if (a.attack_chains?.length) {
        lines.push('## Chaînes d\'attaque et contre-mesures', '');
        for (const c of a.attack_chains) {
            const bars = (c.barriers || []).map(b => `${b.title} (${b.priority}, ${b.owner})`).join(' ; ');
            lines.push(`- **${c.surface}** → ${c.threat?.title || ''} → *Barrières :* ${bars || '—'}`);
        }
        lines.push('');
    }
    const allActions = (a.technical_playbook || []).flatMap(l => (l.actions || []).map(x => ({ ...x, _layer: l.layer })));
    if (allActions.length) {
        const done = allActions.filter(x => implementedMeasures.has(x.id));
        const todo = allActions.filter(x => !implementedMeasures.has(x.id));
        lines.push(`## Plan d'action exécutable (${done.length}/${allActions.length} en place)`, '');
        lines.push('### À mettre en œuvre', '');
        for (const x of todo) {
            lines.push(`- [ ] **[${x.priority}]** ${x.title} — *${x.owner}* (${REFERENTIEL_LABELS[x.referentiel] || x.referentiel}) — Critère : ${x.acceptance_criterion}`);
        }
        if (done.length) {
            lines.push('', '### Déjà en place', '');
            for (const x of done) {
                lines.push(`- [x] **[${x.priority}]** ${x.title} (${REFERENTIEL_LABELS[x.referentiel] || x.referentiel})`);
            }
        }
    }
    downloadFile('cartographe-analyse.md', lines.join('\n') + '\n', 'text/markdown;charset=utf-8');
}

// ===== ÉTAPE 04 : PLAYBOOK EXÉCUTABLE (RACI + P0/P1/P2 + GAP) =====
function renderTechnicalPlaybook(playbook) {
    const container = document.getElementById('playbook-content');
    const gapBar = document.getElementById('gap-summary-bar');
    if (!container || !gapBar) return;

    const allActions = playbook.flatMap(l => l.actions || []);
    const total = allActions.length;
    const done = allActions.filter(a => implementedMeasures.has(a.id)).length;
    const p0Remaining = allActions.filter(a => a.priority === 'P0' && !implementedMeasures.has(a.id)).length;
    const pct = total ? Math.round((done / total) * 100) : 0;

    gapBar.innerHTML = `
        <div>
            <strong>Avancement Gap Analysis :</strong>
            <strong>${done} / ${total}</strong> mesures en place
            · <strong>${p0Remaining}</strong> action${p0Remaining > 1 ? 's' : ''} P0 restante${p0Remaining > 1 ? 's' : ''}
        </div>
        <div style="display:flex;align-items:center;gap:0.65rem;">
            <div class="gap-progress"><div class="gap-progress-fill" style="width:${pct}%;"></div></div>
            <span style="font-family:var(--font-mono);font-size:0.75rem;color:var(--ink-1);">${pct}%</span>
        </div>
    `;

    const filteredLayers = playbook
        .map(layer => ({
            ...layer,
            actions: (layer.actions || []).filter(a =>
                (activePrioFilter === 'all' || a.priority === activePrioFilter) &&
                (activeOwnerFilter === 'all' || a.owner === activeOwnerFilter)
            ),
        }))
        .filter(layer => layer.actions.length > 0);

    if (!filteredLayers.length) {
        container.innerHTML = '<div class="trace-card"><p style="color:var(--ink-2);">Aucune mesure ne correspond aux filtres sélectionnés.</p></div>';
        return;
    }

    container.innerHTML = filteredLayers.map(layer => `
        <div class="playbook-card">
            <div class="playbook-card-header">
                <h4>${escapeHtml(layer.layer)} (${layer.actions.length})</h4>
                <p>${escapeHtml(layer.focus)}</p>
            </div>
            <div class="playbook-actions">
                ${layer.actions.map(act => {
                    const col = REFERENTIEL_COLORS[act.referentiel] || '#475569';
                    const lbl = REFERENTIEL_LABELS[act.referentiel] || act.referentiel;
                    const checked = implementedMeasures.has(act.id);
                    return `
                        <div class="playbook-action ${checked ? 'implemented' : ''}">
                            <input type="checkbox" class="gap-check" data-gap-id="${escapeHtml(act.id)}" ${checked ? 'checked' : ''} title="Marquer comme déjà en place">
                            <div class="pb-body" data-pb-id="${escapeHtml(act.id)}">
                                <div class="pb-header-row">
                                    <span class="pb-title">${escapeHtml(act.title)}</span>
                                    <div class="pb-tags">
                                        ${renderPrioTag(act.priority, act.priority_label)}
                                        <span class="tag tag-owner">${escapeHtml(act.owner || '')}</span>
                                    </div>
                                </div>
                                <div class="pb-sub">${escapeHtml(act.short_summary)}</div>
                                ${act.acceptance_criterion ? `<div class="pb-criterion"><strong>Critère</strong>${escapeHtml(act.acceptance_criterion)}</div>` : ''}
                                <div class="pb-meta-line">
                                    <span style="display:inline-flex;align-items:center;gap:0.35rem;"><span class="ref-dot" style="background:${col};"></span>${escapeHtml(lbl)} · ${escapeHtml(act.source_ref || '')}</span>
                                    ${(act.covered_referentiels?.length || 0) >= 2 ? `<span>· Effet levier : ${act.covered_referentiels.length} référentiels</span>` : ''}
                                </div>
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
            if (currentAnalysis) renderDecisionCockpit(currentAnalysis, { keepWhatIf: true });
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

// ===== ÉTAPE 05 : DOSSIER =====
function renderDossierPanel() {
    const box = document.getElementById('dossier-preview');
    if (!box || !currentAnalysis) return;
    const a = currentAnalysis;
    const exec = a.executive_summary || {};
    const allActions = (a.technical_playbook || []).flatMap(l => l.actions || []);
    const done = allActions.filter(x => implementedMeasures.has(x.id));
    const todo = allActions.filter(x => !implementedMeasures.has(x.id));
    const p0Todo = todo.filter(x => x.priority === 'P0').length;
    const pct = allActions.length ? Math.round((done.length / allActions.length) * 100) : 0;

    box.innerHTML = `
        <div class="dossier-hero">
            <div>
                <h3>Dossier d'analyse prêt pour revue d'architecture ou CODIR</h3>
                <p style="font-size:0.82rem;color:var(--ink-2);">Regroupe synthèse exécutive, chaînes d'attaque, obligations, plan d'action RACI (P0–P2) et avancement Gap Analysis.</p>
            </div>
            <div class="dossier-actions">
                <button type="button" id="btn-print-dossier" class="btn-primary">Ouvrir le dossier imprimable (PDF)</button>
                <button type="button" id="btn-dossier-csv" class="btn-secondary">CSV (Jira)</button>
                <button type="button" id="btn-dossier-md" class="btn-secondary">Markdown</button>
                <button type="button" id="btn-dossier-json" class="btn-secondary">JSON</button>
            </div>
        </div>
        <div class="dossier-kpis">
            <div class="dossier-kpi"><strong>${a.par_referentiel?.length || 0}</strong><span>Référentiels concernés</span></div>
            <div class="dossier-kpi"><strong>${done.length} / ${allActions.length}</strong><span>Mesures en place (${pct}%)</span></div>
            <div class="dossier-kpi"><strong>${p0Todo}</strong><span>Actions P0 bloquantes</span></div>
            <div class="dossier-kpi"><strong>${escapeHtml(exec.role || 'Non précisé')}</strong><span>Rôle détecté</span></div>
        </div>
        <div class="dossier-lists">
            <div class="dossier-box">
                <h4>Déjà en place (${done.length})</h4>
                ${done.length ? `<ul>${done.map(x => `<li><strong>${escapeHtml(x.title)}</strong> <span style="color:var(--ink-3);">(${escapeHtml(REFERENTIEL_LABELS[x.referentiel] || x.referentiel)})</span></li>`).join('')}</ul>` : '<p style="font-size:0.8rem;color:var(--ink-3);">Cochez vos mesures existantes à l\'étape 04 pour les voir apparaître ici.</p>'}
            </div>
            <div class="dossier-box">
                <h4>Reste à faire prioritaire (${todo.length})</h4>
                ${todo.length ? `<ul>${todo.slice(0, 12).map(x => `<li><strong>[${escapeHtml(x.priority)}]</strong> ${escapeHtml(x.title)} <span style="color:var(--ink-3);">· ${escapeHtml(x.owner || '')}</span></li>`).join('')}</ul>` : '<p style="font-size:0.8rem;color:var(--ok-ink);">Toutes les mesures listées sont cochées.</p>'}
            </div>
        </div>
    `;

    box.querySelector('#btn-print-dossier')?.addEventListener('click', openPrintableDossier);
    box.querySelector('#btn-dossier-csv')?.addEventListener('click', exportCsv);
    box.querySelector('#btn-dossier-md')?.addEventListener('click', exportMarkdown);
    box.querySelector('#btn-dossier-json')?.addEventListener('click', exportJson);
}

function openPrintableDossier() {
    if (!currentAnalysis) return;
    const a = currentAnalysis;
    const exec = a.executive_summary || {};
    const brief = exec.llm_brief || {};
    const allActions = (a.technical_playbook || []).flatMap(l => l.actions || []);
    const done = allActions.filter(x => implementedMeasures.has(x.id));
    const todo = allActions.filter(x => !implementedMeasures.has(x.id));
    const pct = allActions.length ? Math.round((done.length / allActions.length) * 100) : 0;
    const now = new Date().toLocaleDateString('fr-FR', { day: '2-digit', month: 'long', year: 'numeric' });

    const html = `<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><title>Dossier d'analyse Cartographe</title>
    <style>
      body{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text",sans-serif;color:#111214;max-width:920px;margin:2.5rem auto;padding:0 1.5rem;line-height:1.55;font-size:13.5px;}
      header{border-bottom:2px solid #111214;padding-bottom:1rem;margin-bottom:1.5rem;display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:1rem;}
      h1{margin:0;font-family:"Iowan Old Style",Georgia,serif;font-size:1.7rem;font-weight:500;}
      .disc{border:1px solid #D6D5CE;background:#F9F9F7;color:#4B4E56;padding:0.25rem 0.6rem;border-radius:3px;font-size:0.75rem;font-weight:500;}
      .print-btn{background:#111214;color:#fff;border:none;padding:0.45rem 0.9rem;border-radius:4px;cursor:pointer;font-size:0.8rem;font-weight:500;}
      .kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:0.75rem;margin-bottom:1.5rem;}
      .kpi{border:1px solid #E5E4DF;border-radius:4px;padding:0.75rem;background:#FAFAF9;}
      .kpi strong{display:block;font-size:1.15rem;font-family:ui-monospace,Menlo,monospace;}
      .kpi span{font-size:0.74rem;color:#4B4E56;}
      .lead{font-family:"Iowan Old Style",Georgia,serif;font-size:1.08rem;margin:0 0 1rem;padding:0.85rem 1rem;border-left:2px solid #111214;background:#FAFAF9;}
      h2{font-family:ui-monospace,Menlo,monospace;font-size:0.75rem;text-transform:uppercase;letter-spacing:0.06em;color:#4B4E56;border-bottom:1px solid #E5E4DF;padding-bottom:0.35rem;margin-top:1.75rem;}
      table{width:100%;border-collapse:collapse;margin-top:0.65rem;font-size:0.84rem;}
      th,td{text-align:left;padding:0.5rem 0.6rem;border-bottom:1px solid #E5E4DF;vertical-align:top;}
      th{font-family:ui-monospace,Menlo,monospace;font-size:0.69rem;text-transform:uppercase;color:#7A7D85;}
      .tag{display:inline-block;font-family:ui-monospace,Menlo,monospace;font-size:0.7rem;padding:0.08rem 0.35rem;border:1px solid #D6D5CE;border-radius:3px;background:#F2F1EE;}
      @media print{.print-btn{display:none;} body{margin:0.5cm auto;}}
    </style></head><body>
    <header>
      <div><h1>Dossier d'analyse IA × Cyber</h1><div style="color:#4B4E56;font-size:0.8rem;margin-top:0.2rem;">Cartographe · Généré le ${escapeHtml(now)}</div></div>
      <div style="display:flex;gap:0.6rem;align-items:center;"><span class="disc">Aide à l'analyse, pas un avis juridique</span><button class="print-btn" onclick="window.print()">Imprimer / PDF</button></div>
    </header>
    <div class="kpis">
      <div class="kpi"><strong>${escapeHtml(exec.role || 'Non précisé')}</strong><span>Rôle détecté</span></div>
      <div class="kpi"><strong>${a.par_referentiel?.length || 0}</strong><span>Référentiels projetés</span></div>
      <div class="kpi"><strong>${done.length}/${allActions.length} (${pct}%)</strong><span>Mesures en place</span></div>
      <div class="kpi"><strong>${todo.filter(x => x.priority === 'P0').length}</strong><span>Actions P0 bloquantes</span></div>
    </div>
    ${brief.en_bref ? `<p class="lead">${escapeHtml(brief.en_bref)}</p>` : ''}
    <p><strong>Qualification indicative (non juridique) :</strong> ${escapeHtml(exec.qualification_hint || '—')}</p>
    ${a.attack_chains?.length ? `<h2>Chaînes d'attaque et barrières</h2>
    <table><thead><tr><th>Surface</th><th>Menace / Risque</th><th>Barrières prioritaires</th></tr></thead><tbody>
      ${a.attack_chains.map(c => `<tr><td><strong>${escapeHtml(c.surface)}</strong></td><td>${escapeHtml(c.threat?.title || '')}</td><td>${(c.barriers || []).map(b => `${escapeHtml(b.title)} <span class="tag">${escapeHtml(b.priority)}</span>`).join('<br>')}</td></tr>`).join('')}
    </tbody></table>` : ''}
    <h2>Plan d'action restant (${todo.length})</h2>
    <table><thead><tr><th>Priorité</th><th>Propriétaire</th><th>Mesure</th><th>Critère d'acceptation</th></tr></thead><tbody>
      ${todo.map(x => `<tr><td><span class="tag">${escapeHtml(x.priority)}</span></td><td>${escapeHtml(x.owner || '')}</td><td><strong>${escapeHtml(x.title)}</strong><br><small style="color:#4B4E56;">${escapeHtml(REFERENTIEL_LABELS[x.referentiel] || x.referentiel)} · ${escapeHtml(x.source_ref || '')}</small></td><td>${escapeHtml(x.acceptance_criterion || '')}</td></tr>`).join('') || '<tr><td colspan="4">Toutes les mesures listées sont cochées comme en place.</td></tr>'}
    </tbody></table>
    <h2>Obligations &amp; sanctions principales</h2>
    <table><thead><tr><th>Référentiel</th><th>Référence</th><th>Intitulé</th></tr></thead><tbody>
      ${[...(exec.top_obligations || []), ...(exec.top_sanctions || [])].map(x => `<tr><td>${escapeHtml(REFERENTIEL_LABELS[x.referentiel] || x.referentiel)}</td><td><span class="tag">${escapeHtml(x.source_ref || '')}</span></td><td>${escapeHtml(x.title)}</td></tr>`).join('') || '<tr><td colspan="3">Aucune obligation directe remontée.</td></tr>'}
    </tbody></table>
    </body></html>`;

    const w = window.open('', '_blank');
    if (w) {
        w.document.open();
        w.document.write(html);
        w.document.close();
    }
}

// ===== MODE DIFF A -> B =====
async function runDiffAnalysis(textBefore) {
    const afterEl = document.getElementById('input-text-after');
    const textAfter = (afterEl?.value || '').trim();
    if (!textAfter) {
        inputError.textContent = 'Veuillez saisir une architecture cible (B) pour calculer le delta.';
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
                    depth: parseInt(document.getElementById('opt-depth').value, 10),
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
        btnAnalyze.querySelector('.btn-text').textContent = 'Comparer A → B';
        btnAnalyze.querySelector('.btn-loader').hidden = true;
    }
}

function renderDiffResults(diff) {
    const box = document.getElementById('diff-results');
    if (!box) return;
    const renderCol = (title, items) => `
        <div class="diff-col">
            <h4>${escapeHtml(title)} (+${items.length})</h4>
            ${items.length ? items.slice(0, 8).map(it => {
                const col = REFERENTIEL_COLORS[it.referentiel] || '#475569';
                const lbl = REFERENTIEL_LABELS[it.referentiel] || it.referentiel;
                return `<div class="diff-item">
                    <strong>${escapeHtml(it.title)}</strong>
                    <small style="display:inline-flex;align-items:center;gap:0.35rem;margin-top:0.2rem;"><span class="ref-dot" style="background:${col};"></span>${escapeHtml(lbl)} · ${escapeHtml(it.source_ref || '')}</small>
                </div>`;
            }).join('') : '<p style="font-size:0.78rem;color:var(--ink-3);">Aucun nouvel élément</p>'}
        </div>
    `;
    box.innerHTML = `
        <div class="diff-headline">${escapeHtml(diff.delta_headline)}</div>
        <div class="diff-grid">
            ${renderCol('Nouveaux risques & attaques', diff.added_risks || [])}
            ${renderCol('Nouvelles obligations', diff.added_obligations || [])}
            ${renderCol('Nouvelles mesures requises', diff.added_measures || [])}
            ${renderCol('Nouvelles sanctions / jalons', diff.added_sanctions || [])}
        </div>
    `;
    box.hidden = false;
}

// ===== ANCHORS =====
function renderAnchors(entities) {
    const container = document.getElementById('reasoning-anchors');
    if (!container) return;
    container.innerHTML = entities.map(e => {
        const cls = e.anchor_status === 'exact' ? 'tag-validated' : e.anchor_status === 'approx' ? 'tag-inferred' : 'tag-p0';
        const lbl = e.anchor_status === 'exact' ? 'Exact' : e.anchor_status === 'approx' ? 'Approx.' : 'Non couvert';
        return `
            <div class="anchor-item">
                <span>${escapeHtml(e.text)}</span>
                <span class="tag ${cls}">${lbl}</span>
                ${e.concept_label ? `<span style="color:var(--ink-3);font-size:0.74rem;">→ ${escapeHtml(e.concept_label)}</span>` : ''}
            </div>
        `;
    }).join('');
}
