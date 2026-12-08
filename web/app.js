// web/app.js — Cartographe (Interface conversationnelle épurée façon Claude + Graphe décisionnel utile)
// Modules ES, sans bundler, Cytoscape.js vendoré

import {
    renderDecisionGraph,
    renderReferentielSpiderGraph,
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
let sessionAnalyses = []; // Historique RAM uniquement (R8 : max 6 entrées, zéro stockage disque)
let bgAbortController = null;

// ===== DOM =====
const welcomeView = document.getElementById('welcome-view');
const conversationView = document.getElementById('conversation-view');
const chatThread = document.getElementById('chat-thread');
const inputText = document.getElementById('input-text');
const btnAnalyze = document.getElementById('btn-analyze');
const inputError = document.getElementById('input-error');
const btnNewChat = document.getElementById('btn-new-chat');
const recentMenu = document.getElementById('recent-menu');
const recentMenuLabel = document.getElementById('recent-menu-label');
const recentMenuList = document.getElementById('recent-menu-list');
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
    const isLikelyImg = /\.(png|jpe?g|webp|tiff?|bmp)$/i.test(file.name || '');
    btnAttachDoc.textContent = isLikelyImg ? 'Analyse VLM + OCR en RAM…' : 'Lecture en RAM…';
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
        const lowerName = data.filename.toLowerCase();
        const isImg = /\.(png|jpe?g|webp|tiff?|bmp)$/.test(lowerName);
        const unit = lowerName.endsWith('.pptx') ? 'slide(s)' : (isImg ? 'image' : 'page(s)');
        const vlmTag = data.used_vlm ? ' · vision VLM locale' : '';
        attachedDocLabel.textContent = `${data.filename} · ${data.kind} (${data.pages_or_slides} ${unit} extrait en RAM${vlmTag})`;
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
        if ((e.metaKey || e.ctrlKey) && e.key === 'Enter' && !btnAnalyze.disabled) {
            e.preventDefault();
            startNewAnalysis(buildCombinedInput(inputText.value), inputText.value.trim());
        }
    });
    btnAnalyze.addEventListener('click', () => startNewAnalysis(buildCombinedInput(inputText.value), inputText.value.trim()));

    // Glisser-déposer de document / image sur le composer d'accueil
    const composerHero = document.querySelector('.composer-hero');
    if (composerHero) {
        const stop = (e) => { e.preventDefault(); e.stopPropagation(); };
        ['dragenter', 'dragover'].forEach(ev => composerHero.addEventListener(ev, (e) => {
            stop(e);
            composerHero.classList.add('composer-dragover');
        }));
        ['dragleave', 'drop'].forEach(ev => composerHero.addEventListener(ev, (e) => {
            stop(e);
            composerHero.classList.remove('composer-dragover');
        }));
        composerHero.addEventListener('drop', (e) => {
            const file = e.dataTransfer?.files?.[0];
            if (file) handleDocFileSelected(file);
        });
    }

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
        if (bgAbortController) { bgAbortController.abort(); bgAbortController = null; }
        if (currentCy) { currentCy.destroy(); currentCy = null; }
        activeBaseText = '';
        currentAnalysis = null;
        attachedDoc = null;
        if (attachedDocPill) attachedDocPill.hidden = true;
        chatHistory = [];
        if (qaInput) qaInput.value = '';
        if (qaAnswerWrap) qaAnswerWrap.hidden = true;
        if (qaAnswerBody) qaAnswerBody.innerHTML = '';
        if (qaAnswerMeta) qaAnswerMeta.textContent = '';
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
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape') { itemModal.close(); resModal?.close(); qaModal?.close(); }
    });
}

function saveToSessionHistory(text, displayPrompt, analysis) {
    if (!analysis || !text) return;
    const label = (displayPrompt || text).replace(/\s+/g, ' ').trim();
    const shortLabel = label.length > 56 ? `${label.slice(0, 55)}…` : label;
    const entry = { id: Date.now(), text, displayPrompt: displayPrompt || text, shortLabel, analysis };
    sessionAnalyses = [entry, ...sessionAnalyses.filter(x => x.text !== text)].slice(0, 6);
    renderSessionHistoryMenu();
}

function renderSessionHistoryMenu() {
    if (!recentMenu || !recentMenuList || !recentMenuLabel) return;
    if (sessionAnalyses.length < 2) {
        recentMenu.hidden = true;
        return;
    }
    recentMenu.hidden = false;
    recentMenuLabel.textContent = `Récentes (${sessionAnalyses.length}) ▾`;
    recentMenuList.innerHTML = sessionAnalyses.map(item => `
        <button type="button" class="export-opt recent-opt ${item.analysis === currentAnalysis ? 'recent-opt-active' : ''}" data-recent-id="${item.id}" title="${escapeHtml(item.displayPrompt)}">
            ${escapeHtml(item.shortLabel)}
        </button>
    `).join('');
    recentMenuList.querySelectorAll('[data-recent-id]').forEach(btn => {
        btn.addEventListener('click', () => {
            const found = sessionAnalyses.find(x => String(x.id) === btn.dataset.recentId);
            if (!found) return;
            if (bgAbortController) { bgAbortController.abort(); bgAbortController = null; }
            recentMenu.open = false;
            activeBaseText = found.text;
            currentAnalysis = found.analysis;
            chatHistory = [{ role: 'user', content: found.displayPrompt || found.text }];
            if (qaInput) qaInput.value = '';
            if (qaAnswerWrap) qaAnswerWrap.hidden = true;
            if (qaAnswerBody) qaAnswerBody.innerHTML = '';
            if (qaAnswerMeta) qaAnswerMeta.textContent = '';
            indexAnalysisItems(currentAnalysis);
            welcomeView.hidden = true;
            conversationView.hidden = false;
            btnNewChat.hidden = false;
            chatThread.innerHTML = '';
            const turnEl = document.createElement('article');
            turnEl.className = 'assistant-turn';
            chatThread.appendChild(turnEl);
            mainTurnEl = turnEl;
            renderMainAnalysisTurn(turnEl, currentAnalysis, currentAnalysis._activeTab || 'summary');
            renderSessionHistoryMenu();
            window.scrollTo({ top: 0, behavior: 'instant' });
        });
    });
}

// ===== 1. NOUVELLE ANALYSE =====
async function startNewAnalysis(text, displayPrompt = null) {
    if (!text || isBusy) return;
    if (bgAbortController) { bgAbortController.abort(); }
    bgAbortController = new AbortController();
    const runSignal = bgAbortController.signal;

    isBusy = true;
    btnAnalyze.disabled = true;
    inputError.hidden = true;

    activeBaseText = text.slice(0, 7950);
    const bubbleText = displayPrompt
        ? (attachedDoc ? `${displayPrompt}\n📎 ${attachedDoc.filename} (${attachedDoc.kind})` : displayPrompt)
        : (attachedDoc ? `📎 ${attachedDoc.filename} (${attachedDoc.kind})` : activeBaseText);
    chatHistory = [{ role: 'user', content: bubbleText }];
    if (qaInput) qaInput.value = '';
    if (qaAnswerWrap) qaAnswerWrap.hidden = true;
    if (qaAnswerBody) qaAnswerBody.innerHTML = '';
    if (qaAnswerMeta) qaAnswerMeta.textContent = '';

    // Basculer immédiatement sur l'atelier d'analyse (l'écran d'accueil disparaît complètement)
    welcomeView.hidden = true;
    conversationView.hidden = false;
    btnNewChat.hidden = false;
    chatThread.innerHTML = '';
    window.scrollTo({ top: 0, behavior: 'instant' });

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

        // Hors périmètre : réponse simple et honnête + bouton pour réessayer
        if (currentAnalysis.situation?.contexte?.out_of_scope || !currentAnalysis.par_referentiel?.length) {
            turnEl.innerHTML = `
                <div class="empty-tab-card" style="max-width:680px;margin:2rem auto;text-align:left;">
                    <p style="margin-bottom:1rem;color:var(--ink-1);line-height:1.55;">${escapeHtml(currentAnalysis.summary)}</p>
                    <button type="button" class="btn-primary btn-send-sm" id="btn-retry-oos">Modifier la saisie</button>
                </div>
            `;
            turnEl.querySelector('#btn-retry-oos')?.addEventListener('click', () => {
                welcomeView.hidden = false;
                conversationView.hidden = true;
                btnNewChat.hidden = true;
                inputText.value = displayPrompt || activeBaseText;
                updateAnalyzeButtonState();
                inputText.focus();
            });
            isBusy = false;
            return;
        }

        // Afficher immédiatement l'onglet Synthèse puis précharger en silence les vues détaillées et les pancartes
        currentAnalysis._displayPrompt = bubbleText;
        saveToSessionHistory(activeBaseText, bubbleText, currentAnalysis);
        renderMainAnalysisTurn(turnEl, currentAnalysis, 'summary');

        const bgPayload = { text: activeBaseText, options: reqOptions };
        const activeRef = currentAnalysis;
        fetchExecutiveSummary(turnEl, bgPayload, activeRef, runSignal).finally(() => {
            if (activeRef !== currentAnalysis || runSignal.aborted) return;
            let secondaryBg = Promise.resolve();
            if ((activeRef.risk_scenarios || []).length && !activeRef._scenarioNarratives) {
                secondaryBg = fetchScenarioNarratives(turnEl, bgPayload, activeRef, runSignal);
            } else if (!activeRef._refSummaries) {
                secondaryBg = fetchReferentielSummaries(turnEl, bgPayload, activeRef, runSignal);
            }
            secondaryBg.finally(() => prefetchVisibleNodeSummaries(activeRef, runSignal));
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

async function fetchScenarioNarratives(turnEl, payload, analysisRef, signal = null) {
    if (!analysisRef || analysisRef._scenarioNarrativesPromise) {
        return analysisRef?._scenarioNarrativesPromise || Promise.resolve();
    }
    const statusNote = turnEl.querySelector('.turn-model-note');
    const run = (async () => {
        try {
            const resp = await fetch(`${API_BASE}/narrate-scenarios`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
                signal: signal || bgAbortController?.signal,
            });
            if (!resp.ok || analysisRef !== currentAnalysis) return;
            const data = await resp.json();
            if (analysisRef !== currentAnalysis) return;
            analysisRef._scenarioNarratives = data.narratives || {};
            const sec = data.elapsed_ms != null ? ` · ${(data.elapsed_ms / 1000).toFixed(1)} s` : '';
            analysisRef._scenarioMeta = `Scénarios reformulés en langage clair (${data.llm_model || 'local'}${sec}) · Ancrés sur le graphe officiel`;
            applyScenarioNarrativesToDom(turnEl, analysisRef._scenarioNarratives);
            if (statusNote && analysisRef._activeTab === 'risks') {
                statusNote.textContent = analysisRef._scenarioMeta;
            }
        } catch {
            // Les scénarios déterministes issus du graphe sont déjà affichés
        } finally {
            analysisRef._scenarioNarrativesPromise = null;
        }
    })();
    analysisRef._scenarioNarrativesPromise = run;
    return run;
}

async function fetchReferentielSummaries(turnEl, payload, analysisRef, signal = null) {
    if (!analysisRef || analysisRef._refSummariesPromise) {
        return analysisRef?._refSummariesPromise || Promise.resolve();
    }
    const statusNote = turnEl.querySelector('.turn-model-note');
    const run = (async () => {
        try {
            const resp = await fetch(`${API_BASE}/referentiel-summaries`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
                signal: signal || bgAbortController?.signal,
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
            if (analysisRef !== currentAnalysis) return;
            turnEl.querySelectorAll('.ref-summary-loading').forEach(el => {
                el.classList.remove('ref-summary-loading');
                el.textContent = el.dataset.fallback || 'Cliquez ci-dessous pour consulter les éléments officiels retenus.';
            });
            if (statusNote) statusNote.textContent = 'Mode déterministe actif · Cliquez sur un référentiel pour voir les textes officiels';
        } finally {
            analysisRef._refSummariesPromise = null;
        }
    })();
    analysisRef._refSummariesPromise = run;
    return run;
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

function renderComplianceBlock(rules, excludedReasons, posture) {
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
                        <summary>+ ${moreRules.length} autre${moreRules.length > 1 ? 's' : ''} obligation${moreRules.length > 1 ? 's' : ''} applicable${moreRules.length > 1 ? 's' : ''} (${moreRules.map(r => escapeHtml(r.article_ref)).join(', ')}) ▾</summary>
                        <div class="compliance-rules-grid" style="margin-top:0.6rem;">
                            ${moreRules.map(renderComplianceRuleCard).join('')}
                        </div>
                    </details>
                ` : ''}
            </div>
        ` : '<div class="empty-tab-card">Aucune obligation AI Act spécifique détectée sur cette saisie. Consultez l\'onglet <strong>Référentiels</strong> pour les bonnes pratiques de gouvernance.</div>'}

        ${excludedReasons.length ? `
            <details class="excluded-compact">
                <summary>Articles volontairement écartés pour votre cas (${excludedReasons.length}) ▾</summary>
                <ul>
                    ${excludedReasons.map(ex => `<li>${escapeHtml(ex)}</li>`).join('')}
                </ul>
            </details>
        ` : ''}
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
            const firstSn = (sc.source_nodes || [])[0] || {};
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

async function fetchExecutiveSummary(turnEl, payload, analysisRef, signal = null) {
    if (!analysisRef || analysisRef._overviewPromise) return analysisRef?._overviewPromise || Promise.resolve();
    const run = (async () => {
        try {
            const resp = await fetch(`${API_BASE}/overview`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
                signal: signal || bgAbortController?.signal,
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
        } finally {
            analysisRef._overviewPromise = null;
        }
    })();
    analysisRef._overviewPromise = run;
    return run;
}

function renderDossierHeader(analysis, role, qual) {
    const promptText = analysis._displayPrompt || activeBaseText || '';
    return `
        <header class="dossier-header">
            <div class="dossier-header-main">
                <div class="dossier-context-row">
                    <p class="dossier-prompt" id="dossier-prompt-text" title="Cliquer pour afficher tout le texte">${escapeHtml(promptText)}</p>
                    <div class="dossier-meta-pills">
                        ${role !== 'Non précisé' ? `<span class="vkpi-role">${escapeHtml(role)}</span>` : ''}
                        ${qual ? `<span class="tag tag-official">${escapeHtml(qual)}</span>` : ''}
                    </div>
                </div>
                <div class="dossier-header-actions">
                    <button type="button" class="btn-ghost-sm" id="btn-edit-prompt-toggle">Modifier</button>
                    <details class="export-menu">
                        <summary class="mode-switch-btn">Exporter ▾</summary>
                        <div class="export-dropdown">
                            <button type="button" class="export-opt" id="btn-inline-pdf">Note PDF / Imprimer</button>
                            <button type="button" class="export-opt" id="btn-inline-md">Rapport Markdown (.md)</button>
                            <button type="button" class="export-opt" id="btn-open-qa">Synthèse CODIR / Question…</button>
                            <button type="button" class="export-opt" id="btn-open-audit">Trace &amp; exclusions (audit)</button>
                        </div>
                    </details>
                </div>
            </div>
            <div class="inline-edit-box" id="inline-edit-box" hidden>
                <textarea id="inline-edit-textarea" rows="3">${escapeHtml(activeBaseText)}</textarea>
                <div class="inline-edit-actions">
                    <button type="button" class="mode-link" id="btn-cancel-edit">Annuler</button>
                    <button type="button" class="btn-primary btn-send-sm" id="btn-apply-edit">Réanalyser</button>
                </div>
            </div>
        </header>
    `;
}

function renderEnterpriseTabs(activeTab, scenariosCount, rulesCount, refCount) {
    return `
        <nav class="enterprise-tabs" role="tablist" aria-label="Vues de l'analyse">
            <button type="button" role="tab" aria-selected="${activeTab === 'summary'}" class="ent-tab ${activeTab === 'summary' ? 'active' : ''}" data-tab="summary">
                Synthèse
            </button>
            <button type="button" role="tab" aria-selected="${activeTab === 'risks'}" class="ent-tab ${activeTab === 'risks' ? 'active' : ''}" data-tab="risks">
                Risques <span class="ent-tab-count">${scenariosCount}</span>
            </button>
            <button type="button" role="tab" aria-selected="${activeTab === 'compliance'}" class="ent-tab ${activeTab === 'compliance' ? 'active' : ''}" data-tab="compliance">
                Conformité <span class="ent-tab-count">${rulesCount}</span>
            </button>
            <button type="button" role="tab" aria-selected="${activeTab === 'referentiels'}" class="ent-tab ${activeTab === 'referentiels' ? 'active' : ''}" data-tab="referentiels">
                Référentiels <span class="ent-tab-count">${refCount}</span>
            </button>
        </nav>
    `;
}

function renderAllReferentielsStage(refCounts, cachedSummaries, activeFilter = 'all', searchQuery = '') {
    const riskCount = refCounts.filter(r => RISK_REFERENTIELS.has(r.id)).length;
    const compCount = refCounts.filter(r => COMPLIANCE_REFERENTIELS.has(r.id)).length;
    const q = (searchQuery || '').trim().toLowerCase();
    const listKeys = [
        'obligations_exigences', 'recommandations_methodes', 'risques_techniques_attaque',
        'vulnerabilites', 'dommages', 'objectifs_controle', 'mesures', 'sanctions_echeances',
    ];
    const matchesSearch = (rc) => {
        if (!q) return true;
        const lbl = (REFERENTIEL_LABELS[rc.id] || rc.id).toLowerCase();
        if (lbl.includes(q) || rc.id.toLowerCase().includes(q)) return true;
        if ((cachedSummaries?.[rc.id] || '').toLowerCase().includes(q)) return true;
        for (const k of listKeys) {
            for (const it of (rc.data?.[k] || [])) {
                if (`${it.title || ''} ${it.source_ref || ''} ${it.short_summary || ''}`.toLowerCase().includes(q)) {
                    return true;
                }
            }
        }
        return false;
    };
    const visible = refCounts.filter(r => {
        if (activeFilter === 'risk' && !RISK_REFERENTIELS.has(r.id)) return false;
        if (activeFilter === 'compliance' && !COMPLIANCE_REFERENTIELS.has(r.id)) return false;
        return matchesSearch(r);
    });
    return `
        <div class="all-refs-stage">
            <div class="all-refs-head">
                <div>
                    <span class="block-kicker">Bibliothèque des référentiels mobilisés</span>
                    <span class="block-sub">Dépliez un référentiel pour consulter tous les articles, techniques et mesures officiels reliés à votre cas</span>
                </div>
                <div class="ref-controls-row">
                    <input type="search" id="ref-search-input" class="ref-search-input" value="${escapeHtml(searchQuery)}" placeholder="Filtrer (ex. Art. 50, MCP, ISO…)" aria-label="Filtrer les référentiels" />
                    <div class="ref-filter-pills">
                        <button type="button" class="mode-link ${activeFilter === 'all' ? 'active' : ''}" data-ref-filter="all">Tous (${refCounts.length})</button>
                        ${riskCount ? `<button type="button" class="mode-link ${activeFilter === 'risk' ? 'active' : ''}" data-ref-filter="risk">Risques (${riskCount})</button>` : ''}
                        ${compCount ? `<button type="button" class="mode-link ${activeFilter === 'compliance' ? 'active' : ''}" data-ref-filter="compliance">Conformité (${compCount})</button>` : ''}
                    </div>
                </div>
            </div>
            ${visible.length ? `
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
                                        ${escapeHtml(cachedTxt || rc.fallback || 'Synthèse en cours…')}
                                    </div>
                                </summary>
                                <div class="ref-summary-body" data-ref-body="${escapeHtml(rc.id)}"></div>
                            </details>
                        `;
                    }).join('')}
                </div>
            ` : '<div class="empty-tab-card">Aucun référentiel ne correspond à ce filtre.</div>'}
        </div>
    `;
}

function renderMainAnalysisTurn(turnEl, analysis, forcedTab = null) {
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

    const activeTab = forcedTab || analysis._activeTab || 'summary';
    analysis._activeTab = activeTab;
    const activeMode = activeTab === 'compliance' ? 'compliance_audit' : 'risk_direct';
    analysis._activeMode = activeMode;
    const isRiskMode = activeTab === 'risks';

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

    if (currentCy) { currentCy.destroy(); currentCy = null; }

    const headerHtml = renderDossierHeader(analysis, role, qual);
    const tabsHtml = renderEnterpriseTabs(activeTab, scenarios.length, rules.length, refCounts.length);
    let bodyHtml = '';

    if (activeTab === 'summary') {
        const ov = analysis._overview || buildDeterministicOverview(analysis);
        const isPolished = Boolean(analysis._overview);
        const renderChip = (item, label, extraCls = '') => {
            if (!label) return '';
            if (item.node_id) {
                return `<button type="button" class="ov-chip ${extraCls}" data-open-id="${escapeHtml(item.node_id)}" title="${escapeHtml(item.point || '')}">${escapeHtml(label)}</button>`;
            }
            return `<span class="ov-chip ${extraCls}" title="${escapeHtml(item.point || '')}">${escapeHtml(label)}</span>`;
        };
        const confProse = ov.conformite_synthese || (ov.conformite.length ? 'Synthèse conformité en cours…' : 'Aucune obligation AI Act spécifique détectée sur cette saisie.');
        const riskProse = ov.risques_synthese || (ov.risques.length ? 'Synthèse des risques en cours…' : 'Question réglementaire pure — décrivez une architecture technique pour évaluer les risques cyber.');
        const measProse = ov.mesures_synthese || (ov.mesures.length ? 'Synthèse des mesures prioritaires en cours…' : 'Consultez les référentiels officiels pour les mesures de contrôle détaillées.');

        bodyHtml = `
            <section class="ov-hero">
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
                        <button type="button" class="ov-pillar-link" data-tab="compliance">
                            Détail conformité →
                        </button>
                    </footer>
                </article>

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
                        <button type="button" class="ov-pillar-link" data-tab="risks">
                            Scénarios &amp; cartographie →
                        </button>
                    </footer>
                </article>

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
                        <button type="button" class="ov-pillar-link" data-tab="referentiels">
                            Référentiels officiels (${refCounts.length}) →
                        </button>
                    </footer>
                </article>
            </div>

            <div class="turn-status-line turn-status-split">
                <button type="button" class="btn-ghost-sm" id="btn-copy-summary">Copier la synthèse</button>
                <span class="turn-model-note" id="exec-summary-meta">
                    ${escapeHtml(analysis._overviewMeta || 'Synthèse en cours (ancrée sur le graphe officiel)…')}
                </span>
            </div>
        `;
    } else if (activeTab === 'referentiels') {
        bodyHtml = renderAllReferentielsStage(refCounts, analysis._refSummaries, analysis._refFilter || 'all', analysis._refQuery || '');
    } else {
        const primaryContentHtml = isRiskMode
            ? (scenarios.length
                ? renderRiskScenariosBlock(scenarios, actions)
                : '<div class="empty-tab-card">Aucun scénario technique détecté sur cette saisie. Ajoutez des détails d\'architecture via <strong>Modifier</strong> pour cartographier les chemins d\'attaque.</div>')
            : renderComplianceBlock(rules, excludedReasons, rr.compliance_posture || '');
        const tabStatusNote = isRiskMode
            ? (analysis._scenarioMeta || (scenarios.length ? 'Ancré sur les référentiels officiels (MITRE ATLAS, OWASP, D3FEND, NIST)' : ''))
            : 'Ancré sur le texte officiel AI Act (UE 2024/1689 + Omnibus 2026/1744)';

        bodyHtml = `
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

            <div class="workbench-split">
                <div class="workbench-left">
                    ${primaryContentHtml}
                    <div class="turn-status-line">
                        <span class="turn-model-note">${escapeHtml(tabStatusNote)}</span>
                    </div>
                </div>

                <aside class="workbench-right">
                    <div class="card-block graph-card graph-card-sticky">
                        <div class="card-block-head">
                            <div>
                                <span class="block-kicker">${isRiskMode ? 'Cartographie des risques' : 'Cartographie réglementaire'}</span>
                            </div>
                            <div class="graph-mode-switch">
                                <button type="button" class="mode-link active" data-gmode="decision">${isRiskMode ? 'Chemins' : 'Obligations'}</button>
                                <button type="button" class="mode-link" data-gmode="radial" title="Vue en étoile centrée sur les référentiels">Référentiels</button>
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

    turnEl.innerHTML = `${headerHtml}${tabsHtml}${bodyHtml}`;

    // Bascule clic sur la ligne du prompt pour déplier/replier
    turnEl.querySelector('#dossier-prompt-text')?.addEventListener('click', (e) => {
        e.currentTarget.classList.toggle('dossier-prompt-expanded');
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
        const updated = (editTa?.value.trim() || '').slice(0, 7950);
        if (!updated) return;
        attachedDoc = null;
        if (attachedDocPill) attachedDocPill.hidden = true;
        startNewAnalysis(updated, updated);
    });

    const switchTab = (nextTab) => {
        if (!nextTab || nextTab === activeTab) return;
        renderMainAnalysisTurn(turnEl, analysis, nextTab);
        const bgPayload = { text: activeBaseText, options: { depth: 2, include_unreviewed: true, include_brief: false, language: 'fr' } };
        if (nextTab === 'summary' && !analysis._overview) {
            fetchExecutiveSummary(turnEl, bgPayload, analysis);
        } else if ((nextTab === 'compliance' || nextTab === 'referentiels') && !analysis._refSummaries) {
            fetchReferentielSummaries(turnEl, bgPayload, analysis);
        } else if (nextTab === 'risks' && !analysis._scenarioNarratives && (analysis.risk_scenarios || []).length) {
            fetchScenarioNarratives(turnEl, bgPayload, analysis);
        }
    };

    const openById = (id, ref = '', nodeMeta = null) => {
        if (id) {
            const found = itemsById.get(id);
            if (found) {
                openModal(found.item, found.referentiel);
                return;
            }
        }
        if (nodeMeta) {
            openArchitectureConceptModal(nodeMeta, analysis);
        }
    };

    turnEl.querySelectorAll('[data-tab]').forEach(btn => {
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });
    turnEl.querySelectorAll('[data-open-id]').forEach(btn => {
        btn.addEventListener('click', () => openById(btn.dataset.openId));
    });

    // Menu Exporter (unique menu d'actions secondaires)
    const closeExportMenu = () => {
        const det = turnEl.querySelector('.export-menu');
        if (det) det.open = false;
    };
    turnEl.querySelector('#btn-inline-pdf')?.addEventListener('click', () => { closeExportMenu(); openPrintableDossier(); });
    turnEl.querySelector('#btn-inline-md')?.addEventListener('click', () => { closeExportMenu(); exportMarkdown(); });
    turnEl.querySelector('#btn-open-qa')?.addEventListener('click', () => {
        closeExportMenu();
        if (qaModal) { qaModal.showModal(); qaInput?.focus(); }
    });
    turnEl.querySelector('#btn-open-audit')?.addEventListener('click', () => { closeExportMenu(); openAuditModal(analysis); });

    // Copier la synthèse en 1 clic (Teams / Slack / mail)
    turnEl.querySelector('#btn-copy-summary')?.addEventListener('click', async (e) => {
        const btn = e.currentTarget;
        const ov = analysis._overview || buildDeterministicOverview(analysis);
        const clip = [
            `Synthèse IA × Cyber — ${role}${qual ? ` (${qual})` : ''}`,
            '',
            ov.headline || '',
            '',
            `• Conformité : ${ov.conformite_synthese || (ov.conformite || []).map(c => `${c.ref} ${c.point}`).join(' ; ')}`,
            `• Risques clés : ${ov.risques_synthese || (ov.risques || []).map(r => `${r.ref} ${r.point}`).join(' ; ')}`,
            `• Mesures prioritaires : ${ov.mesures_synthese || (ov.mesures || []).map(m => `${m.priority} ${m.point}`).join(' ; ')}`,
            '',
            '(Aide à l\'analyse Cartographe, pas un avis juridique)',
        ].join('\n');
        try {
            await navigator.clipboard.writeText(clip);
            btn.textContent = 'Copié ✓';
            setTimeout(() => { btn.textContent = 'Copier la synthèse'; }, 1800);
        } catch {
            btn.textContent = 'Copie impossible';
        }
    });

    // Filtre par famille & recherche instantanée EN PLACE sur l'onglet Référentiels (sans perdre le focus ni fermer les <details>)
    const applyRefFiltersInPlace = () => {
        const fType = analysis._refFilter || 'all';
        const q = (analysis._refQuery || '').trim().toLowerCase();
        const listKeys = [
            'obligations_exigences', 'recommandations_methodes', 'risques_techniques_attaque',
            'vulnerabilites', 'dommages', 'objectifs_controle', 'mesures', 'sanctions_echeances',
        ];
        const cards = turnEl.querySelectorAll('details.ref-summary-card[data-ref-card]');
        let shown = 0;
        cards.forEach(card => {
            const rid = card.dataset.refCard;
            const rc = refCounts.find(x => x.id === rid);
            let ok = Boolean(rc);
            if (ok && fType === 'risk' && !RISK_REFERENTIELS.has(rid)) ok = false;
            if (ok && fType === 'compliance' && !COMPLIANCE_REFERENTIELS.has(rid)) ok = false;
            if (ok && q) {
                const lbl = (REFERENTIEL_LABELS[rid] || rid).toLowerCase();
                let hit = lbl.includes(q) || rid.toLowerCase().includes(q) || (analysis._refSummaries?.[rid] || '').toLowerCase().includes(q);
                if (!hit) {
                    outer: for (const k of listKeys) {
                        for (const it of (rc.data?.[k] || [])) {
                            if (`${it.title || ''} ${it.source_ref || ''} ${it.short_summary || ''}`.toLowerCase().includes(q)) {
                                hit = true;
                                break outer;
                            }
                        }
                    }
                }
                ok = hit;
            }
            card.hidden = !ok;
            if (ok) shown += 1;
        });
        let emptyEl = turnEl.querySelector('#ref-empty-filter');
        if (shown === 0) {
            if (!emptyEl) {
                emptyEl = document.createElement('div');
                emptyEl.id = 'ref-empty-filter';
                emptyEl.className = 'empty-tab-card';
                emptyEl.textContent = 'Aucun référentiel ne correspond à ce filtre.';
                turnEl.querySelector('.ref-summary-cards')?.after(emptyEl);
            }
            emptyEl.hidden = false;
        } else if (emptyEl) {
            emptyEl.hidden = true;
        }
    };
    turnEl.querySelectorAll('[data-ref-filter]').forEach(btn => {
        btn.addEventListener('click', () => {
            analysis._refFilter = btn.dataset.refFilter;
            turnEl.querySelectorAll('[data-ref-filter]').forEach(b => b.classList.toggle('active', b === btn));
            applyRefFiltersInPlace();
        });
    });
    const refSearchEl = turnEl.querySelector('#ref-search-input');
    if (refSearchEl) {
        refSearchEl.addEventListener('input', () => {
            analysis._refQuery = refSearchEl.value;
            applyRefFiltersInPlace();
        });
    }

    // Dépliage paresseux des référentiels officiels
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

    if (activeTab !== 'risks' && activeTab !== 'compliance') return;

    const filteredDecisionGraph = filterDecisionGraphForMode(analysis.decision_graph, activeMode);
    if (analysis._scenarioNarratives) applyScenarioNarrativesToDom(turnEl, analysis._scenarioNarratives);

    const cyContainer = turnEl.querySelector('#cy-decision');
    currentCy = renderDecisionGraph(cyContainer, filteredDecisionGraph, { onNodeClick: openById });

    turnEl.querySelector('#btn-cy-fit')?.addEventListener('click', () => {
        if (currentCy) { currentCy.resize(); currentCy.fit(undefined, 20); }
    });

    turnEl.querySelectorAll('[data-threat-id]').forEach(card => {
        const tid = card.dataset.threatId;
        if (!tid) return;
        card.addEventListener('mouseenter', () => highlightDecisionScenario(currentCy, tid));
        card.addEventListener('mouseleave', () => highlightDecisionScenario(currentCy, null));
    });

    // 2 vues de graphe propres : Chemins/Obligations | Référentiels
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
            if (btn.dataset.gmode === 'radial') {
                currentCy = renderReferentielSpiderGraph(cyContainer, analysis, { onNodeClick: openById, activeMode });
                if (graphFoot) graphFoot.innerHTML = radialFootHtml;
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
    const gde = rr.graph_driven_evidence || [];
    const rp = rr.role_profile || null;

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
            ${(rp || gde.length) ? `
                <div>
                    <div class="drawer-group-title">Preuves Graph-Driven (ontologie typée)</div>
                    ${rp ? `
                        <div style="margin-bottom:0.45rem;color:var(--ink-2);line-height:1.45;">
                            <strong>Profil acteur :</strong> ${escapeHtml(rp.role_label || rp.actor_role || '')}
                            ${(rp.key_articles && rp.key_articles.length) ? ` · <span style="font-family:var(--font-mono);font-size:0.74rem;">${escapeHtml(rp.key_articles.join(', '))}</span>` : ''}
                            ${rp.liability_scope ? `<div style="font-size:0.76rem;color:var(--ink-3);margin-top:0.15rem;">${escapeHtml(rp.liability_scope)}</div>` : ''}
                        </div>
                    ` : ''}
                    ${gde.length ? `
                        <div style="display:flex;flex-direction:column;gap:0.35rem;">
                            ${gde.map(ev => {
                                const compLabel = (ev.concept_labels && ev.concept_labels.length) ? ev.concept_labels.join(' · ') : (ev.component || '');
                                return `
                                <div style="padding:0.4rem 0.55rem;border:1px solid var(--border);border-radius:6px;background:var(--surface-2);">
                                    <div style="display:flex;flex-wrap:wrap;align-items:center;gap:0.35rem;">
                                        <strong>${escapeHtml(compLabel)}</strong>
                                        ${ev.sensitivity_level ? `<span class="tag tag-inferred">Sensibilité ${escapeHtml(ev.sensitivity_level)}</span>` : ''}
                                        <span class="tag">${Number(ev.targets_count || 0)} menaces TARGETS</span>
                                        <span class="tag tag-validated">${Number(ev.mitigates_count || 0)} contrôles MITIGATES</span>
                                    </div>
                                    ${(ev.top_attack_codes && ev.top_attack_codes.length) ? `<div style="font-size:0.74rem;color:var(--ink-3);margin-top:0.2rem;font-family:var(--font-mono);">Attaques : ${escapeHtml(ev.top_attack_codes.join(' · '))}</div>` : ''}
                                    ${(ev.top_defense_codes && ev.top_defense_codes.length) ? `<div style="font-size:0.74rem;color:var(--ink-3);margin-top:0.1rem;font-family:var(--font-mono);">Défenses : ${escapeHtml(ev.top_defense_codes.join(' · '))}</div>` : ''}
                                </div>`;
                            }).join('')}
                        </div>
                    ` : ''}
                </div>
            ` : ''}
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

// ===== UTILITAIRES : MARKDOWN SÛR, INDEXATION, MODALE, EXPORTS =====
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
    return String(text ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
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

async function prefetchVisibleNodeSummaries(analysisRef, signal = null) {
    if (!analysisRef || analysisRef !== currentAnalysis || signal?.aborted) return;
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
        if (analysisRef !== currentAnalysis || signal?.aborted) return;
        const found = itemsById.get(id);
        if (!found) continue;
        await fetchOrGetNodeSummary(found.item, found.referentiel);
    }
}

function openModal(item, referentiel) {
    currentModalItemId = item.id;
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
    if (excerptDetails) {
        excerptDetails.hidden = false;
        excerptDetails.open = false;
        const sumTitle = excerptDetails.querySelector('summary');
        if (sumTitle) sumTitle.textContent = "Voir l'extrait officiel ▾";
    }

    document.getElementById('modal-ref').textContent = `Réf. : ${item.source_ref || '—'}`;
    document.getElementById('modal-version').textContent = `Version : ${item.badges?.version || '—'}`;

    const urlLink = document.getElementById('modal-url');
    const safeUrl = /^https?:\/\//i.test(item.source_url || '') ? item.source_url : '';
    if (safeUrl) { urlLink.href = safeUrl; urlLink.hidden = false; }
    else { urlLink.removeAttribute('href'); urlLink.hidden = true; }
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
                const cleanFallback = (item.short_summary && item.short_summary.trim().length >= 20)
                    ? item.short_summary
                    : excerptText.slice(0, 260);
                sumEl.textContent = cleanFallback;
                if (metaEl) metaEl.textContent = '';
            }
        });
    }
    itemModal.showModal();
}

const ARCH_CONCEPT_GUIDES = [
    {
        match: /rag|vector|donn[ée]es\s+sensibles|base\s+documentaire/i,
        title: 'Base documentaire RAG & Index vectoriel',
        brief: 'Un système RAG (Retrieval-Augmented Generation) va chercher des extraits de documents internes (contrats, dossiers, PII) dans une base vectorielle pour enrichir les réponses du LLM. Sans contrôle d\'accès (ACL) propagé jusqu\'aux chunks vectoriels, n\'importe quel utilisateur ou prompt piégé peut exfiltrer des informations confidentielles.',
    },
    {
        match: /mcp|agent|outil|erp|api\s+d['’]action|ex[ée]cution|autonomie/i,
        title: 'Agent autonome, Serveur MCP & Outils connectés',
        brief: 'Un agent IA relié via MCP (Model Context Protocol) ou API peut déclencher des actions réelles (écritures ERP/CRM, virements, tickets, exécution de code). C\'est une surface critique : une simple injection de prompt peut détourner l\'agent pour abuser de ses droits.',
    },
    {
        match: /multi-?agent|m[ée]moire/i,
        title: 'Orchestration Multi-Agents & Mémoire persistante',
        brief: 'Plusieurs agents spécialisés se transmettent des tâches et partagent une mémoire entre sessions. Si un agent peu privilégié ou la mémoire partagée est empoisonnée, une instruction malveillante peut persister dans le temps et escalader vers un agent critique.',
    },
    {
        match: /siem|soc|edr|d[ée]tection/i,
        title: 'Surface SOC, SIEM & Confinement EDR',
        brief: 'L\'IA assiste le tri d\'alertes de sécurité ou propose des actions d\'isolation de postes (EDR). Un attaquant peut injecter des instructions dans des champs de logs (User-Agent, DNS) pour masquer une intrusion ou provoquer un faux confinement sur un serveur critique.',
    },
    {
        match: /mlops|poids|cha[îi]ne|supply\s*chain|open-?weights|entra[îi]nement/i,
        title: 'Pipeline MLOps, Poids & Chaîne d\'approvisionnement',
        brief: 'Regroupe les jeux de données d\'entraînement, les poids du modèle (ex. open-weights) et les connecteurs tiers. Des artefacts non signés (format pickle) ou un corpus contaminé peuvent introduire une porte dérobée silencieuse ou exécuter du code au chargement.',
    },
    {
        match: /inf[ée]rence|exposition\s+externe/i,
        title: 'API d\'inférence & Exposition externe',
        brief: 'Point d\'accès réseau permettant d\'interroger le modèle en production. Sans quotas stricts ni masquage des scores de confiance, un attaquant peut saturer les GPU (DoS), reconstruire le modèle par requêtes répétées (extraction) ou deviner si une personne figure dans les données d\'entraînement.',
    },
    {
        match: /edge|iot|capteur|embarqu/i,
        title: 'IA embarquée (Edge / IoT) & Capteurs',
        brief: 'Modèle déployé directement sur un équipement physique (caméra, véhicule, machine, terminal). Il cumule deux risques : l\'attaque physique/optique sur les capteurs (évasion) et l\'extraction locale des poids du modèle si l\'appareil est accessible physiquement.',
    },
    {
        match: /messagerie|identit[ée]|ing[ée]nierie\s+sociale|entr[ée]es\s+utilisateur|prompt/i,
        title: 'Entrées non fiables, Messagerie & Prompts',
        brief: 'Tout contenu venant de l\'extérieur (emails clients, pièces jointes, saisies utilisateurs) qui entre dans le contexte du modèle. Tant que ces données ne sont pas strictement isolées des instructions système, elles peuvent servir de vecteur d\'injection indirecte ou d\'ingénierie sociale.',
    },
    {
        match: /shadow\s*ai|postes\s+de\s+travail|usages\s+tiers/i,
        title: 'Shadow AI & Usages non encadrés',
        brief: 'Utilisation d\'outils IA grand public par les collaborateurs en dehors du cadre contractuel de l\'entreprise (copier-coller de code source, contrats ou données personnelles), créant une fuite directe de secrets d\'affaires hors périmètre maîtrisé.',
    },
    {
        match: /m[ée]dia|deepfake|transparence|synth[ée]tique/i,
        title: 'Génération de contenus synthétiques & Médias',
        brief: 'Production d\'audio, d\'images ou de vidéos générés par IA. Sans tatouage numérique lisible par machine (watermark / C2PA) ni mention explicite, ces contenus exposent à des risques d\'usurpation et de non-conformité aux obligations de transparence AI Act (Art. 50).',
    },
    {
        match: /d[ée]cision|supervision|mod[èe]le/i,
        title: 'Modèle décisionnel & Supervision humaine',
        brief: 'Système qui note, classe ou assiste des décisions ayant un impact sur des personnes (RH, crédit, santé). Les enjeux clés sont les biais discriminatoires sur données historiques, le biais d\'automatisation (sur-confiance humaine) et la traçabilité des décisions.',
    },
];

function openArchitectureConceptModal(nodeMeta, analysis) {
    currentModalItemId = null;
    const rr = analysis?.reasoning_report || {};
    const fs = rr.fact_sheet || {};
    const exec = analysis?.executive_summary || {};
    const rawLabel = String(nodeMeta?.label || 'Votre architecture').replace(/\n/g, ' — ').trim();
    const isRootContext = nodeMeta?.roleKind === 'context' || nodeMeta?.id === 'dg:context';

    let displayTitle = rawLabel;
    let briefText = '';
    let detailsText = '';

    if (isRootContext) {
        const role = exec.role || 'Non précisé';
        const qual = rr.qualification_label || exec.qualification_hint || 'Système IA analysé';
        const compLabels = {
            llm: 'LLM / Modèle génératif',
            chatbot: 'Chatbot conversationnel',
            rag_vector_db: 'Base documentaire RAG',
            agent_autonomous: 'Agent autonome',
            mcp_tools: 'Serveur MCP / Outils',
            multi_agent: 'Multi-agents / Mémoire',
            siem_soc: 'SOC / SIEM / EDR',
            mlops_pipeline: 'Pipeline MLOps',
            inference_api: 'API d\'inférence',
            edge_iot: 'Edge AI / Capteurs',
            predictive_scoring: 'Scoring / Décision prédictive',
            biometrics: 'Biométrie',
            media_generation: 'Génération média',
            third_party_saas: 'Service IA / SaaS tiers',
        };
        const comps = (fs.components || []).map(c => compLabels[c] || c);
        const existing = fs.existing_controls || [];
        const missing = fs.missing_controls || [];
        displayTitle = `Votre architecture IA (${role})`;
        briefText = `Ce nœud représente le périmètre global de votre système tel que Cartographe l'a modélisé à partir de votre saisie. Rôle retenu : ${role} · Repère réglementaire : ${qual}.`;
        const parts = [];
        if (comps.length) parts.push(`Composants détectés : ${comps.join(', ')}.`);
        if (existing.length) parts.push(`Contrôles existants pris en compte : ${existing.join(', ')}.`);
        if (missing.length) parts.push(`Manques signalés : ${missing.join(', ')}.`);
        if (analysis?._displayPrompt) parts.push(`Saisie analysée : ${analysis._displayPrompt}`);
        detailsText = parts.join('\n\n') || 'Système IA décrit dans votre saisie.';
    } else {
        const guide = ARCH_CONCEPT_GUIDES.find(g => g.match.test(rawLabel));
        displayTitle = guide ? `${rawLabel}` : rawLabel;
        briefText = guide
            ? guide.brief
            : `« ${rawLabel} » correspond à une surface d'exposition identifiée dans votre architecture. Chaque flèche rouge reliée à ce bloc dans le graphe indique un scénario d'attaque concret qui exploite cette surface.`;
        const linkedScenarios = (analysis?.risk_scenarios || []).filter(sc =>
            (sc.surface || '').toLowerCase().includes(rawLabel.toLowerCase().slice(0, 12))
            || rawLabel.toLowerCase().includes((sc.surface || '').toLowerCase().slice(0, 12))
        );
        if (linkedScenarios.length) {
            detailsText = 'Scénarios reliés à cette surface :\n'
                + linkedScenarios.map(sc => `• ${sc.id} — ${sc.title} (Entrée : ${sc.step_1_entry || '—'})`).join('\n');
        } else {
            detailsText = `Notion d'architecture extraite de votre description pour relier vos composants techniques aux menaces et barrières des référentiels officiels.`;
        }
    }

    document.getElementById('modal-title').textContent = displayTitle;
    const officialSub = document.getElementById('modal-official-sub');
    if (officialSub) {
        officialSub.textContent = isRootContext ? 'Périmètre extrait de votre saisie' : 'Surface d\'exposition · Définition pédagogique';
        officialSub.hidden = false;
    }
    document.getElementById('modal-badges').innerHTML = `
        <span class="tag">${isRootContext ? 'Votre système' : 'Notion d\'architecture'}</span>
        <span class="tag tag-official">Explication pédagogique</span>
    `;
    const sumEl = document.getElementById('modal-llm-summary');
    const metaEl = document.getElementById('modal-summary-meta');
    sumEl.classList.remove('ref-summary-loading');
    sumEl.textContent = briefText;
    if (metaEl) metaEl.textContent = 'Définition locale';

    document.getElementById('modal-excerpt').textContent = detailsText;
    const excerptDetails = document.getElementById('modal-excerpt-details');
    if (excerptDetails) {
        excerptDetails.open = false;
        const sumTitle = excerptDetails.querySelector('summary');
        if (isRootContext && detailsText) {
            excerptDetails.hidden = false;
            if (sumTitle) sumTitle.textContent = 'Éléments détectés dans votre saisie ▾';
        } else if (!isRootContext && detailsText.startsWith('Scénarios reliés')) {
            excerptDetails.hidden = false;
            if (sumTitle) sumTitle.textContent = 'Scénarios reliés à cette surface ▾';
        } else {
            excerptDetails.hidden = true;
        }
    }

    document.getElementById('modal-ref').textContent = isRootContext ? 'Source : Fiche d\'architecture (FactSheet)' : 'Source : Modélisation Cartographe';
    document.getElementById('modal-version').textContent = '';
    const urlLink = document.getElementById('modal-url');
    if (urlLink) { urlLink.removeAttribute('href'); urlLink.hidden = true; }
    document.getElementById('modal-status').textContent = 'Statut : Contexte de votre analyse';

    itemModal.showModal();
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
        const badgeFor = (st) => {
            if (st === 'loaded') return '<span class="tag tag-validated">Chargé</span>';
            if (st === 'partial') return '<span class="tag tag-official">IDs publics</span>';
            return '<span class="tag tag-inferred">Non chargé (R9)</span>';
        };
        body.innerHTML = `<table class="resource-table">
            <thead><tr><th>Référentiel</th><th>Version</th><th>Statut</th><th>Éléments</th></tr></thead>
            <tbody>${rows.map(s => `<tr>
                <td><strong>${escapeHtml(REFERENTIEL_LABELS[s.source_id] || s.name)}</strong></td>
                <td style="font-family:var(--font-mono);font-size:0.75rem;">${escapeHtml(s.version)}</td>
                <td>${badgeFor(s.status)}</td>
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
    const ov = a._overview || buildDeterministicOverview(a);
    const notices = [...(rr.r9_notices || []), ...(rr.scope_notices || [])];
    const lines = [
        '# Analyse IA × Cyber — Cartographe',
        '',
        '> **Aide à l\'analyse, pas un avis juridique.**',
        '',
        `- **Contexte analysé :** ${(a._displayPrompt || activeBaseText || '').replace(/\s+/g, ' ').slice(0, 400)}`,
        `- **Rôle détecté :** ${exec.role || 'Non précisé'}`,
        `- **Repère réglementaire :** ${rr.qualification_label || exec.qualification_hint || '—'}`,
        '',
        '## Synthèse exécutive',
        '',
        ov.headline || '',
        '',
        `- **Conformité :** ${ov.conformite_synthese || (ov.conformite || []).map(c => `${c.ref} ${c.point}`).join(' ; ')}`,
        `- **Risques clés :** ${ov.risques_synthese || (ov.risques || []).map(r => `${r.ref} ${r.point}`).join(' ; ')}`,
        `- **Mesures prioritaires :** ${ov.mesures_synthese || (ov.mesures || []).map(m => `${m.priority} ${m.point}`).join(' ; ')}`,
        '',
    ];
    if (rr.compliance_posture) {
        lines.push(`> ${rr.compliance_posture}`, '');
    }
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
    if ((rr.excluded_reasons || []).length) {
        lines.push('## Articles volontairement écartés');
        rr.excluded_reasons.forEach(ex => lines.push(`- ${ex}`));
        lines.push('');
    }
    if (notices.length) {
        lines.push('## Périmètre & transparence des sources');
        notices.forEach(n => lines.push(`- ${n}`));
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
    const ov = a._overview || buildDeterministicOverview(a);
    const scenarios = a.risk_scenarios || [];
    const rules = rr.applicable_rules || [];
    const excluded = rr.excluded_reasons || [];
    const notices = [...(rr.r9_notices || []), ...(rr.scope_notices || [])];
    const now = new Date().toLocaleDateString('fr-FR', { day: '2-digit', month: 'long', year: 'numeric' });
    const promptCtx = (a._displayPrompt || activeBaseText || '').replace(/\s+/g, ' ').slice(0, 420);

    const html = `<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><title>Note d'analyse Cartographe</title>
    <style>
      body{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text",sans-serif;color:#111214;max-width:880px;margin:2rem auto;padding:0 1.5rem;line-height:1.55;font-size:13px;}
      header{border-bottom:2px solid #111214;padding-bottom:0.85rem;margin-bottom:1.25rem;display:flex;justify-content:space-between;align-items:flex-end;gap:1rem;}
      h1{margin:0;font-family:"Iowan Old Style",Georgia,serif;font-size:1.55rem;font-weight:500;}
      h2{font-family:ui-monospace,Menlo,monospace;font-size:0.78rem;text-transform:uppercase;letter-spacing:0.05em;color:#4B4E56;margin-top:1.35rem;border-bottom:1px solid #E5E4DF;padding-bottom:0.25rem;}
      .disc{border:1px solid #D6D5CE;background:#F9F9F7;color:#4B4E56;padding:0.22rem 0.55rem;border-radius:3px;font-size:0.72rem;}
      .print-btn{background:#111214;color:#fff;border:none;padding:0.42rem 0.85rem;border-radius:4px;cursor:pointer;font-size:0.78rem;}
      .ctx-box{background:#F9F9F7;border:1px solid #E5E4DF;border-radius:4px;padding:0.65rem 0.85rem;margin-bottom:1rem;color:#333;}
      .pillars{display:grid;grid-template-columns:repeat(3,1fr);gap:0.75rem;margin:0.75rem 0 1rem;}
      .pillar{border:1px solid #E5E4DF;border-radius:4px;padding:0.65rem 0.75rem;page-break-inside:avoid;}
      .pillar strong{display:block;font-family:ui-monospace,Menlo,monospace;font-size:0.7rem;text-transform:uppercase;color:#4B4E56;margin-bottom:0.35rem;}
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
    <div class="ctx-box"><strong>Contexte analysé :</strong> ${escapeHtml(promptCtx)}</div>
    <h2>Synthèse exécutive</h2>
    <p style="font-size:0.95rem;font-weight:500;margin:0.4rem 0 0.65rem;">${escapeHtml(ov.headline || '')}</p>
    <div class="pillars">
      <div class="pillar"><strong>Conformité</strong>${escapeHtml(ov.conformite_synthese || (ov.conformite || []).map(c => `${c.ref} ${c.point}`).join(' ; '))}</div>
      <div class="pillar"><strong>Risques clés</strong>${escapeHtml(ov.risques_synthese || (ov.risques || []).map(r => `${r.ref} ${r.point}`).join(' ; '))}</div>
      <div class="pillar"><strong>Mesures prioritaires</strong>${escapeHtml(ov.mesures_synthese || (ov.mesures || []).map(m => `${m.priority} ${m.point}`).join(' ; '))}</div>
    </div>
    ${rr.compliance_posture ? `<p style="color:#4B4E56;margin-bottom:0.85rem;"><em>${escapeHtml(rr.compliance_posture)}</em></p>` : ''}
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
    ${excluded.length ? `
      <h2>Articles volontairement écartés (${excluded.length})</h2>
      <ul style="color:#4B4E56;font-size:0.82rem;">${excluded.map(ex => `<li>${escapeHtml(ex)}</li>`).join('')}</ul>
    ` : ''}
    ${notices.length ? `
      <h2>Périmètre &amp; transparence des sources</h2>
      <ul style="color:#4B4E56;font-size:0.82rem;">${notices.map(n => `<li>${escapeHtml(n)}</li>`).join('')}</ul>
    ` : ''}
    </body></html>`;

    const w = window.open('', '_blank');
    if (w) {
        w.document.open();
        w.document.write(html);
        w.document.close();
    } else {
        alert('Impossible d\'ouvrir la fenêtre d\'impression : autorisez les fenêtres pop-up pour ce site ou utilisez l\'export Markdown.');
    }
}
