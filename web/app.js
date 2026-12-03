// web/app.js — Cartographe (Interface conversationnelle épurée façon Claude + Graphe décisionnel utile)
// Modules ES, sans bundler, Cytoscape.js vendoré

import {
    renderDecisionGraph,
    renderReferentielSpiderGraph,
    renderFullGraph,
    highlightDecisionScenario,
    filterReferentielsForMode,
    COMPLIANCE_REFERENTIELS,
    RISK_REFERENTIELS,
    REFERENTIEL_COLORS,
    REFERENTIEL_LABELS,
} from './graph.js';

const API_BASE = '/v1';

// ===== ÉTAT DE SESSION (EN RAM UNIQUEMENT — R8) =====
let activeBaseText = '';
let currentAnalysis = null;
let mainTurnEl = null;
let itemsById = new Map();
let chatHistory = []; // [{ role: 'user'|'assistant', content: string }]
let isBusy = false;
let currentCy = null;
let attachedDoc = null; // { filename, kind, pages_or_slides, extracted_text }

// ===== DOM =====
const welcomeView = document.getElementById('welcome-view');
const conversationView = document.getElementById('conversation-view');
const chatThread = document.getElementById('chat-thread');
const inputText = document.getElementById('input-text');
const btnAnalyze = document.getElementById('btn-analyze');
const inputError = document.getElementById('input-error');
const btnNewChat = document.getElementById('btn-new-chat');
const itemModal = document.getElementById('item-modal');
const qaModal = document.getElementById('qa-modal');
const qaInput = document.getElementById('qa-input');
const btnQaSend = document.getElementById('btn-qa-send');
const qaAnswerWrap = document.getElementById('qa-answer-wrap');
const qaAnswerBody = document.getElementById('qa-answer-body');
const qaAnswerMeta = document.getElementById('qa-answer-meta');
const docFileInput = document.getElementById('doc-file-input');
const btnAttachDoc = document.getElementById('btn-attach-doc');
const attachedDocPill = document.getElementById('attached-doc-pill');
const attachedDocLabel = document.getElementById('attached-doc-label');
const btnRemoveDoc = document.getElementById('btn-remove-doc');

function updateAnalyzeButtonState() {
    const len = inputText.value.trim().length;
    const hasContent = len > 0 || Boolean(attachedDoc);
    btnAnalyze.disabled = !hasContent || len > 8000 || isBusy;
}

function buildCombinedInput(userTyped) {
    const clean = (userTyped || '').trim();
    if (!attachedDoc) return clean;
    const header = `[Support d'architecture joint : ${attachedDoc.filename} — ${attachedDoc.kind}]`;
    const combined = clean ? `${clean}\n\n${header}\n${attachedDoc.extracted_text}` : `${header}\n${attachedDoc.extracted_text}`;
    return combined.slice(0, 7950);
}

async function handleDocFileSelected(file) {
    if (!file) return;
    inputError.hidden = true;
    btnAttachDoc.disabled = true;
    const prevLbl = btnAttachDoc.textContent;
    btnAttachDoc.textContent = 'Lecture en RAM…';
    try {
        const b64 = await new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => {
                const res = String(reader.result || '');
                resolve(res.includes(',') ? res.split(',')[1] : res);
            };
            reader.onerror = () => reject(new Error('Impossible de lire le fichier.'));
            reader.readAsDataURL(file);
        });
        const resp = await fetch(`${API_BASE}/extract-doc`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ filename: file.name, content_base64: b64 }),
        });
        const data = await resp.json().catch(() => ({}));
        if (!resp.ok) throw new Error(data.detail || 'Format non pris en charge.');
        attachedDoc = data;
        const unit = data.filename.toLowerCase().endsWith('.pptx') ? 'slide(s)' : 'page(s)';
        attachedDocLabel.textContent = `${data.filename} · ${data.kind} (${data.pages_or_slides} ${unit} extrait(s) en RAM)`;
        attachedDocPill.hidden = false;
        updateAnalyzeButtonState();
    } catch (err) {
        attachedDoc = null;
        attachedDocPill.hidden = true;
        inputError.textContent = err.message;
        inputError.hidden = false;
    } finally {
        btnAttachDoc.disabled = false;
        btnAttachDoc.textContent = prevLbl;
        docFileInput.value = '';
    }
}

// ===== INIT =====
document.addEventListener('DOMContentLoaded', () => {
    setupListeners();
    inputText?.focus();
});

function setupListeners() {
    inputText.addEventListener('input', () => {
        updateAnalyzeButtonState();
        inputError.hidden = true;
    });
    inputText.addEventListener('keydown', e => {
        if ((e.metaKey || e.ctrlKey || !e.shiftKey) && e.key === 'Enter' && !btnAnalyze.disabled) {
            e.preventDefault();
            startNewAnalysis(buildCombinedInput(inputText.value), inputText.value.trim());
        }
    });
    btnAnalyze.addEventListener('click', () => startNewAnalysis(buildCombinedInput(inputText.value), inputText.value.trim()));

    btnAttachDoc?.addEventListener('click', () => docFileInput?.click());
    docFileInput?.addEventListener('change', () => {
        if (docFileInput.files?.[0]) handleDocFileSelected(docFileInput.files[0]);
    });
    btnRemoveDoc?.addEventListener('click', () => {
        attachedDoc = null;
        attachedDocPill.hidden = true;
        updateAnalyzeButtonState();
    });

    // Modale Question / CODIR à la demande
    const closeQa = () => qaModal?.close();
    document.getElementById('qa-modal-close')?.addEventListener('click', closeQa);
    qaModal?.addEventListener('click', e => { if (e.target === qaModal) closeQa(); });
    qaInput?.addEventListener('input', () => {
        if (btnQaSend) btnQaSend.disabled = qaInput.value.trim().length === 0 || isBusy;
    });
    qaInput?.addEventListener('keydown', e => {
        if (e.key === 'Enter' && !e.shiftKey && btnQaSend && !btnQaSend.disabled) {
            e.preventDefault();
            askModalQuestion(qaInput.value.trim());
        }
    });
    btnQaSend?.addEventListener('click', () => askModalQuestion(qaInput?.value.trim() || ''));
    document.querySelectorAll('.qa-quick-btn[data-qa-prompt]').forEach(btn => {
        btn.addEventListener('click', () => {
            const q = btn.dataset.qaPrompt || '';
            if (qaInput) qaInput.value = q;
            if (btnQaSend) btnQaSend.disabled = false;
            askModalQuestion(q);
        });
    });

    // Nouvelle analyse / Brand reset
    const resetHome = () => {
        if (currentCy) { currentCy.destroy(); currentCy = null; }
        activeBaseText = '';
        currentAnalysis = null;
        attachedDoc = null;
        if (attachedDocPill) attachedDocPill.hidden = true;
        chatHistory = [];
        chatThread.innerHTML = '';
        welcomeView.hidden = false;
        conversationView.hidden = true;
        btnNewChat.hidden = true;
        inputText.value = '';
        updateAnalyzeButtonState();
        inputText.focus();
    };
    btnNewChat?.addEventListener('click', resetHome);
    const brandReset = document.getElementById('brand-reset');
    brandReset?.addEventListener('click', resetHome);
    brandReset?.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); resetHome(); }
    });

    // Modales
    itemModal.querySelector('.modal-close')?.addEventListener('click', () => itemModal.close());
    itemModal.addEventListener('click', e => { if (e.target === itemModal) itemModal.close(); });
    const resModal = document.getElementById('resource-modal');
    document.getElementById('resource-modal-close')?.addEventListener('click', () => resModal.close());
    resModal?.addEventListener('click', e => { if (e.target === resModal) resModal.close(); });
    document.getElementById('nav-sources')?.addEventListener('click', openSourcesModal);
    document.getElementById('btn-validate-item')?.addEventListener('click', validateCurrentModalItem);
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape') { itemModal.close(); resModal?.close(); qaModal?.close(); }
    });
}

// ===== 1. NOUVELLE ANALYSE =====
async function startNewAnalysis(text, displayPrompt = null) {
    if (!text || isBusy) return;
    isBusy = true;
    btnAnalyze.disabled = true;
    inputError.hidden = true;

    activeBaseText = text;
    const bubbleText = displayPrompt
        ? (attachedDoc ? `${displayPrompt}\n📎 ${attachedDoc.filename} (${attachedDoc.kind})` : displayPrompt)
        : (attachedDoc ? `📎 ${attachedDoc.filename} (${attachedDoc.kind})` : text);
    chatHistory = [{ role: 'user', content: bubbleText }];

    // Basculer immédiatement sur la vue conversation (l'écran d'accueil disparaît complètement)
    welcomeView.hidden = true;
    conversationView.hidden = false;
    btnNewChat.hidden = false;
    chatThread.innerHTML = '';
    window.scrollTo({ top: 0, behavior: 'instant' });

    appendUserBubble(bubbleText);

    const turnEl = document.createElement('article');
    turnEl.className = 'assistant-turn';
    turnEl.innerHTML = `<div class="turn-loading">Analyse du graphe officiel en cours…</div>`;
    chatThread.appendChild(turnEl);
    mainTurnEl = turnEl;

    const reqOptions = { depth: 2, include_unreviewed: true, include_brief: false, language: 'fr' };

    try {
        // Étape 1 : moteur ontologique + scénarios de risque (~90 ms)
        const resp = await fetch(`${API_BASE}/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text, options: reqOptions }),
        });
        if (!resp.ok) {
            const err = await resp.json().catch(() => ({}));
            throw new Error(err.detail || 'Erreur lors de l\'analyse');
        }
        currentAnalysis = await resp.json();
        indexAnalysisItems(currentAnalysis);

        // Hors périmètre : réponse simple et honnête
        if (currentAnalysis.situation?.contexte?.out_of_scope || !currentAnalysis.par_referentiel?.length) {
            turnEl.innerHTML = `
                <div class="prose-block">
                    <p>${escapeHtml(currentAnalysis.summary)}</p>
                </div>
            `;
            isBusy = false;
            return;
        }

        // Afficher immédiatement la vue 1 · L'essentiel (synthèse LLM streamée) puis précharger en silence le niveau 2 et les pancartes
        renderMainAnalysisTurn(turnEl, currentAnalysis, null, 'summary');

        const bgPayload = { text, options: reqOptions };
        const activeRef = currentAnalysis;
        fetchExecutiveSummary(turnEl, bgPayload, activeRef).finally(() => {
            if (activeRef !== currentAnalysis) return;
            let secondaryBg = Promise.resolve();
            if (activeRef._activeMode === 'compliance_audit' && !activeRef._refSummaries) {
                secondaryBg = fetchReferentielSummaries(turnEl, bgPayload, activeRef);
            } else if ((activeRef.risk_scenarios || []).length && !activeRef._scenarioNarratives) {
                secondaryBg = fetchScenarioNarratives(turnEl, bgPayload, activeRef);
            }
            secondaryBg.finally(() => prefetchVisibleNodeSummaries(activeRef));
        });
    } catch (err) {
        turnEl.innerHTML = `<div class="error-banner">${escapeHtml(err.message)}</div>`;
    } finally {
        isBusy = false;
        updateAnalyzeButtonState();
    }
}

function applyScenarioNarrativesToDom(turnEl, narratives) {
    if (!narratives) return;
    Object.entries(narratives).forEach(([sid, n]) => {
        const card = turnEl.querySelector(`[data-scenario-card="${sid}"]`);
        if (!card || !n) return;
        const setTxt = (sel, val) => {
            const el = card.querySelector(sel);
            if (el && val) {
                el.textContent = val;
                el.classList.remove('ref-summary-loading');
            }
        };
        setTxt('[data-sc-title]', n.plain_title);
        setTxt('[data-sc-s1]', n.step_1_entry);
        setTxt('[data-sc-s2]', n.step_2_exploit);
        setTxt('[data-sc-s3]', n.step_3_impact);
    });
}

async function fetchScenarioNarratives(turnEl, payload, analysisRef) {
    const statusNote = turnEl.querySelector('.turn-model-note');
    try {
        const resp = await fetch(`${API_BASE}/narrate-scenarios`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        if (!resp.ok || analysisRef !== currentAnalysis) return;
        const data = await resp.json();
        if (analysisRef !== currentAnalysis) return;
        analysisRef._scenarioNarratives = data.narratives || {};
        applyScenarioNarrativesToDom(turnEl, analysisRef._scenarioNarratives);
        if (statusNote && (analysisRef._activeMode || analysisRef.display_mode) === 'risk_direct') {
            const sec = data.elapsed_ms != null ? ` · ${(data.elapsed_ms / 1000).toFixed(1)} s` : '';
            statusNote.textContent = `Scénarios reformulés en langage clair (${data.llm_model || 'local'}${sec}) · Ancrés sur le graphe officiel`;
        }
    } catch {
        // Les scénarios déterministes issus du graphe sont déjà affichés
    }
}

async function fetchReferentielSummaries(turnEl, payload, analysisRef) {
    const statusNote = turnEl.querySelector('.turn-model-note');
    try {
        const resp = await fetch(`${API_BASE}/referentiel-summaries`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        if (!resp.ok || analysisRef !== currentAnalysis) return;
        const data = await resp.json();
        if (analysisRef !== currentAnalysis) return;

        const summaries = data.summaries || {};
        analysisRef._refSummaries = summaries;

        turnEl.querySelectorAll('[data-ref-summary]').forEach(el => {
            const rid = el.dataset.refSummary;
            if (summaries[rid]) {
                el.classList.remove('ref-summary-loading');
                el.textContent = summaries[rid];
            }
        });
        if (statusNote) {
            const sec = data.elapsed_ms != null ? ` · ${(data.elapsed_ms / 1000).toFixed(1)} s` : '';
            statusNote.textContent = `Résumés en langage clair (${data.llm_model || 'local'}${sec}) · Cliquez sur un référentiel pour voir les textes officiels`;
        }
    } catch {
        turnEl.querySelectorAll('.ref-summary-loading').forEach(el => {
            el.classList.remove('ref-summary-loading');
            el.textContent = el.dataset.fallback || 'Cliquez ci-dessous pour consulter les éléments officiels retenus.';
        });
        if (statusNote) statusNote.textContent = 'Mode déterministe actif · Cliquez sur un référentiel pour voir les textes officiels';
    }
}

// ===== 2. QUESTION À LA DEMANDE (MODALE CODIR / EXPLICATION ANCRÉE SUR L'ANALYSE) =====
async function askModalQuestion(question) {
    if (!question || !activeBaseText || isBusy) return;
    isBusy = true;
    if (btnQaSend) btnQaSend.disabled = true;
    if (qaAnswerWrap) qaAnswerWrap.hidden = false;
    if (qaAnswerBody) qaAnswerBody.innerHTML = '<span class="stream-cursor"></span>';
    if (qaAnswerMeta) qaAnswerMeta.textContent = 'Rédaction ancrée sur votre analyse en cours…';

    const reqOptions = { depth: 2, include_unreviewed: true, include_brief: false, language: 'fr' };
    try {
        const finalText = await streamIntoElement(
            {
                text: activeBaseText,
                options: reqOptions,
                followup_question: question,
                history: chatHistory.slice(-4),
            },
            qaAnswerBody,
            qaAnswerMeta
        );
        chatHistory.push({ role: 'user', content: question });
        if (finalText) chatHistory.push({ role: 'assistant', content: finalText });
    } catch {
        if (qaAnswerBody) qaAnswerBody.innerHTML = '<p style="color:var(--p0-ink);font-size:0.85rem;">Impossible de répondre à cette question.</p>';
    } finally {
        isBusy = false;
        if (btnQaSend) btnQaSend.disabled = !qaInput?.value.trim();
    }
}

// ===== 2b. SIMULATION WHAT-IF DÉTERMINISTE SUR LA FICHE D'ARCHITECTURE =====
async function runWhatIfSimulation(turnEl, analysis, overrides) {
    if (!activeBaseText || isBusy) return;
    isBusy = true;
    const prevStage = analysis._activeStage || 'summary';
    const prevMode = analysis._activeMode || analysis.display_mode || 'risk_direct';
    const reqOptions = { depth: 2, include_unreviewed: true, include_brief: false, language: 'fr' };

    try {
        const resp = await fetch(`${API_BASE}/simulate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                text: activeBaseText,
                current_fact_sheet: analysis.reasoning_report?.fact_sheet || {},
                overrides,
                options: reqOptions,
            }),
        });
        if (!resp.ok) return;
        const sim = await resp.json();
        if (!sim.analysis) return;

        currentAnalysis = sim.analysis;
        currentAnalysis._whatIfOpen = true;
        currentAnalysis._simDelta = {
            has_changes: Boolean(sim.has_changes),
            headline: sim.delta_headline || '',
        };
        indexAnalysisItems(currentAnalysis);
        renderMainAnalysisTurn(turnEl, currentAnalysis, prevMode, prevStage);

        if (sim.has_changes && prevStage === 'summary') {
            const bgPayload = { text: activeBaseText, options: reqOptions };
            fetchExecutiveSummary(turnEl, bgPayload, currentAnalysis);
        }
    } finally {
        isBusy = false;
    }
}

// ===== STREAMING SSE MOT-À-MOT =====
async function streamIntoElement(payload, targetEl, modelNoteEl) {
    const resp = await fetch(`${API_BASE}/synthesize/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
    });
    if (!resp.ok || !resp.body) {
        targetEl.innerHTML = `<p>${escapeHtml(currentAnalysis?.summary || '')}</p>`;
        return '';
    }

    const reader = resp.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';
    let accumulated = '';
    let finalClean = '';

    while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        buffer = lines.pop() || '';

        for (const chunk of lines) {
            const line = chunk.trim();
            if (!line.startsWith('data: ')) continue;
            try {
                const evt = JSON.parse(line.slice(6));
                if (evt.delta) {
                    accumulated += evt.delta;
                    targetEl.innerHTML = renderMarkdownSafe(accumulated) + '<span class="stream-cursor"></span>';
                }
                if (evt.done) {
                    finalClean = evt.clean_text || accumulated;
                    targetEl.innerHTML = renderMarkdownSafe(finalClean);
                    if (modelNoteEl) {
                        const sec = evt.elapsed_ms ? ` · ${(evt.elapsed_ms / 1000).toFixed(1)} s` : '';
                        modelNoteEl.textContent = `Synthèse locale (${evt.model || 'déterministe'}${sec}) · Ancrée sur le graphe officiel`;
                    }
                }
            } catch {}
        }
    }

    if (!finalClean && accumulated) {
        finalClean = accumulated;
        targetEl.innerHTML = renderMarkdownSafe(finalClean);
    }
    return finalClean;
}

// ===== FILTRAGE CONTEXTUEL DE LA CARTOGRAPHIE SELON LA VUE ACTIVE =====
const COMPLIANCE_NODE_RE = /\b(ai[\s-]*act|art\.\s*\d+|annexe\s*(?:i|iii)|iso[\s/]*(?:iec\s*)?42001|rgpd|gdpr|nist\s*ai\s*rmf|nist\s*csf|ma[îi]trise\s+de\s+l'ia)\b/i;

function isComplianceDecisionNode(n) {
    if (!n) return false;
    if (n.role_kind === 'obligation' || n.role_kind === 'sanction') return true;
    if (n.referentiel && COMPLIANCE_REFERENTIELS.has(n.referentiel)) return true;
    return COMPLIANCE_NODE_RE.test(`${n.source_ref || ''} ${n.label || ''}`);
}

function filterDecisionGraphForMode(decisionGraph, mode) {
    if (!decisionGraph || !decisionGraph.nodes?.length) return decisionGraph;
    if (mode === 'risk_direct') {
        // Vue Risques : garder uniquement Architecture (0) → Scénarios (1) ← Barrières cyber (2), zéro AI Act / ISO 42001
        let nodes = decisionGraph.nodes.filter(n => {
            if ((n.col ?? 0) > 2) return false;
            if (isComplianceDecisionNode(n)) return false;
            return true;
        });
        let ids = new Set(nodes.map(n => n.id));
        let edges = (decisionGraph.edges || []).filter(e => ids.has(e.source) && ids.has(e.target));
        // Retirer une surface devenue orpheline si sa menace associée a été filtrée
        const linkedSurfaces = new Set(edges.filter(e => e.kind === 'attack').map(e => e.source));
        nodes = nodes.filter(n => n.role_kind !== 'surface' || linkedSurfaces.has(n.id));
        ids = new Set(nodes.map(n => n.id));
        edges = edges.filter(e => ids.has(e.source) && ids.has(e.target));
        const columns = (decisionGraph.columns || []).filter(c => c.index <= 2);
        return { columns, nodes, edges };
    }
    // Vue Conformité : si la colonne 3 (Obligations) existe, compacter en 2-3 colonnes propres (Système → Obligations / Jalons)
    const hasRules = decisionGraph.nodes.some(n => n.role_kind === 'obligation' || n.role_kind === 'sanction');
    if (!hasRules) return decisionGraph;
    const isRegLookup = decisionGraph.nodes.some(n => String(n.id || '').startsWith('dg:pil:'));
    if (isRegLookup) return decisionGraph;

    const nodes = decisionGraph.nodes
        .filter(n => {
            if (n.id === 'dg:context' || n.role_kind === 'obligation' || n.role_kind === 'sanction') return true;
            // En vue Conformité, ne garder que les mesures issues de référentiels de gouvernance/conformité (zéro MITRE/OWASP)
            if (n.role_kind === 'barrier') {
                return isComplianceDecisionNode(n);
            }
            return false;
        })
        .map(n => {
            if (n.id === 'dg:context') return { ...n, col: 0 };
            if (n.role_kind === 'obligation' || n.role_kind === 'sanction') return { ...n, col: 1 };
            return { ...n, col: 2 };
        });
    const ids = new Set(nodes.map(n => n.id));
    const edges = [];
    for (const n of nodes) {
        if (n.col === 1) edges.push({ source: n.id, target: 'dg:context', label: 'impose', kind: 'legal' });
        if (n.col === 2) edges.push({ source: n.id, target: 'dg:context', label: 'couvre', kind: 'defense' });
    }
    return {
        columns: [
            { index: 0, title: 'Votre système' },
            { index: 1, title: 'Obligations AI Act' },
            { index: 2, title: 'Mesures clés' },
        ],
        nodes,
        edges,
    };
}

// ===== RENDU STREAMLINE & PROGRESSIF : 1 SEULE VUE ADAPTÉE À L'INPUT, ZÉRO SATURATION =====
function renderScenarioCardInner(sc) {
    const sev = (sc.severity || 'elevee').toLowerCase();
    const sevLbl = sev === 'critique' ? 'CRITIQUE' : sev === 'elevee' ? 'ÉLEVÉE' : 'MOYENNE';
    const mits = (sc.direct_mitigations || []).slice(0, 2);
    const srcNodes = (sc.source_nodes || []).slice(0, 2);
    return `
        <div class="scenario-attack-col">
            <div class="scenario-top-meta">
                <span class="sc-id">${escapeHtml(sc.id)}</span>
                <span class="tag ${sev === 'critique' ? 'tag-p0' : 'tag-p1'}">${sevLbl}</span>
                <span class="sc-surface">${escapeHtml(sc.surface || '')}</span>
            </div>
            <h3 class="scenario-title" data-sc-title>${escapeHtml(sc.title)}</h3>
            <ol class="attack-path-steps">
                <li><span class="step-label">1 · Entrée</span> <span data-sc-s1>${escapeHtml(sc.step_1_entry || '')}</span></li>
                <li><span class="step-label">2 · Attaque</span> <span data-sc-s2>${escapeHtml(sc.step_2_exploit || '')}</span></li>
                <li><span class="step-label">3 · Impact</span> <span data-sc-s3>${escapeHtml(sc.step_3_impact || '')}</span></li>
            </ol>
            ${srcNodes.length ? `
                <div class="sc-source-chips">
                    ${srcNodes.map(sn => `
                        <button type="button" class="sc-src-chip" data-open-id="${escapeHtml(sn.id)}" title="${escapeHtml(sn.title || '')}">
                            ${escapeHtml(REFERENTIEL_LABELS[sn.referentiel] || sn.referentiel)} · ${escapeHtml(sn.source_ref || '')}
                        </button>
                    `).join('')}
                </div>
            ` : ''}
        </div>
        <div class="scenario-defense-col">
            <div class="sc-def-kicker">Sécurisation directe</div>
            ${mits.map(m => `
                <button type="button" class="sc-mit-item" data-open-id="${escapeHtml(m.node_id || '')}">
                    <div class="sc-mit-top">
                        <span class="tag tag-${(m.priority || 'P1').toLowerCase()}">${escapeHtml(m.priority || 'P1')}</span>
                        <span class="tag tag-owner">${escapeHtml(m.owner || 'Équipe')}</span>
                        ${m.scope === 'fournisseur_contrat' ? '<span class="tag tag-official">Contrat</span>' : ''}
                    </div>
                    <div class="sc-mit-title">${escapeHtml(m.title)}</div>
                    ${m.source_ref ? `<div class="sc-mit-ref">${escapeHtml(m.source_ref)}</div>` : ''}
                </button>
            `).join('')}
        </div>
    `;
}

function renderRiskScenariosBlock(scenarios, actions) {
    if (!scenarios.length) return '';
    // Divulgation progressive : afficher les 2 scénarios prioritaires ouverts, replier les suivants en 1 ligne
    const primaryScenarios = scenarios.slice(0, 2);
    const extraScenarios = scenarios.slice(2);
    const vendorActions = actions.filter(a => a.scope === 'fournisseur_contrat');

    return `
        <div class="scenarios-section">
            <div class="refs-head">
                <span class="block-kicker">Ce que vous risquez &amp; sécurisation directe</span>
                <span class="block-sub">Cliquez sur une mesure ou un code pour ouvrir la source officielle</span>
            </div>
            <div class="scenario-cards-list">
                ${primaryScenarios.map(sc => `
                    <article class="scenario-card" data-scenario-card="${escapeHtml(sc.id)}" data-threat-id="${escapeHtml(sc.threat_id || '')}">
                        ${renderScenarioCardInner(sc)}
                    </article>
                `).join('')}

                ${extraScenarios.map(sc => {
                    const sev = (sc.severity || 'elevee').toLowerCase();
                    const sevLbl = sev === 'critique' ? 'CRITIQUE' : sev === 'elevee' ? 'ÉLEVÉE' : 'MOYENNE';
                    return `
                        <details class="scenario-collapsed" data-scenario-card="${escapeHtml(sc.id)}" data-threat-id="${escapeHtml(sc.threat_id || '')}">
                            <summary class="scenario-collapsed-head">
                                <div class="scenario-top-meta">
                                    <span class="sc-id">${escapeHtml(sc.id)}</span>
                                    <span class="tag ${sev === 'critique' ? 'tag-p0' : 'tag-p1'}">${sevLbl}</span>
                                    <strong class="sc-collapsed-title" data-sc-title>${escapeHtml(sc.title)}</strong>
                                </div>
                                <span class="ref-expand-hint">Voir le chemin d'attaque ▾</span>
                            </summary>
                            <div class="scenario-card scenario-card-nested">
                                ${renderScenarioCardInner(sc)}
                            </div>
                        </details>
                    `;
                }).join('')}
            </div>
        </div>
        ${vendorActions.length ? `
            <div class="visual-actions-wrap">
                <div class="refs-head">
                    <span class="block-kicker">À exiger contractuellement du fournisseur</span>
                </div>
                <div class="action-tiles-grid">
                    ${vendorActions.map(a => `
                        <button type="button" class="action-tile" data-open-id="${escapeHtml(a.node_id || '')}">
                            <div class="action-tile-top">
                                <span class="tag tag-${(a.priority || 'P1').toLowerCase()}">${escapeHtml(a.priority)}</span>
                                <span class="tag tag-official">Contrat fournisseur</span>
                                <span class="tag tag-owner">${escapeHtml(a.owner)}</span>
                            </div>
                            <div class="action-tile-title">${escapeHtml(a.title_fr)}</div>
                            <div class="action-tile-src">${escapeHtml((a.sources_cited || []).join(' · '))}</div>
                        </button>
                    `).join('')}
                </div>
            </div>
        ` : ''}
    `;
}

function renderComplianceRuleCard(r) {
    return `
        <button type="button" class="compliance-rule-card ${r.severity === 'alerte_critique' ? 'rule-crit' : ''}" data-open-id="${escapeHtml(r.node_id || '')}">
            <div class="rule-card-top">
                <span class="tag ${r.severity === 'alerte_critique' ? 'tag-p0' : 'tag-official'}">${escapeHtml(r.article_ref)}</span>
                ${r.effective_date ? `<span class="tag tag-p1">${escapeHtml(r.effective_date)}</span>` : ''}
            </div>
            <div class="rule-card-title">${escapeHtml(r.title_fr)}</div>
            <div class="rule-card-gap">${escapeHtml(r.gap_note)}</div>
            ${r.deliverable_fr ? `<div class="rule-card-deliv"><strong>Livrable attendu :</strong> ${escapeHtml(r.deliverable_fr)}</div>` : ''}
        </button>
    `;
}

function renderComplianceBlock(rules, excludedReasons, posture, refCounts, cachedSummaries) {
    const topRules = rules.slice(0, 4);
    const moreRules = rules.slice(4);
    return `
        ${posture ? `<div class="compliance-posture-box">${escapeHtml(posture)}</div>` : ''}
        ${rules.length ? `
            <div class="compliance-section">
                <div class="refs-head">
                    <span class="block-kicker">Obligations applicables &amp; échéances (${rules.length})</span>
                    <span class="block-sub">Cliquez sur un article pour consulter le texte officiel</span>
                </div>
                <div class="compliance-rules-grid">
                    ${topRules.map(renderComplianceRuleCard).join('')}
                </div>
                ${moreRules.length ? `
                    <details class="excluded-compact">
                        <summary>+ ${moreRules.length} autre${moreRules.length > 1 ? 's' : ''} obligation${moreRules.length > 1 ? 's' : ''} applicable${moreRules.length > 1 ? 's' : ''} (${moreRules.map(r => r.article_ref).join(', ')}) ▾</summary>
                        <div class="compliance-rules-grid" style="margin-top:0.6rem;">
                            ${moreRules.map(renderComplianceRuleCard).join('')}
                        </div>
                    </details>
                ` : ''}
            </div>
        ` : ''}

        ${excludedReasons.length ? `
            <details class="excluded-compact">
                <summary>Articles volontairement écartés pour votre cas (${excludedReasons.length}) ▾</summary>
                <ul>
                    ${excludedReasons.map(ex => `<li>${escapeHtml(ex)}</li>`).join('')}
                </ul>
            </details>
        ` : ''}

        <div class="refs-section">
            <div class="refs-head">
                <span class="block-kicker">Référentiels mobilisés (${refCounts.length})</span>
                <span class="block-sub">Résumé en langage clair · Dépliez pour consulter les extraits officiels</span>
            </div>
            <div class="ref-summary-grid">
                ${refCounts.map(rc => {
                    const col = REFERENTIEL_COLORS[rc.id] || '#475569';
                    const lbl = REFERENTIEL_LABELS[rc.id] || rc.id;
                    const cachedTxt = cachedSummaries?.[rc.id];
                    return `
                        <details class="ref-summary-card" data-ref-card="${escapeHtml(rc.id)}">
                            <summary class="ref-summary-head">
                                <div class="ref-summary-top">
                                    <span class="ref-summary-name">
                                        <span class="ref-dot" style="background:${col};width:8px;height:8px;"></span>
                                        <strong>${escapeHtml(lbl)}</strong>
                                        <span class="ref-chip-count">${rc.count}</span>
                                    </span>
                                    <span class="ref-expand-hint">Textes officiels ▾</span>
                                </div>
                                <div class="ref-summary-text ${cachedTxt ? '' : 'ref-summary-loading'}" data-ref-summary="${escapeHtml(rc.id)}" data-fallback="${escapeHtml(rc.fallback)}">
                                    ${escapeHtml(cachedTxt || 'Reformulation en langage clair…')}
                                </div>
                            </summary>
                            <div class="ref-summary-body" data-ref-body="${escapeHtml(rc.id)}"></div>
                        </details>
                    `;
                }).join('')}
            </div>
        </div>
    `;
}

function buildDeterministicOverview(analysis) {
    const exec = analysis.executive_summary || {};
    const rr = analysis.reasoning_report || {};
    const role = exec.role || 'Organisation';
    const qual = rr.qualification_label || exec.qualification_hint || 'Système IA à qualifier';
    const rules = rr.applicable_rules || [];
    const scenarios = analysis.risk_scenarios || [];
    const actions = rr.recommended_actions || [];

    let headline = `${role} — ${qual}.`;
    if (rules.length && scenarios.length) {
        headline = `${role} (${qual}) : ${rules.length} repère(s) conformité et ${scenarios.length} risque(s) cyber prioritaires.`;
    } else if (rules.length) {
        headline = `${role} (${qual}) : ${rules.length} repère(s) réglementaire(s) AI Act identifié(s).`;
    } else if (scenarios.length) {
        headline = `${role} : ${scenarios.length} scénario(s) d'attaque IA × Cyber prioritaire(s) à traiter.`;
    }

    const cleanRule = (t) => String(t || '').replace(/^Art\.\s*[\d()a-zA-Z&,\s]+(?:Annexe\s+[IVX]+)?\s*[—:-]\s*/i, '').trim();
    const cleanSc = (t) => String(t || '').replace(/^(?:ASI|LLM)\d{2}\s*[—:-]\s*/i, '').trim();

    return {
        headline,
        conformite: rules.slice(0, 3).map(r => ({
            point: cleanRule(r.title_fr || r.gap_note || ''),
            ref: r.article_ref || 'AI Act',
            node_id: r.node_id || '',
            critical: r.severity === 'alerte_critique',
        })),
        risques: scenarios.slice(0, 3).map(sc => {
            const firstSn = (sc.source_nodes || [{}])[0];
            const codes = sc.framework_codes || [];
            return {
                point: cleanSc(sc.title || ''),
                ref: codes[0] || firstSn.source_ref || 'Risque IA',
                node_id: firstSn.id || '',
                critical: (sc.severity || '').toLowerCase() === 'critique',
            };
        }),
        mesures: actions.slice(0, 3).map(a => ({
            point: a.title_fr || '',
            owner: a.owner || 'Équipe',
            priority: a.priority || 'P1',
            ref: (a.sources_cited || [])[0] || '',
            node_id: a.node_id || '',
        })),
    };
}

function applyOverviewToDom(turnEl, overview, metaText) {
    if (!overview) return;
    const setTxt = (sel, val) => {
        const el = turnEl.querySelector(sel);
        if (el && val) {
            el.textContent = val;
            el.classList.remove('ov-prose-loading');
        }
    };
    setTxt('#ov-headline', overview.headline);
    setTxt('#ov-conf-syn', overview.conformite_synthese);
    setTxt('#ov-risk-syn', overview.risques_synthese);
    setTxt('#ov-meas-syn', overview.mesures_synthese);
    const meta = turnEl.querySelector('#exec-summary-meta');
    if (meta && metaText) meta.textContent = metaText;
}

async function fetchExecutiveSummary(turnEl, payload, analysisRef) {
    if (!analysisRef || analysisRef._overviewPromise) return analysisRef?._overviewPromise || Promise.resolve();
    const run = (async () => {
        try {
            const resp = await fetch(`${API_BASE}/overview`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });
            if (!resp.ok || analysisRef !== currentAnalysis) return;
            const data = await resp.json();
            if (analysisRef !== currentAnalysis) return;
            const sec = data.elapsed_ms != null ? ` · ${(data.elapsed_ms / 1000).toFixed(1)} s` : '';
            const metaText = `Synthèse locale (${data.llm_model || 'déterministe'}${sec}) · Ancrée sur le graphe officiel`;
            analysisRef._overview = data;
            analysisRef._overviewMeta = metaText;
            applyOverviewToDom(turnEl, data, metaText);
        } catch {
            if (analysisRef !== currentAnalysis) return;
            const metaText = 'Synthèse déterministe · Ancrée sur le graphe officiel';
            analysisRef._overviewMeta = metaText;
            const meta = turnEl.querySelector('#exec-summary-meta');
            if (meta) meta.textContent = metaText;
        }
    })();
    analysisRef._overviewPromise = run;
    return run;
}

function renderWhatIfPanel(analysis) {
    const fs = analysis.reasoning_report?.fact_sheet || {};
    const comps = new Set(fs.components || []);
    const acts = new Set(fs.action_capabilities || []);
    const existing = new Set(fs.existing_controls || []);

    const isProvider = fs.actor_role === 'provider';
    const isDeployer = fs.actor_role === 'deployer' || !isProvider;
    const hasRag = comps.has('rag_vector_db');
    const hasAgentMcp = comps.has('agent_autonomous') || comps.has('mcp_server');
    const hasEdge = comps.has('edge_iot_sensors');
    const isReadOnly = existing.has('read_only_access') || acts.has('read_only') || (!acts.has('write_erp_api') && !acts.has('financial_transactions') && !acts.has('code_execution'));
    const hasAcl = existing.has('rag_acl');
    const hasHuman = fs.human_oversight === 'full_before_action' || existing.has('human_validation_full');
    const isSelfHosted = fs.model_origin === 'open_weights_self_hosted';
    const delta = analysis._simDelta;

    return `
        <section class="whatif-panel" id="whatif-panel" ${analysis._whatIfOpen ? '' : 'hidden'}>
            <div class="whatif-panel-head">
                <div>
                    <span class="block-kicker">Hypothèses &amp; Simulation (What-if)</span>
                    <span class="whatif-sub">Cliquez une hypothèse pour recalculer instantanément les risques et obligations</span>
                </div>
                <button type="button" class="mode-link" id="btn-edit-prompt-toggle">✎ Modifier la description</button>
            </div>

            ${delta ? `
                <div class="whatif-delta-banner ${delta.has_changes ? 'whatif-delta-changed' : 'whatif-delta-neutral'}">
                    <span>${delta.has_changes ? 'Impact simulation :' : 'Information :'}</span>
                    <strong>${escapeHtml(delta.headline)}</strong>
                </div>
            ` : ''}

            <div class="whatif-groups">
                <div class="whatif-group">
                    <span class="whatif-group-lbl">Rôle</span>
                    <button type="button" class="sim-pill ${isDeployer ? 'active' : ''}" data-sim-key="actor_role" data-sim-val="deployer">Déployeur</button>
                    <button type="button" class="sim-pill ${isProvider ? 'active' : ''}" data-sim-key="actor_role" data-sim-val="provider">Fournisseur</button>
                </div>
                <div class="whatif-group">
                    <span class="whatif-group-lbl">Architecture</span>
                    <button type="button" class="sim-pill ${hasRag ? 'active' : ''}" data-sim-toggle="rag" data-sim-cur="${hasRag}">RAG / Base vectorielle</button>
                    <button type="button" class="sim-pill ${hasAgentMcp ? 'active' : ''}" data-sim-toggle="agent_mcp" data-sim-cur="${hasAgentMcp}">Agent / MCP</button>
                    <button type="button" class="sim-pill ${hasEdge ? 'active' : ''}" data-sim-toggle="edge_iot" data-sim-cur="${hasEdge}">Edge / Capteurs</button>
                </div>
                <div class="whatif-group">
                    <span class="whatif-group-lbl">Garde-fous</span>
                    <button type="button" class="sim-pill ${isReadOnly ? 'active' : ''}" data-sim-toggle="read_only" data-sim-cur="${isReadOnly}">Lecture seule</button>
                    <button type="button" class="sim-pill ${hasAcl ? 'active' : ''}" data-sim-toggle="acl_rag" data-sim-cur="${hasAcl}">Cloisonnement ACL</button>
                    <button type="button" class="sim-pill ${hasHuman ? 'active' : ''}" data-sim-toggle="human_oversight" data-sim-cur="${hasHuman}">Validation humaine</button>
                    <button type="button" class="sim-pill ${isSelfHosted ? 'active' : ''}" data-sim-key="model_origin" data-sim-val="${isSelfHosted ? 'third_party_api' : 'open_weights_self_hosted'}">Modèle auto-hébergé</button>
                </div>
            </div>

            <div class="inline-edit-box" id="inline-edit-box" hidden>
                <textarea id="inline-edit-textarea" rows="3">${escapeHtml(activeBaseText)}</textarea>
                <div class="inline-edit-actions">
                    <button type="button" class="mode-link" id="btn-cancel-edit">Annuler</button>
                    <button type="button" class="btn-primary btn-send-sm" id="btn-apply-edit">Relancer l'analyse</button>
                </div>
            </div>
        </section>
    `;
}

function renderStageBar(activeStage, refCount, whatIfOpen = false) {
    return `
        <div class="stage-bar-wrap">
            <nav class="stage-stepper" aria-label="Niveaux de détail">
                <button type="button" class="stage-step ${activeStage === 'summary' ? 'active' : ''}" data-stage="summary">
                    <span class="stage-num">1</span>
                    <span class="stage-label">L'essentiel</span>
                </button>
                <span class="stage-sep" aria-hidden="true">→</span>
                <button type="button" class="stage-step ${activeStage === 'workbench' ? 'active' : ''}" data-stage="workbench">
                    <span class="stage-num">2</span>
                    <span class="stage-label">Analyse &amp; Cartographie</span>
                </button>
                <span class="stage-sep" aria-hidden="true">→</span>
                <button type="button" class="stage-step ${activeStage === 'referentiels' ? 'active' : ''}" data-stage="referentiels">
                    <span class="stage-num">3</span>
                    <span class="stage-label">Référentiels officiels</span>
                    <span class="stage-count">${refCount}</span>
                </button>
            </nav>
            <div class="stage-bar-actions">
                <button type="button" class="mode-switch-btn ${whatIfOpen ? 'btn-active-pill' : ''}" id="btn-toggle-whatif" title="Ajuster les hypothèses détectées et simuler l'impact">
                    ⚙ Ajuster / Simuler
                </button>
                <button type="button" class="mode-switch-btn" id="btn-open-qa" title="Poser une question ou générer un résumé CODIR">
                    ? Question / CODIR
                </button>
                <details class="export-menu">
                    <summary class="mode-switch-btn">Exporter ▾</summary>
                    <div class="export-dropdown">
                        <button type="button" class="export-opt" id="btn-inline-pdf">Note PDF / Imprimer</button>
                        <button type="button" class="export-opt" id="btn-inline-md">Rapport Markdown (.md)</button>
                        <button type="button" class="export-opt" id="btn-open-audit">Trace &amp; exclusions (audit)</button>
                    </div>
                </details>
            </div>
        </div>
    `;
}

function renderAllReferentielsStage(refCounts, cachedSummaries, activeFilter = 'all') {
    const riskCount = refCounts.filter(r => RISK_REFERENTIELS.has(r.id)).length;
    const compCount = refCounts.filter(r => COMPLIANCE_REFERENTIELS.has(r.id)).length;
    const visible = refCounts.filter(r => {
        if (activeFilter === 'risk') return RISK_REFERENTIELS.has(r.id);
        if (activeFilter === 'compliance') return COMPLIANCE_REFERENTIELS.has(r.id);
        return true;
    });
    return `
        <div class="all-refs-stage">
            <div class="all-refs-head">
                <div>
                    <span class="block-kicker">Bibliothèque des référentiels mobilisés</span>
                    <span class="block-sub">Dépliez un référentiel pour consulter tous les articles, techniques et mesures officiels reliés à votre cas</span>
                </div>
                <div class="ref-filter-pills">
                    <button type="button" class="mode-link ${activeFilter === 'all' ? 'active' : ''}" data-ref-filter="all">Tous (${refCounts.length})</button>
                    ${riskCount ? `<button type="button" class="mode-link ${activeFilter === 'risk' ? 'active' : ''}" data-ref-filter="risk">Risques &amp; Cyber (${riskCount})</button>` : ''}
                    ${compCount ? `<button type="button" class="mode-link ${activeFilter === 'compliance' ? 'active' : ''}" data-ref-filter="compliance">Conformité &amp; Gouvernance (${compCount})</button>` : ''}
                </div>
            </div>
            <div class="ref-summary-cards">
                ${visible.map(rc => {
                    const col = REFERENTIEL_COLORS[rc.id] || '#475569';
                    const lbl = REFERENTIEL_LABELS[rc.id] || rc.id;
                    const cachedTxt = cachedSummaries?.[rc.id];
                    const lensTag = COMPLIANCE_REFERENTIELS.has(rc.id) ? 'Conformité' : 'Risques & Cyber';
                    return `
                        <details class="ref-summary-card" data-ref-card="${escapeHtml(rc.id)}">
                            <summary class="ref-summary-head">
                                <div class="ref-summary-top">
                                    <span class="ref-summary-name">
                                        <span class="ref-dot" style="background:${col};width:8px;height:8px;"></span>
                                        <strong>${escapeHtml(lbl)}</strong>
                                        <span class="ref-chip-count">${rc.count}</span>
                                        <span class="tag">${lensTag}</span>
                                    </span>
                                    <span class="ref-expand-hint">Voir les ${rc.count} éléments ▾</span>
                                </div>
                                <div class="ref-summary-text ${cachedTxt ? '' : 'ref-summary-loading'}" data-ref-summary="${escapeHtml(rc.id)}" data-fallback="${escapeHtml(rc.fallback)}">
                                    ${escapeHtml(cachedTxt || rc.fallback || 'Reformulation en langage clair…')}
                                </div>
                            </summary>
                            <div class="ref-summary-body" data-ref-body="${escapeHtml(rc.id)}"></div>
                        </details>
                    `;
                }).join('')}
            </div>
            <div class="stage-cta-row">
                <button type="button" class="mode-switch-btn" data-jump-stage="summary">← Retour à l'essentiel</button>
                <button type="button" class="btn-primary-stage" data-jump-stage="workbench">Voir l'analyse &amp; la cartographie →</button>
            </div>
        </div>
    `;
}

function renderMainAnalysisTurn(turnEl, analysis, forcedMode = null, forcedStage = null) {
    const exec = analysis.executive_summary || {};
    const rr = analysis.reasoning_report || {};
    const refs = analysis.par_referentiel || [];
    const role = exec.role || 'Non précisé';
    const qual = rr.qualification_label || exec.qualification_hint || '';
    const blindSpots = rr.blind_spots || [];
    const notices = [...(rr.r9_notices || []), ...(rr.scope_notices || [])];
    const actions = rr.recommended_actions || [];
    const scenarios = analysis.risk_scenarios || [];
    const rules = rr.applicable_rules || [];
    const excludedReasons = rr.excluded_reasons || [];
    const p0Count = actions.filter(a => a.priority === 'P0').length;
    const critRules = rules.filter(r => r.severity === 'alerte_critique');

    const activeMode = forcedMode || analysis._activeMode || analysis.display_mode || 'risk_direct';
    analysis._activeMode = activeMode;
    const isRiskMode = activeMode === 'risk_direct';

    const activeStage = forcedStage || analysis._activeStage || 'summary';
    analysis._activeStage = activeStage;

    const refCounts = refs.map(r => {
        const count =
            (r.obligations_exigences?.length || 0) +
            (r.recommandations_methodes?.length || 0) +
            (r.risques_techniques_attaque?.length || 0) +
            (r.vulnerabilites?.length || 0) +
            (r.dommages?.length || 0) +
            (r.objectifs_controle?.length || 0) +
            (r.mesures?.length || 0) +
            (r.sanctions_echeances?.length || 0);
        const firstTitles = [
            ...(r.obligations_exigences || []),
            ...(r.risques_techniques_attaque || []),
            ...(r.mesures || []),
        ].slice(0, 2).map(x => x.title).join(' · ');
        return { id: r.referentiel, version: r.version, count, data: r, fallback: firstTitles };
    }).filter(x => x.count > 0);

    const reqFws = rr.fact_sheet?.requested_frameworks || [];
    const complianceRefCounts = filterReferentielsForMode(refCounts, 'compliance_audit', reqFws);
    const canSwitchLens = isRiskMode ? (rules.length > 0 || refCounts.length > 0) : scenarios.length > 0;

    // Nettoyer une instance Cytoscape existante avant tout changement d'étape
    if (currentCy) { currentCy.destroy(); currentCy = null; }

    const stageBarHtml = renderStageBar(activeStage, refCounts.length, Boolean(analysis._whatIfOpen));
    const whatIfHtml = renderWhatIfPanel(analysis);
    let stageBodyHtml = '';

    if (activeStage === 'summary') {
        const ov = analysis._overview || buildDeterministicOverview(analysis);
        const isPolished = Boolean(analysis._overview);
        const renderChip = (item, label, extraCls = '') => {
            if (!label) return '';
            if (item.node_id) {
                return `<button type="button" class="ov-chip ${extraCls}" data-open-id="${escapeHtml(item.node_id)}" title="${escapeHtml(item.point || '')}">${escapeHtml(label)}</button>`;
            }
            return `<span class="ov-chip ${extraCls}" title="${escapeHtml(item.point || '')}">${escapeHtml(label)}</span>`;
        };
        const confProse = ov.conformite_synthese || (ov.conformite.length ? 'Synthèse conformité par MLX en cours…' : 'Aucune obligation AI Act spécifique détectée sur cette saisie.');
        const riskProse = ov.risques_synthese || (ov.risques.length ? 'Synthèse des risques par MLX en cours…' : 'Question réglementaire pure — décrivez une architecture technique pour évaluer les risques cyber.');
        const measProse = ov.mesures_synthese || (ov.mesures.length ? 'Synthèse des mesures prioritaires par MLX en cours…' : 'Consultez les référentiels officiels pour les mesures de contrôle détaillées.');

        stageBodyHtml = `
            <section class="ov-hero">
                <div class="ov-hero-top">
                    <div class="ov-hero-tags">
                        ${role !== 'Non précisé' ? `<span class="vkpi-role">${escapeHtml(role)}</span>` : ''}
                        ${qual ? `<span class="tag tag-official">${escapeHtml(qual)}</span>` : ''}
                    </div>
                    <span class="exec-disclaimer">Aide à l'analyse, pas un avis juridique</span>
                </div>
                <p class="ov-headline ${isPolished ? '' : 'ov-prose-loading'}" id="ov-headline">${escapeHtml(ov.headline)}</p>
            </section>

            ${critRules.length ? `
                <div class="crit-alert-strip">
                    <span class="tag tag-p0">Vigilance prioritaire</span>
                    <span>${escapeHtml(critRules.map(r => `${r.article_ref} — ${r.title_fr}`).join(' · '))}</span>
                </div>
            ` : ''}

            ${blindSpots.slice(0, 1).map(bs => `
                <div class="blindspot-strip">
                    <span class="blindspot-badge">Angle mort</span>
                    <span>${escapeHtml(bs)}</span>
                </div>
            `).join('')}

            <div class="ov-pillars-grid">
                <!-- PILIER 1 : CONFORMITÉ -->
                <article class="ov-pillar ov-pillar-conf">
                    <header class="ov-pillar-head">
                        <span class="ov-pillar-kicker">Conformité</span>
                        <span class="ov-pillar-count">${rules.length} obligation${rules.length > 1 ? 's' : ''}</span>
                    </header>
                    <div class="ov-pillar-body">
                        <p class="ov-pillar-prose ${(!isPolished && ov.conformite.length) ? 'ov-prose-loading' : ''}" id="ov-conf-syn">${escapeHtml(confProse)}</p>
                        ${ov.conformite.length ? `
                            <div class="ov-chips-row">
                                ${ov.conformite.map(c => renderChip(c, c.ref, c.critical ? 'ov-chip-crit' : 'ov-chip-conf')).join('')}
                            </div>
                        ` : ''}
                    </div>
                    <footer class="ov-pillar-foot">
                        <button type="button" class="ov-pillar-link" data-jump-lens="compliance_audit">
                            Voir le détail conformité &amp; carto →
                        </button>
                    </footer>
                </article>

                <!-- PILIER 2 : RISQUES -->
                <article class="ov-pillar ov-pillar-risk">
                    <header class="ov-pillar-head">
                        <span class="ov-pillar-kicker">Risques clés</span>
                        <span class="ov-pillar-count">${scenarios.length} scénario${scenarios.length > 1 ? 's' : ''}</span>
                    </header>
                    <div class="ov-pillar-body">
                        <p class="ov-pillar-prose ${(!isPolished && ov.risques.length) ? 'ov-prose-loading' : ''}" id="ov-risk-syn">${escapeHtml(riskProse)}</p>
                        ${ov.risques.length ? `
                            <div class="ov-chips-row">
                                ${ov.risques.map(r => renderChip(r, r.ref, r.critical ? 'ov-chip-crit' : 'ov-chip-risk')).join('')}
                            </div>
                        ` : ''}
                    </div>
                    <footer class="ov-pillar-foot">
                        <button type="button" class="ov-pillar-link" data-jump-lens="risk_direct">
                            Voir les scénarios &amp; carto risques →
                        </button>
                    </footer>
                </article>

                <!-- PILIER 3 : MESURES PRIORITAIRES -->
                <article class="ov-pillar ov-pillar-meas">
                    <header class="ov-pillar-head">
                        <span class="ov-pillar-kicker">Mesures prioritaires</span>
                        <span class="ov-pillar-count">${p0Count ? `${p0Count} P0 · ` : ''}${actions.length} action${actions.length > 1 ? 's' : ''}</span>
                    </header>
                    <div class="ov-pillar-body">
                        <p class="ov-pillar-prose ${(!isPolished && ov.mesures.length) ? 'ov-prose-loading' : ''}" id="ov-meas-syn">${escapeHtml(measProse)}</p>
                        ${ov.mesures.length ? `
                            <div class="ov-chips-row">
                                ${ov.mesures.map(m => renderChip(m, `${m.priority || 'P1'} · ${m.owner || 'Équipe'}`, 'ov-chip-meas')).join('')}
                            </div>
                        ` : ''}
                    </div>
                    <footer class="ov-pillar-foot">
                        <button type="button" class="ov-pillar-link" data-jump-stage="referentiels">
                            Voir les ${refCounts.length} référentiels officiels →
                        </button>
                    </footer>
                </article>
            </div>

            <div class="stage-cta-row">
                <span class="turn-model-note" id="exec-summary-meta">
                    ${escapeHtml(analysis._overviewMeta || 'Synthèse en cours par le LLM local (ancrée sur le graphe officiel)…')}
                </span>
                <div class="ov-cta-actions">
                    <button type="button" class="btn-primary-stage" data-jump-stage="workbench">
                        Explorer l'analyse &amp; la cartographie →
                    </button>
                    <button type="button" class="mode-switch-btn" data-jump-stage="referentiels">
                        Tous les référentiels (${refCounts.length}) →
                    </button>
                </div>
            </div>
        `;
    } else if (activeStage === 'referentiels') {
        stageBodyHtml = renderAllReferentielsStage(refCounts, analysis._refSummaries, analysis._refFilter || 'all');
    } else {
        const primaryContentHtml = isRiskMode
            ? renderRiskScenariosBlock(scenarios, actions)
            : renderComplianceBlock(rules, excludedReasons, rr.compliance_posture || '', complianceRefCounts, analysis._refSummaries);

        stageBodyHtml = `
            <!-- BANDEAU SUPÉRIEUR STREAMLINED : STRICTEMENT ADAPTÉ À LA VUE ACTIVE -->
            <div class="visual-kpi-strip">
                <div class="vkpi-main">
                    <span class="mode-badge-pill ${isRiskMode ? 'mode-risk' : 'mode-compliance'}">
                        ${isRiskMode ? 'Risques & Sécurisation' : 'Conformité & Audit'}
                    </span>
                    ${role !== 'Non précisé' ? `<span class="vkpi-role">${escapeHtml(role)}</span>` : ''}
                    ${isRiskMode
                        ? `<span class="vkpi-qual"><strong>${scenarios.length}</strong> scénario${scenarios.length > 1 ? 's' : ''} d'attaque · <strong>${p0Count}</strong> priorité${p0Count > 1 ? 's' : ''} P0</span>`
                        : `<span class="vkpi-qual">${escapeHtml(qual)}</span>`
                    }
                </div>
                <div class="vkpi-counters">
                    ${canSwitchLens ? `
                        <button type="button" class="mode-switch-btn" id="btn-switch-lens">
                            ${isRiskMode ? `Voir la conformité (${rules.length}) ⇄` : `Voir les risques (${scenarios.length}) ⇄`}
                        </button>
                    ` : ''}
                </div>
            </div>

            <!-- ALERTES CONTEXTUELLES UNIQUEMENT SI PERTINENTES POUR LA VUE -->
            ${isRiskMode ? blindSpots.map(bs => `
                <div class="blindspot-strip">
                    <span class="blindspot-badge">Angle mort</span>
                    <span>${escapeHtml(bs)}</span>
                </div>
            `).join('') : ''}

            ${notices.length ? `
                <div class="r9-notice-strip">
                    <span class="r9-notice-badge">Périmètre sources</span>
                    <span>${escapeHtml(notices.join(' '))}</span>
                </div>
            ` : ''}

            <!-- ESPACE 2 COLONNES ÉPURÉ : CONTENU À GAUCHE + CARTOGRAPHIE FOCALISÉE À DROITE -->
            <div class="workbench-split">
                <div class="workbench-left">
                    ${primaryContentHtml}
                    <div class="stage-inline-next">
                        <button type="button" class="mode-switch-btn" data-jump-stage="referentiels">
                            Encore plus de détail : voir les ${refCounts.length} référentiels officiels →
                        </button>
                        <span class="turn-model-note">${isRiskMode ? 'Reformulation des scénarios en langage clair…' : 'Résumés par référentiel en langage clair…'}</span>
                    </div>
                </div>

                <aside class="workbench-right">
                    <div class="card-block graph-card graph-card-sticky">
                        <div class="card-block-head">
                            <div>
                                <span class="block-kicker">${isRiskMode ? 'Cartographie des risques' : 'Cartographie réglementaire'}</span>
                            </div>
                            <div class="graph-mode-switch">
                                <button type="button" class="mode-link active" data-gmode="decision">Synthèse</button>
                                <button type="button" class="mode-link" data-gmode="radial" title="Vue en étoile centrée sur les référentiels">Référentiels</button>
                                <button type="button" class="mode-link" data-gmode="full">Complet</button>
                                <button type="button" class="mode-link" id="btn-cy-fit" title="Recentrer la vue">Recentrer</button>
                            </div>
                        </div>
                        <div class="cy-canvas cy-canvas-split" id="cy-decision"></div>
                        <div class="graph-card-foot" id="graph-card-foot">
                            ${isRiskMode ? `
                                <span class="gleg"><i style="background:#111214;"></i>Architecture</span>
                                <span class="gleg"><i style="background:#DC2626;"></i>Risque</span>
                                <span class="gleg"><i style="background:#15803D;"></i>Barrière</span>
                            ` : `
                                <span class="gleg"><i style="background:#111214;"></i>Système</span>
                                <span class="gleg"><i style="background:#B45309;"></i>Obligation</span>
                                <span class="gleg"><i style="background:#6D28D9;"></i>Sanction</span>
                            `}
                            <span class="gleg-hint">Cliquable · Molette zoom</span>
                        </div>
                    </div>
                </aside>
            </div>
        `;
    }

    turnEl.innerHTML = `${stageBarHtml}${whatIfHtml}${stageBodyHtml}`;

    // Bascule panneau Hypothèses & Simulation (What-if)
    const whatIfPanel = turnEl.querySelector('#whatif-panel');
    turnEl.querySelector('#btn-toggle-whatif')?.addEventListener('click', (e) => {
        analysis._whatIfOpen = !analysis._whatIfOpen;
        if (whatIfPanel) whatIfPanel.hidden = !analysis._whatIfOpen;
        e.currentTarget.classList.toggle('btn-active-pill', analysis._whatIfOpen);
    });

    // Modale Question / CODIR à la demande
    turnEl.querySelector('#btn-open-qa')?.addEventListener('click', () => {
        if (qaModal) {
            qaModal.showModal();
            qaInput?.focus();
        }
    });

    // Pilules What-if -> recalcul déterministe immédiat (< 100 ms)
    turnEl.querySelectorAll('[data-sim-toggle]').forEach(btn => {
        btn.addEventListener('click', () => {
            const key = btn.dataset.simToggle;
            const cur = btn.dataset.simCur === 'true';
            runWhatIfSimulation(turnEl, analysis, { [key]: !cur });
        });
    });
    turnEl.querySelectorAll('[data-sim-key]').forEach(btn => {
        btn.addEventListener('click', () => {
            runWhatIfSimulation(turnEl, analysis, { [btn.dataset.simKey]: btn.dataset.simVal });
        });
    });

    // Édition directe de la description initiale
    const editBox = turnEl.querySelector('#inline-edit-box');
    const editTa = turnEl.querySelector('#inline-edit-textarea');
    turnEl.querySelector('#btn-edit-prompt-toggle')?.addEventListener('click', () => {
        if (editBox) editBox.hidden = !editBox.hidden;
        if (editBox && !editBox.hidden) editTa?.focus();
    });
    turnEl.querySelector('#btn-cancel-edit')?.addEventListener('click', () => {
        if (editBox) editBox.hidden = true;
    });
    turnEl.querySelector('#btn-apply-edit')?.addEventListener('click', () => {
        const updated = editTa?.value.trim() || '';
        if (updated) startNewAnalysis(updated, updated);
    });

    const switchToStage = (nextStage, targetMode = null) => {
        const nextMode = targetMode || activeMode;
        if (!nextStage || (nextStage === activeStage && nextMode === activeMode)) return;
        renderMainAnalysisTurn(turnEl, analysis, nextMode, nextStage);
        const bgPayload = { text: activeBaseText, options: { depth: 2, include_unreviewed: true, include_brief: false, language: 'fr' } };
        if (nextStage === 'summary' && !analysis._overview) {
            fetchExecutiveSummary(turnEl, bgPayload, analysis);
        } else if (nextStage === 'referentiels' && !analysis._refSummaries) {
            fetchReferentielSummaries(turnEl, bgPayload, analysis);
        } else if (nextStage === 'workbench') {
            if (nextMode === 'compliance_audit' && !analysis._refSummaries) {
                fetchReferentielSummaries(turnEl, bgPayload, analysis);
            } else if (nextMode === 'risk_direct' && !analysis._scenarioNarratives && (analysis.risk_scenarios || []).length) {
                fetchScenarioNarratives(turnEl, bgPayload, analysis);
            }
        }
    };

    const openById = (id) => {
        if (!id) return;
        const found = itemsById.get(id);
        if (found) openModal(found.item, found.referentiel);
    };

    turnEl.querySelectorAll('[data-stage]').forEach(btn => {
        btn.addEventListener('click', () => switchToStage(btn.dataset.stage));
    });
    turnEl.querySelectorAll('[data-jump-stage]').forEach(btn => {
        btn.addEventListener('click', () => switchToStage(btn.dataset.jumpStage));
    });
    turnEl.querySelectorAll('[data-jump-lens]').forEach(btn => {
        btn.addEventListener('click', () => switchToStage('workbench', btn.dataset.jumpLens));
    });
    // Clic sur tout élément sourcé (y compris les puces du niveau 1) -> modale officielle
    turnEl.querySelectorAll('[data-open-id]').forEach(btn => {
        btn.addEventListener('click', () => openById(btn.dataset.openId));
    });

    // Menu Exporter / Audit (disponible sur les 3 niveaux)
    const closeExportMenu = () => {
        const det = turnEl.querySelector('.export-menu');
        if (det) det.open = false;
    };
    turnEl.querySelector('#btn-inline-pdf')?.addEventListener('click', () => { closeExportMenu(); openPrintableDossier(); });
    turnEl.querySelector('#btn-inline-md')?.addEventListener('click', () => { closeExportMenu(); exportMarkdown(); });
    turnEl.querySelector('#btn-open-audit')?.addEventListener('click', () => { closeExportMenu(); openAuditModal(analysis); });

    // Filtre par famille sur le niveau 3 (Tous les référentiels)
    turnEl.querySelectorAll('[data-ref-filter]').forEach(btn => {
        btn.addEventListener('click', () => {
            analysis._refFilter = btn.dataset.refFilter;
            renderMainAnalysisTurn(turnEl, analysis, activeMode, 'referentiels');
        });
    });

    // Dépliage paresseux des référentiels officiels (niveau 2 conformité + niveau 3 complet)
    turnEl.querySelectorAll('details.ref-summary-card').forEach(det => {
        det.addEventListener('toggle', () => {
            if (!det.open) return;
            const rid = det.dataset.refCard;
            const body = det.querySelector(`[data-ref-body="${rid}"]`);
            if (!body || body.dataset.rendered) return;
            const found = refCounts.find(x => x.id === rid);
            if (found) {
                renderRefDrawer(body, found.data);
                body.dataset.rendered = '1';
            }
        });
    });

    if (activeStage !== 'workbench') return;

    const filteredDecisionGraph = filterDecisionGraphForMode(analysis.decision_graph, activeMode);

    // Réappliquer immédiatement les reformulations déjà en mémoire lors d'une bascule
    if (analysis._scenarioNarratives) applyScenarioNarrativesToDom(turnEl, analysis._scenarioNarratives);

    // Bascule 1 clic entre vue Risques et vue Conformité (+ chargement paresseux des résumés si non encore générés)
    turnEl.querySelector('#btn-switch-lens')?.addEventListener('click', () => {
        const nextMode = isRiskMode ? 'compliance_audit' : 'risk_direct';
        renderMainAnalysisTurn(turnEl, analysis, nextMode, 'workbench');
        const bgPayload = { text: activeBaseText, options: { depth: 2, include_unreviewed: true, include_brief: false, language: 'fr' } };
        if (nextMode === 'compliance_audit' && !analysis._refSummaries) {
            fetchReferentielSummaries(turnEl, bgPayload, analysis);
        } else if (nextMode === 'risk_direct' && !analysis._scenarioNarratives && (analysis.risk_scenarios || []).length) {
            fetchScenarioNarratives(turnEl, bgPayload, analysis);
        }
    });

    // Cartographie focalisée sur le mode actif
    const cyContainer = turnEl.querySelector('#cy-decision');
    currentCy = renderDecisionGraph(cyContainer, filteredDecisionGraph, { onNodeClick: openById });

    turnEl.querySelector('#btn-cy-fit')?.addEventListener('click', () => {
        if (currentCy) { currentCy.resize(); currentCy.fit(undefined, 20); }
    });

    // Interaction bidirectionnelle Gauche <-> Droite : survol d'un scénario -> surbrillance dans la cartographie
    turnEl.querySelectorAll('[data-threat-id]').forEach(card => {
        const tid = card.dataset.threatId;
        if (!tid) return;
        card.addEventListener('mouseenter', () => highlightDecisionScenario(currentCy, tid));
        card.addEventListener('mouseleave', () => highlightDecisionScenario(currentCy, null));
    });

    // Bascule Synthèse / Étoile Référentiels / Graphe complet
    const graphFoot = turnEl.querySelector('#graph-card-foot');
    const defaultFootHtml = graphFoot ? graphFoot.innerHTML : '';
    const radialFootHtml = `
        <span class="gleg"><i style="background:#111214;"></i>Système</span>
        <span class="gleg"><i style="background:#0F4C81;"></i>Référentiel (clic = isoler)</span>
        <span class="gleg"><i style="background:#FFFFFF;border:1.5px solid #475569;"></i>Élément (clic = source)</span>
        <span class="gleg-hint">Toile inter-référentiels · Molette zoom</span>
    `;
    turnEl.querySelectorAll('[data-gmode]').forEach(btn => {
        btn.addEventListener('click', () => {
            turnEl.querySelectorAll('[data-gmode]').forEach(b => b.classList.toggle('active', b === btn));
            if (currentCy) { currentCy.destroy(); currentCy = null; }
            const gmode = btn.dataset.gmode;
            if (gmode === 'radial') {
                currentCy = renderReferentielSpiderGraph(cyContainer, analysis, { onNodeClick: openById, activeMode });
                if (graphFoot) graphFoot.innerHTML = radialFootHtml;
            } else if (gmode === 'full') {
                currentCy = renderFullGraph(cyContainer, analysis.graph, {
                    onNodeClick: openById,
                    activeMode,
                    requestedFrameworks: reqFws,
                });
                if (graphFoot) graphFoot.innerHTML = defaultFootHtml;
            } else {
                currentCy = renderDecisionGraph(cyContainer, filteredDecisionGraph, { onNodeClick: openById });
                if (graphFoot) graphFoot.innerHTML = defaultFootHtml;
            }
        });
    });
}

// ===== MODALE D'AUDIT TECHNIQUE (EXCLUSIONS + ANCRAGE + TRACE JSON — HORS VUE PRINCIPALE) =====
function openAuditModal(analysis) {
    const modal = document.getElementById('resource-modal');
    const title = document.getElementById('resource-modal-title');
    const body = document.getElementById('resource-modal-body');
    if (!modal || !title || !body) return;
    const rr = analysis.reasoning_report || {};
    const fs = rr.fact_sheet || {};
    const ents = analysis.situation?.entities || [];
    const excluded = rr.excluded_reasons || [];

    title.textContent = 'Trace d\'audit & exclusions logiques';
    body.innerHTML = `
        <div style="display:flex;flex-direction:column;gap:0.85rem;font-size:0.82rem;">
            <div>
                <div class="drawer-group-title" style="margin-top:0;">Fiche d'architecture extraite</div>
                <div style="display:flex;flex-wrap:wrap;gap:0.35rem;">
                    <span class="tag">Mode : ${escapeHtml(analysis.display_mode || 'risk_direct')}</span>
                    <span class="tag">Rôle : ${escapeHtml(fs.actor_role || '—')}</span>
                    <span class="tag">Org : ${escapeHtml(fs.org_type || '—')}</span>
                    <span class="tag">Modèle : ${escapeHtml(fs.model_origin || '—')}</span>
                    ${(fs.components || []).map(c => `<span class="tag tag-official">${escapeHtml(c)}</span>`).join('')}
                    ${(fs.existing_controls || []).map(c => `<span class="tag tag-validated">Existant : ${escapeHtml(c)}</span>`).join('')}
                </div>
            </div>
            ${excluded.length ? `
                <div>
                    <div class="drawer-group-title">Exclusions conditionnelles (${excluded.length})</div>
                    <ul style="padding-left:1.15rem;color:var(--ink-2);line-height:1.5;">
                        ${excluded.map(ex => `<li>${escapeHtml(ex)}</li>`).join('')}
                    </ul>
                </div>
            ` : ''}
            <div>
                <div class="drawer-group-title">Couverture d'ancrage (${analysis.coverage.exact} reconnus · ${analysis.coverage.approx} approx. · ${analysis.coverage.non_couvert} non couverts)</div>
                <div class="anchor-list">
                    ${ents.map(e => `<span class="tag ${e.anchor_status === 'exact' ? 'tag-validated' : 'tag-inferred'}">${escapeHtml(e.text)} → ${escapeHtml(e.concept_label || e.anchor_status)}</span>`).join('')}
                </div>
            </div>
            <details>
                <summary style="cursor:pointer;font-family:var(--font-mono);font-size:0.72rem;color:var(--ink-3);">JSON complet de la traversée</summary>
                <pre class="json-display">${escapeHtml(JSON.stringify({ fact_sheet: fs, trace: analysis.trace }, null, 2))}</pre>
            </details>
        </div>
    `;
    modal.showModal();
}

// ===== TIROIR 1 : DÉTAIL D'UN RÉFÉRENTIEL AU CLIC =====
function renderRefDrawer(drawerEl, refData) {
    const lbl = REFERENTIEL_LABELS[refData.referentiel] || refData.referentiel;
    const buckets = [
        ['obligations_exigences', 'Obligations & exigences'],
        ['risques_techniques_attaque', 'Risques & techniques d\'attaque'],
        ['vulnerabilites', 'Vulnérabilités'],
        ['dommages', 'Dommages'],
        ['mesures', 'Mesures'],
        ['objectifs_controle', 'Objectifs de contrôle'],
        ['recommandations_methodes', 'Recommandations'],
        ['sanctions_echeances', 'Sanctions & échéances'],
    ];
    let html = `<div class="drawer-head"><strong>${escapeHtml(lbl)} <span style="font-weight:400;color:var(--ink-3);">v${escapeHtml(refData.version)}</span></strong></div>`;
    for (const [key, title] of buckets) {
        const items = refData[key] || [];
        if (!items.length) continue;
        html += `<div class="drawer-group-title">${escapeHtml(title)} (${items.length})</div><div class="drawer-items">`;
        for (const it of items) {
            html += `
                <button type="button" class="drawer-item-row" data-open-id="${escapeHtml(it.id)}">
                    <span class="drawer-item-main">
                        <strong>${escapeHtml(it.title)}</strong>
                        ${it.short_summary && it.short_summary !== it.title ? `<small>${escapeHtml(it.short_summary)}</small>` : ''}
                    </span>
                    <span class="drawer-item-tags">
                        <span class="tag">${escapeHtml(it.source_ref || '')}</span>
                        ${renderTrustTag(it.badges)}
                    </span>
                </button>
            `;
        }
        html += '</div>';
    }
    drawerEl.innerHTML = html;
    drawerEl.hidden = false;
    drawerEl.querySelectorAll('[data-open-id]').forEach(btn => {
        btn.addEventListener('click', () => {
            const found = itemsById.get(btn.dataset.openId);
            if (found) openModal(found.item, found.referentiel);
        });
    });
}

// ===== UTILITAIRES : BULLES, MARKDOWN SÛR, INDEXATION, MODALE, EXPORTS =====
function appendUserBubble(text) {
    const div = document.createElement('div');
    div.className = 'user-turn';
    div.innerHTML = `<div class="user-bubble user-bubble-clamp" title="Cliquer pour afficher tout le texte">${escapeHtml(text)}</div>`;
    div.querySelector('.user-bubble')?.addEventListener('click', e => {
        e.currentTarget.classList.toggle('user-bubble-clamp');
    });
    chatThread.appendChild(div);
}

function indexAnalysisItems(analysis) {
    itemsById = new Map();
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
}

function renderMarkdownSafe(md) {
    const escaped = escapeHtml(md || '');
    const lines = escaped.split('\n');
    const out = [];
    let inList = false;

    const inline = s => s
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>')
        .replace(/`([^`]+)`/g, '<code>$1</code>');

    for (const rawLine of lines) {
        const line = rawLine.trim();
        if (!line) {
            if (inList) { out.push('</ul>'); inList = false; }
            continue;
        }
        if (line.startsWith('### ')) {
            if (inList) { out.push('</ul>'); inList = false; }
            out.push(`<h3>${inline(line.slice(4))}</h3>`);
        } else if (line.startsWith('## ')) {
            if (inList) { out.push('</ul>'); inList = false; }
            out.push(`<h3>${inline(line.slice(3))}</h3>`);
        } else if (/^[-•*]\s+/.test(line)) {
            if (!inList) { out.push('<ul>'); inList = true; }
            out.push(`<li>${inline(line.replace(/^[-•*]\s+/, ''))}</li>`);
        } else if (/^\d+\.\s+/.test(line)) {
            if (!inList) { out.push('<ul>'); inList = true; }
            out.push(`<li>${inline(line.replace(/^\d+\.\s+/, ''))}</li>`);
        } else {
            if (inList) { out.push('</ul>'); inList = false; }
            out.push(`<p>${inline(line)}</p>`);
        }
    }
    if (inList) out.push('</ul>');
    return out.join('');
}

function renderTrustTag(badges) {
    const tier = badges?.trust_tier || (badges?.review_status === 'validated' ? 'validated' : (badges?.asserted_by === 'source' ? 'official' : 'inferred'));
    const lbl = badges?.trust_label || (tier === 'validated' ? 'Validé humain' : tier === 'official' ? 'Source officielle' : 'Lien inféré');
    return `<span class="tag tag-${tier}">${escapeHtml(lbl)}</span>`;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text ?? '';
    return div.innerHTML;
}

// ===== MODALE PROVENANCE ÉPURÉE (RÉSUMÉ LLM 1-2 LIGNES + EXTRAIT DÉROULANT + PRÉCHARGEMENT FOND) =====
let currentModalItemId = null;
const nodeSummaryCache = new Map();
const nodeSummaryInFlight = new Map();

function fetchOrGetNodeSummary(item, referentiel) {
    if (!item || !item.id) return Promise.resolve(null);
    const cached = nodeSummaryCache.get(item.id);
    if (cached) return Promise.resolve(cached);
    const inflight = nodeSummaryInFlight.get(item.id);
    if (inflight) return inflight;

    const refLabel = REFERENTIEL_LABELS[referentiel] || referentiel;
    const req = fetch(`${API_BASE}/summarize-node`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            node_id: item.id,
            title: item.title || '',
            referentiel: refLabel,
            source_ref: item.source_ref || '',
            excerpt: item.source_excerpt || '',
        }),
    })
        .then(r => (r.ok ? r.json() : null))
        .then(data => {
            if (data && data.summary) {
                nodeSummaryCache.set(item.id, data);
                return data;
            }
            return null;
        })
        .catch(() => null)
        .finally(() => {
            nodeSummaryInFlight.delete(item.id);
        });
    nodeSummaryInFlight.set(item.id, req);
    return req;
}

async function prefetchVisibleNodeSummaries(analysisRef) {
    if (!analysisRef || analysisRef !== currentAnalysis) return;
    const ids = [];
    const seen = new Set();
    const pushId = (id) => {
        if (!id || seen.has(id) || nodeSummaryCache.has(id) || !itemsById.has(id)) return;
        seen.add(id);
        ids.push(id);
    };

    // 1. Pancartes prioritaires visibles à l'écran (obligations, scénarios, barrières, nœuds du graphe)
    const rr = analysisRef.reasoning_report || {};
    for (const r of (rr.applicable_rules || []).slice(0, 6)) pushId(r.node_id);
    for (const sc of (analysisRef.risk_scenarios || []).slice(0, 3)) {
        for (const sn of (sc.source_nodes || []).slice(0, 2)) pushId(sn.id);
        for (const m of (sc.direct_mitigations || []).slice(0, 2)) pushId(m.node_id);
    }
    for (const n of (analysisRef.decision_graph?.nodes || [])) pushId(n.item_id);

    // 2. Précharger silencieusement 1 par 1 (max 10) pour rendre chaque clic instantané sans saturer MLX
    for (const id of ids.slice(0, 10)) {
        if (analysisRef !== currentAnalysis) return;
        const found = itemsById.get(id);
        if (!found) continue;
        await fetchOrGetNodeSummary(found.item, found.referentiel);
    }
}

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

    const refLabel = REFERENTIEL_LABELS[referentiel] || referentiel;
    document.getElementById('modal-badges').innerHTML = `
        <span class="tag">${escapeHtml(refLabel)}</span>
        ${item.badges?.force ? `<span class="tag">${escapeHtml(item.badges.force)}</span>` : ''}
        ${renderTrustTag(item.badges)}
    `;

    const excerptText = item.source_excerpt || 'Extrait non affiché (licence restrictive ou référence d\'indexation uniquement).';
    document.getElementById('modal-excerpt').textContent = excerptText;
    const excerptDetails = document.getElementById('modal-excerpt-details');
    if (excerptDetails) excerptDetails.open = false;

    document.getElementById('modal-ref').textContent = `Réf. : ${item.source_ref || '—'}`;
    document.getElementById('modal-version').textContent = `Version : ${item.badges?.version || '—'}`;

    const urlLink = document.getElementById('modal-url');
    if (item.source_url) { urlLink.href = item.source_url; urlLink.hidden = false; }
    else urlLink.hidden = true;
    document.getElementById('modal-status').textContent = `Statut : ${item.badges?.trust_label || item.review_status || '—'}`;

    // Résumé LLM en 1 à 2 lignes (instantané si déjà préchargé en fond)
    const sumEl = document.getElementById('modal-llm-summary');
    const metaEl = document.getElementById('modal-summary-meta');
    const cached = nodeSummaryCache.get(item.id);
    if (cached) {
        sumEl.classList.remove('ref-summary-loading');
        sumEl.textContent = cached.summary;
        if (metaEl) metaEl.textContent = cached.llm_model ? `Synthèse (${cached.llm_model})` : '';
    } else {
        sumEl.classList.add('ref-summary-loading');
        sumEl.textContent = 'Résumé en langage clair…';
        if (metaEl) metaEl.textContent = '';
        const targetId = item.id;
        fetchOrGetNodeSummary(item, referentiel).then(data => {
            if (currentModalItemId !== targetId) return;
            sumEl.classList.remove('ref-summary-loading');
            if (data && data.summary) {
                sumEl.textContent = data.summary;
                if (metaEl) metaEl.textContent = data.llm_model ? `Synthèse (${data.llm_model})` : '';
            } else {
                sumEl.textContent = item.short_summary || excerptText.slice(0, 220);
                if (metaEl) metaEl.textContent = '';
            }
        });
    }
    itemModal.showModal();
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
        if (!resp.ok) throw new Error();
        document.getElementById('modal-status').textContent = 'Statut : Validé humain';
        if (fb) fb.textContent = 'Enregistré';
    } catch {
        if (fb) fb.textContent = 'Erreur d\'enregistrement';
    }
}

async function openSourcesModal() {
    const modal = document.getElementById('resource-modal');
    const title = document.getElementById('resource-modal-title');
    const body = document.getElementById('resource-modal-body');
    if (!modal || !title || !body) return;
    title.textContent = 'Référentiels officiels chargés';
    body.textContent = 'Chargement…';
    modal.showModal();
    try {
        const r = await fetch(`${API_BASE}/sources`);
        const rows = await r.json();
        body.innerHTML = `<table class="resource-table">
            <thead><tr><th>Référentiel</th><th>Version</th><th>Statut</th><th>Éléments</th></tr></thead>
            <tbody>${rows.map(s => `<tr>
                <td><strong>${escapeHtml(REFERENTIEL_LABELS[s.source_id] || s.name)}</strong></td>
                <td style="font-family:var(--font-mono);font-size:0.75rem;">${escapeHtml(s.version)}</td>
                <td><span class="tag ${s.status === 'loaded' ? 'tag-validated' : 'tag-inferred'}">${s.status === 'loaded' ? 'Chargé' : 'Non chargé'}</span></td>
                <td style="font-family:var(--font-mono);"><strong>${s.loaded_count}</strong></td>
            </tr>`).join('')}</tbody>
        </table>`;
    } catch {
        body.textContent = 'Impossible de charger les sources.';
    }
}

// ===== EXPORTS MODERNISÉS (PDF / MARKDOWN) =====
function downloadFile(filename, content, mime) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = filename; a.click();
    URL.revokeObjectURL(url);
}

function exportMarkdown() {
    if (!currentAnalysis) return;
    const a = currentAnalysis;
    const rr = a.reasoning_report || {};
    const exec = a.executive_summary || {};
    const narr = a._scenarioNarratives || {};
    const lines = [
        '# Analyse IA × Cyber — Cartographe',
        '',
        '> **Aide à l\'analyse, pas un avis juridique.**',
        '',
        `- **Rôle détecté :** ${exec.role || 'Non précisé'}`,
        `- **Repère réglementaire :** ${rr.qualification_label || exec.qualification_hint || '—'}`,
        '',
    ];
    if ((rr.blind_spots || []).length) {
        lines.push('## Angles morts détectés');
        rr.blind_spots.forEach(b => lines.push(`- ${b}`));
        lines.push('');
    }
    if ((a.risk_scenarios || []).length) {
        lines.push('## Scénarios de risque & sécurisation directe');
        for (const sc of a.risk_scenarios) {
            const n = narr[sc.id] || {};
            lines.push(`### ${sc.id} · ${n.plain_title || sc.title} [${(sc.severity || '').toUpperCase()}]`);
            lines.push(`1. **Entrée :** ${n.step_1_entry || sc.step_1_entry || ''}`);
            lines.push(`2. **Attaque :** ${n.step_2_exploit || sc.step_2_exploit || ''}`);
            lines.push(`3. **Impact :** ${n.step_3_impact || sc.step_3_impact || ''}`);
            lines.push('**Sécurisation directe :**');
            (sc.direct_mitigations || []).forEach(m => {
                lines.push(`- **[${m.priority || 'P1'} · ${m.owner || ''}]** ${m.title} *(${m.source_ref || m.referentiel || ''})*`);
            });
            lines.push('');
        }
    }
    if ((rr.applicable_rules || []).length) {
        lines.push('## Obligations AI Act applicables');
        for (const r of rr.applicable_rules) {
            const dt = r.effective_date ? ` (${r.effective_date})` : '';
            lines.push(`- **${r.title_fr}**${dt} : ${r.gap_note}${r.deliverable_fr ? ` — *Livrable : ${r.deliverable_fr}*` : ''}`);
        }
        lines.push('');
    }
    lines.push('## Référentiels mobilisés');
    (a.par_referentiel || []).forEach(r => {
        const sum = a._refSummaries?.[r.referentiel];
        lines.push(`- **${REFERENTIEL_LABELS[r.referentiel] || r.referentiel}** (v${r.version})${sum ? ` — ${sum}` : ''}`);
    });
    downloadFile('cartographe-analyse.md', lines.join('\n') + '\n', 'text/markdown;charset=utf-8');
}

function openPrintableDossier() {
    if (!currentAnalysis) return;
    const a = currentAnalysis;
    const rr = a.reasoning_report || {};
    const exec = a.executive_summary || {};
    const narr = a._scenarioNarratives || {};
    const scenarios = a.risk_scenarios || [];
    const rules = rr.applicable_rules || [];
    const now = new Date().toLocaleDateString('fr-FR', { day: '2-digit', month: 'long', year: 'numeric' });

    const html = `<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><title>Note d'analyse Cartographe</title>
    <style>
      body{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text",sans-serif;color:#111214;max-width:880px;margin:2rem auto;padding:0 1.5rem;line-height:1.55;font-size:13px;}
      header{border-bottom:2px solid #111214;padding-bottom:0.85rem;margin-bottom:1.25rem;display:flex;justify-content:space-between;align-items:flex-end;gap:1rem;}
      h1{margin:0;font-family:"Iowan Old Style",Georgia,serif;font-size:1.55rem;font-weight:500;}
      h2{font-family:ui-monospace,Menlo,monospace;font-size:0.78rem;text-transform:uppercase;letter-spacing:0.05em;color:#4B4E56;margin-top:1.35rem;border-bottom:1px solid #E5E4DF;padding-bottom:0.25rem;}
      .disc{border:1px solid #D6D5CE;background:#F9F9F7;color:#4B4E56;padding:0.22rem 0.55rem;border-radius:3px;font-size:0.72rem;}
      .print-btn{background:#111214;color:#fff;border:none;padding:0.42rem 0.85rem;border-radius:4px;cursor:pointer;font-size:0.78rem;}
      .sc-box{border:1px solid #E5E4DF;border-left:3px solid #991B1B;border-radius:5px;padding:0.75rem 0.9rem;margin-bottom:0.75rem;page-break-inside:avoid;}
      .sc-title{font-weight:600;font-size:0.92rem;margin-bottom:0.35rem;}
      .mit-list{margin:0.45rem 0 0 1.1rem;color:#065F46;}
      table{width:100%;border-collapse:collapse;margin-top:0.5rem;font-size:0.82rem;}
      th,td{text-align:left;padding:0.45rem 0.55rem;border-bottom:1px solid #E5E4DF;vertical-align:top;}
      th{font-family:ui-monospace,Menlo,monospace;font-size:0.68rem;text-transform:uppercase;color:#7A7D85;}
      @media print{.print-btn{display:none;} body{margin:0.5cm auto;}}
    </style></head><body>
    <header>
      <div><h1>Note d'analyse IA × Cyber</h1><div style="color:#4B4E56;font-size:0.78rem;margin-top:0.2rem;">Cartographe · ${escapeHtml(now)} · Rôle : ${escapeHtml(exec.role || 'Non précisé')}</div></div>
      <div style="display:flex;gap:0.5rem;align-items:center;"><span class="disc">Aide à l'analyse, pas un avis juridique</span><button class="print-btn" onclick="window.print()">Imprimer / PDF</button></div>
    </header>
    ${(rr.blind_spots || []).length ? `<div style="background:#FEF2F2;border:1px solid #FECACA;padding:0.65rem 0.85rem;border-radius:4px;color:#991B1B;margin-bottom:1rem;"><strong>Angle mort :</strong> ${escapeHtml(rr.blind_spots.join(' · '))}</div>` : ''}
    ${scenarios.length ? `
      <h2>Scénarios de risque &amp; sécurisation directe (${scenarios.length})</h2>
      ${scenarios.map(sc => {
        const n = narr[sc.id] || {};
        return `<div class="sc-box">
          <div class="sc-title">${escapeHtml(sc.id)} · ${escapeHtml(n.plain_title || sc.title)}</div>
          <div><strong>1. Entrée :</strong> ${escapeHtml(n.step_1_entry || sc.step_1_entry || '')}</div>
          <div><strong>2. Attaque :</strong> ${escapeHtml(n.step_2_exploit || sc.step_2_exploit || '')}</div>
          <div><strong>3. Impact :</strong> ${escapeHtml(n.step_3_impact || sc.step_3_impact || '')}</div>
          <ul class="mit-list">${(sc.direct_mitigations || []).map(m => `<li><strong>[${escapeHtml(m.priority || 'P1')} · ${escapeHtml(m.owner || '')}]</strong> ${escapeHtml(m.title)} <em>(${escapeHtml(m.source_ref || '')})</em></li>`).join('')}</ul>
        </div>`;
      }).join('')}
    ` : ''}
    ${rules.length ? `
      <h2>Obligations AI Act, échéances &amp; livrables (${rules.length})</h2>
      <table><thead><tr><th>Article</th><th>Échéance</th><th>Exigence &amp; livrable</th></tr></thead><tbody>
        ${rules.map(r => `<tr><td><strong>${escapeHtml(r.article_ref)}</strong></td><td>${escapeHtml(r.effective_date || '—')}</td><td><strong>${escapeHtml(r.title_fr)}</strong><br>${escapeHtml(r.gap_note)}${r.deliverable_fr ? `<br><em>Livrable : ${escapeHtml(r.deliverable_fr)}</em>` : ''}</td></tr>`).join('')}
      </tbody></table>
    ` : ''}
    </body></html>`;

    const w = window.open('', '_blank');
    if (w) { w.document.open(); w.document.write(html); w.document.close(); }
}
