// web/app.js — Cartographe (Interface conversationnelle épurée façon Claude + Graphe décisionnel utile)
// Modules ES, sans bundler, Cytoscape.js vendoré

import {
    renderDecisionGraph,
    renderFullGraph,
    REFERENTIEL_COLORS,
    REFERENTIEL_LABELS,
} from './graph.js';

const API_BASE = '/v1';

// ===== ÉTAT DE SESSION (EN RAM UNIQUEMENT — R8) =====
let activeBaseText = '';
let currentAnalysis = null;
let itemsById = new Map();
let chatHistory = []; // [{ role: 'user'|'assistant', content: string }]
let isBusy = false;
let currentCy = null;
let attachedDoc = null; // { filename, kind, pages_or_slides, extracted_text }

const GAP_STORAGE_KEY = 'cartographe_gap_v1';
const implementedMeasures = new Set(JSON.parse(localStorage.getItem(GAP_STORAGE_KEY) || '[]'));

function saveGapState() {
    try { localStorage.setItem(GAP_STORAGE_KEY, JSON.stringify(Array.from(implementedMeasures))); } catch {}
}

// ===== EXEMPLES NATURELS =====
const EXAMPLES = {
    precise: "Nous sommes une banque française (déployeur). Un agent IA lit les emails entrants, interroge notre base vectorielle de contrats et appelle notre API ERP en écriture via un serveur MCP. Un humain valide uniquement les paiements > 10k€. Quels sont nos scénarios de risque et comment sécuriser cette architecture ?",
    question: "Conformité AI Act : notre DRH achète un outil SaaS américain de pré-sélection et scoring de CV et nous le fine-tunons sur nos 10 ans d'historique en France. Quelles obligations AI Act, risques de requalification Art. 25, clauses ISO 42001 et échéances s'appliquent ?",
    defense: "Notre SOC déploie un LLM open-weights auto-hébergé connecté au SIEM pour trier les alertes, enrichir avec de la CTI et proposer des playbooks de confinement EDR. Quels risques et quelles mesures MITRE ATLAS / D3FEND / NIST 800-53 mettre en place ?",
    mlops: "Nous construisons un pipeline MLOps (MLflow, modèles open-weights HuggingFace) qui déploie une API d'inférence publique de scoring financier. Quels sont les chemins d'attaque (empoisonnement, vol de modèle, saturation) et comment sécuriser directement ?",
};

// ===== DOM =====
const welcomeView = document.getElementById('welcome-view');
const conversationView = document.getElementById('conversation-view');
const chatThread = document.getElementById('chat-thread');
const inputText = document.getElementById('input-text');
const btnAnalyze = document.getElementById('btn-analyze');
const inputError = document.getElementById('input-error');
const followupInput = document.getElementById('followup-input');
const btnFollowup = document.getElementById('btn-followup');
const btnNewChat = document.getElementById('btn-new-chat');
const itemModal = document.getElementById('item-modal');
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

    // Exemples : remplit et lance directement
    document.querySelectorAll('.example-btn[data-example]').forEach(btn => {
        btn.addEventListener('click', () => {
            const ex = EXAMPLES[btn.dataset.example];
            if (ex) {
                attachedDoc = null;
                if (attachedDocPill) attachedDocPill.hidden = true;
                inputText.value = ex;
                updateAnalyzeButtonState();
                startNewAnalysis(ex, ex);
            }
        });
    });

    // Follow-up input façon Claude
    followupInput.addEventListener('input', () => {
        followupInput.style.height = 'auto';
        followupInput.style.height = Math.min(followupInput.scrollHeight, 140) + 'px';
        btnFollowup.disabled = followupInput.value.trim().length === 0 || isBusy;
    });
    followupInput.addEventListener('keydown', e => {
        if (e.key === 'Enter' && !e.shiftKey && !btnFollowup.disabled) {
            e.preventDefault();
            sendFollowup(followupInput.value.trim());
        }
    });
    btnFollowup.addEventListener('click', () => sendFollowup(followupInput.value.trim()));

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
        if (e.key === 'Escape') { itemModal.close(); resModal?.close(); }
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

    // Basculer immédiatement sur la vue conversation
    welcomeView.hidden = true;
    conversationView.hidden = false;
    btnNewChat.hidden = false;
    chatThread.innerHTML = '';

    appendUserBubble(bubbleText);

    const turnEl = document.createElement('article');
    turnEl.className = 'assistant-turn';
    turnEl.innerHTML = `<div class="turn-loading">Analyse du graphe officiel en cours…</div>`;
    chatThread.appendChild(turnEl);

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

        // Afficher immédiatement la vue adaptée dynamiquement à l'input (Risques directs OU Conformité)
        renderMainAnalysisTurn(turnEl, currentAnalysis);

        // En arrière-plan (non-bloquant) : reformulation des chemins d'attaque + résumés par référentiel
        const bgPayload = { text, options: reqOptions };
        if ((currentAnalysis.risk_scenarios || []).length) {
            fetchScenarioNarratives(turnEl, bgPayload, currentAnalysis);
        }
        fetchReferentielSummaries(turnEl, bgPayload, currentAnalysis);
    } catch (err) {
        turnEl.innerHTML = `<div class="error-banner">${escapeHtml(err.message)}</div>`;
    } finally {
        isBusy = false;
        btnFollowup.disabled = followupInput.value.trim().length === 0;
        followupInput.focus();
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

// ===== 2. QUESTION DE SUIVI CONVERSATIONNELLE =====
async function sendFollowup(question) {
    if (!question || !activeBaseText || isBusy) return;
    isBusy = true;
    followupInput.value = '';
    followupInput.style.height = 'auto';
    btnFollowup.disabled = true;

    appendUserBubble(question);

    const turnEl = document.createElement('article');
    turnEl.className = 'assistant-turn followup-turn';
    turnEl.innerHTML = `
        <div class="prose-block prose-stream"><span class="stream-cursor"></span></div>
        <div class="turn-foot-meta"><span class="turn-model-note">Rédaction ancrée sur l'analyse…</span></div>
    `;
    chatThread.appendChild(turnEl);
    turnEl.scrollIntoView({ behavior: 'smooth', block: 'end' });

    const proseEl = turnEl.querySelector('.prose-stream');
    const metaModelEl = turnEl.querySelector('.turn-model-note');

    try {
        const finalText = await streamIntoElement(
            {
                text: activeBaseText,
                options: { depth: 2, include_unreviewed: true, include_brief: false, language: 'fr' },
                followup_question: question,
                history: chatHistory.slice(-6),
            },
            proseEl,
            metaModelEl
        );
        chatHistory.push({ role: 'user', content: question });
        if (finalText) chatHistory.push({ role: 'assistant', content: finalText });
    } catch {
        proseEl.innerHTML = '<p style="color:var(--p0-ink);">Impossible de générer la réponse de suivi.</p>';
    } finally {
        isBusy = false;
        btnFollowup.disabled = followupInput.value.trim().length === 0;
        followupInput.focus();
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

// ===== RENDU PRINCIPAL ADAPTATIF MONO-VUE : SÉCURISATION DIRECTE (RISQUES) OU CONFORMITÉ (AUDIT) =====
function renderRiskScenariosBlock(scenarios, actions) {
    if (!scenarios.length) return '';
    return `
        <div class="scenarios-section">
            <div class="refs-head">
                <span class="block-kicker">Scénarios de risque &amp; sécurisation directe (${scenarios.length})</span>
                <span class="block-sub">À gauche : chemin d'attaque compréhensible · À droite : barrières immédiates MITRE ATLAS / OWASP / D3FEND</span>
            </div>
            <div class="scenario-cards-list">
                ${scenarios.map(sc => {
                    const sev = (sc.severity || 'elevee').toLowerCase();
                    const sevLbl = sev === 'critique' ? 'CRITIQUE' : sev === 'elevee' ? 'ÉLEVÉE' : 'MOYENNE';
                    const mits = sc.direct_mitigations || [];
                    const srcNodes = sc.source_nodes || [];
                    return `
                        <article class="scenario-card" data-scenario-card="${escapeHtml(sc.id)}">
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
                                        ${srcNodes.slice(0, 3).map(sn => `
                                            <button type="button" class="sc-src-chip" data-open-id="${escapeHtml(sn.id)}" title="${escapeHtml(sn.title || '')}">
                                                ${escapeHtml(REFERENTIEL_LABELS[sn.referentiel] || sn.referentiel)} · ${escapeHtml(sn.source_ref || '')}
                                            </button>
                                        `).join('')}
                                    </div>
                                ` : ''}
                            </div>
                            <div class="scenario-defense-col">
                                <div class="sc-def-kicker">Sécurisation directe à poser</div>
                                ${mits.length ? mits.map(m => `
                                    <button type="button" class="sc-mit-item" data-open-id="${escapeHtml(m.node_id || '')}">
                                        <div class="sc-mit-top">
                                            <span class="tag tag-${(m.priority || 'P1').toLowerCase()}">${escapeHtml(m.priority || 'P1')}</span>
                                            <span class="tag tag-owner">${escapeHtml(m.owner || 'Équipe')}</span>
                                            ${m.scope === 'fournisseur_contrat' ? '<span class="tag tag-official">Contrat fournisseur</span>' : ''}
                                        </div>
                                        <div class="sc-mit-title">${escapeHtml(m.title)}</div>
                                        ${m.source_ref ? `<div class="sc-mit-ref">${escapeHtml(m.source_ref)}</div>` : ''}
                                    </button>
                                `).join('') : `<p class="sc-empty-mit">Consulter les mesures dans le plan d'action ci-dessous.</p>`}
                            </div>
                        </article>
                    `;
                }).join('')}
            </div>
        </div>
        ${actions.some(a => a.scope === 'fournisseur_contrat') ? `
            <div class="visual-actions-wrap">
                <div class="refs-head">
                    <span class="block-kicker">À exiger de votre fournisseur (contractuel)</span>
                </div>
                <div class="action-tiles-grid">
                    ${actions.filter(a => a.scope === 'fournisseur_contrat').map(a => `
                        <button type="button" class="action-tile" data-open-id="${escapeHtml(a.node_id || '')}">
                            <div class="action-tile-top">
                                <span class="tag tag-${(a.priority || 'P1').toLowerCase()}">${escapeHtml(a.priority)}</span>
                                <span class="tag tag-official">Contrat fournisseur</span>
                                <span class="tag tag-owner">${escapeHtml(a.owner)}</span>
                            </div>
                            <div class="action-tile-title">${escapeHtml(a.title_fr)}</div>
                            <div class="action-tile-src">selon ${escapeHtml((a.sources_cited || []).join(' · '))}</div>
                        </button>
                    `).join('')}
                </div>
            </div>
        ` : ''}
    `;
}

function renderComplianceBlock(rules, excludedReasons, posture, refCounts, cachedSummaries) {
    return `
        ${posture ? `<div class="compliance-posture-box">${escapeHtml(posture)}</div>` : ''}
        ${rules.length ? `
            <div class="compliance-section">
                <div class="refs-head">
                    <span class="block-kicker">Obligations applicables, échéances &amp; livrables d'audit (${rules.length})</span>
                    <span class="block-sub">Cliquez sur un article pour consulter le texte officiel</span>
                </div>
                <div class="compliance-rules-grid">
                    ${rules.map(r => `
                        <button type="button" class="compliance-rule-card ${r.severity === 'alerte_critique' ? 'rule-crit' : ''}" data-open-id="${escapeHtml(r.node_id || '')}">
                            <div class="rule-card-top">
                                <span class="tag ${r.severity === 'alerte_critique' ? 'tag-p0' : 'tag-official'}">${escapeHtml(r.article_ref)}</span>
                                ${r.effective_date ? `<span class="tag tag-p1">${escapeHtml(r.effective_date)}</span>` : ''}
                            </div>
                            <div class="rule-card-title">${escapeHtml(r.title_fr)}</div>
                            <div class="rule-card-gap">${escapeHtml(r.gap_note)}</div>
                            ${r.deliverable_fr ? `<div class="rule-card-deliv"><strong>Preuve / livrable :</strong> ${escapeHtml(r.deliverable_fr)}</div>` : ''}
                        </button>
                    `).join('')}
                </div>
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
                <span class="block-kicker">Ce que chaque référentiel demande (${refCounts.length})</span>
                <span class="block-sub">Traduction en langage clair · Dépliez un référentiel pour accéder aux articles officiels</span>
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
                                    <span class="ref-expand-hint">Articles officiels ▾</span>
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

function renderMainAnalysisTurn(turnEl, analysis, forcedMode = null) {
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

    const activeMode = forcedMode || analysis.display_mode || 'risk_direct';
    analysis._activeMode = activeMode;
    const isRiskMode = activeMode === 'risk_direct';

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

    const primaryContentHtml = isRiskMode
        ? renderRiskScenariosBlock(scenarios, actions)
        : renderComplianceBlock(rules, excludedReasons, rr.compliance_posture || '', refCounts, analysis._refSummaries);

    const secondaryLensHtml = isRiskMode
        ? `
            <details class="secondary-lens">
                <summary class="secondary-lens-head">
                    <span>Voir aussi le volet Conformité &amp; Référentiels officiels (${rules.length} obligation${rules.length > 1 ? 's' : ''} · ${refCounts.length} référentiel${refCounts.length > 1 ? 's' : ''})</span>
                    <span class="ref-expand-hint">Déplier ▾</span>
                </summary>
                <div class="secondary-lens-body">
                    ${renderComplianceBlock(rules, excludedReasons, rr.compliance_posture || '', refCounts, analysis._refSummaries)}
                </div>
            </details>
        `
        : (scenarios.length ? `
            <details class="secondary-lens">
                <summary class="secondary-lens-head">
                    <span>Voir aussi les scénarios de risque &amp; sécurisation directe (${scenarios.length} scénario${scenarios.length > 1 ? 's' : ''})</span>
                    <span class="ref-expand-hint">Déplier ▾</span>
                </summary>
                <div class="secondary-lens-body">
                    ${renderRiskScenariosBlock(scenarios, actions)}
                </div>
            </details>
        ` : '');

    turnEl.innerHTML = `
        <!-- BANDEAU VISUEL ADAPTATIF PLEINE LARGEUR -->
        <div class="visual-kpi-strip">
            <div class="vkpi-main">
                <span class="mode-badge-pill ${isRiskMode ? 'mode-risk' : 'mode-compliance'}">
                    ${isRiskMode ? 'Vue Risques & Sécurisation directe' : 'Vue Conformité & Audit'}
                </span>
                <span class="vkpi-role">${escapeHtml(role)}</span>
                <span class="vkpi-qual">${escapeHtml(qual)}</span>
            </div>
            <div class="vkpi-counters">
                <span class="vkpi-pill vkpi-danger"><strong>${scenarios.length}</strong> scénario${scenarios.length > 1 ? 's' : ''}</span>
                <span class="vkpi-pill vkpi-p0"><strong>${p0Count}</strong> priorité${p0Count > 1 ? 's' : ''} P0</span>
                <span class="vkpi-pill"><strong>${rules.length}</strong> obligation${rules.length > 1 ? 's' : ''}</span>
                <button type="button" class="mode-switch-btn" id="btn-switch-lens" title="Basculer l'angle d'affichage">
                    ${isRiskMode ? 'Passer en vue Conformité ⇄' : 'Passer en vue Risques ⇄'}
                </button>
            </div>
        </div>

        <!-- ANGLES MORTS & NOTICES DE PÉRIMÈTRE -->
        ${blindSpots.map(bs => `
            <div class="blindspot-strip">
                <span class="blindspot-badge">Angle mort détecté</span>
                <span>${escapeHtml(bs)}</span>
            </div>
        `).join('')}

        ${notices.length ? `
            <div class="r9-notice-strip">
                <span class="r9-notice-badge">Périmètre sources</span>
                <span>${escapeHtml(notices.join(' '))}</span>
            </div>
        ` : ''}

        <!-- ESPACE DE TRAVAIL 2 COLONNES : CONTENU STRUCTURÉ À GAUCHE + CARTOGRAPHIE FIXE À DROITE -->
        <div class="workbench-split">
            <div class="workbench-left">
                <!-- CONTENU PRINCIPAL ADAPTÉ À L'INPUT -->
                ${primaryContentHtml}

                <!-- VOLET COMPLÉMENTAIRE REPLIÉ AU BESOIN -->
                ${secondaryLensHtml}

                <!-- OUTILS AVANCÉS « AU BESOIN » -->
                <div class="turn-actions-bar">
                    <div class="turn-tools">
                        <button type="button" class="tool-pill" data-drawer="reasoning">Raisonnement &amp; exclusions</button>
                        <button type="button" class="tool-pill" data-drawer="playbook">Plan d'action &amp; Gap</button>
                        <button type="button" class="tool-pill" data-drawer="whatif">Simuler « Et si… ? »</button>
                        <button type="button" class="tool-pill" id="btn-inline-pdf">Dossier PDF</button>
                        <button type="button" class="tool-pill" id="btn-inline-md">Markdown</button>
                        <button type="button" class="tool-pill" data-drawer="trace">Trace d'audit</button>
                    </div>
                    <span class="turn-model-note">${isRiskMode ? 'Reformulation des scénarios en cours (LLM local)…' : 'Synthèse par référentiel en cours (LLM local)…'}</span>
                </div>
                <div id="tool-drawer" class="on-demand-drawer" hidden></div>
            </div>

            <aside class="workbench-right">
                <div class="card-block graph-card graph-card-sticky">
                    <div class="card-block-head">
                        <div>
                            <span class="block-kicker">${isRiskMode ? 'Cartographie risques & barrières' : 'Cartographie réglementaire'}</span>
                        </div>
                        <div class="graph-mode-switch">
                            <button type="button" class="mode-link active" data-gmode="decision">Décisionnelle</button>
                            <button type="button" class="mode-link" data-gmode="full">Complète</button>
                            <button type="button" class="mode-link" id="btn-cy-fit" title="Recentrer la vue">Recentrer</button>
                        </div>
                    </div>
                    <div class="cy-canvas cy-canvas-split" id="cy-decision"></div>
                    <div class="graph-card-foot">
                        <span class="gleg"><i style="background:#111214;"></i>Architecture</span>
                        <span class="gleg"><i style="background:#DC2626;"></i>Risque</span>
                        <span class="gleg"><i style="background:#15803D;"></i>Barrière</span>
                        <span class="gleg"><i style="background:#B45309;"></i>Obligation</span>
                        <span class="gleg-hint">Cliquez un nœud · Molette pour zoomer</span>
                    </div>
                </div>
            </aside>
        </div>
    `;

    // Réappliquer immédiatement les reformulations déjà en mémoire si l'utilisateur bascule d'angle
    if (analysis._scenarioNarratives) applyScenarioNarrativesToDom(turnEl, analysis._scenarioNarratives);

    // Bascule 1 clic entre vue Risques et vue Conformité
    turnEl.querySelector('#btn-switch-lens')?.addEventListener('click', () => {
        renderMainAnalysisTurn(turnEl, analysis, isRiskMode ? 'compliance_audit' : 'risk_direct');
    });

    // Initialiser le graphe décisionnel dans le panneau droit
    const cyContainer = turnEl.querySelector('#cy-decision');
    const openById = (id) => {
        if (!id) return;
        const found = itemsById.get(id);
        if (found) openModal(found.item, found.referentiel);
    };
    if (currentCy) { currentCy.destroy(); currentCy = null; }
    currentCy = renderDecisionGraph(cyContainer, analysis.decision_graph, { onNodeClick: openById });

    turnEl.querySelector('#btn-cy-fit')?.addEventListener('click', () => {
        if (currentCy) { currentCy.resize(); currentCy.fit(undefined, 20); }
    });

    // Clic sur tout élément sourcé (tuile, mitigation, règle AI Act, chip ATLAS/OWASP) -> ouvre la source officielle
    turnEl.querySelectorAll('[data-open-id]').forEach(btn => {
        btn.addEventListener('click', () => openById(btn.dataset.openId));
    });

    // Bascule Vue décisionnelle / Graphe complet
    turnEl.querySelectorAll('[data-gmode]').forEach(btn => {
        btn.addEventListener('click', () => {
            turnEl.querySelectorAll('[data-gmode]').forEach(b => b.classList.toggle('active', b === btn));
            if (currentCy) { currentCy.destroy(); currentCy = null; }
            if (btn.dataset.gmode === 'full') {
                currentCy = renderFullGraph(cyContainer, analysis.graph, { onNodeClick: openById });
            } else {
                currentCy = renderDecisionGraph(cyContainer, analysis.decision_graph, { onNodeClick: openById });
            }
        });
    });

    // Dépliage paresseux (au clic) de la liste officielle complète d'un référentiel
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

    // Outils à la demande (Raisonnement / Plan d'action / Et si / Trace)
    const toolDrawer = turnEl.querySelector('#tool-drawer');
    let openedTool = null;
    turnEl.querySelectorAll('[data-drawer]').forEach(btn => {
        btn.addEventListener('click', () => {
            const name = btn.dataset.drawer;
            if (openedTool === name) {
                openedTool = null;
                toolDrawer.hidden = true;
                btn.classList.remove('active');
                return;
            }
            openedTool = name;
            turnEl.querySelectorAll('[data-drawer]').forEach(b => b.classList.toggle('active', b === btn));
            if (name === 'reasoning') renderReasoningDrawer(toolDrawer, analysis.reasoning_report || {});
            else if (name === 'playbook') renderPlaybookDrawer(toolDrawer, analysis.technical_playbook || [], analysis.reasoning_report || {});
            else if (name === 'whatif') renderWhatIfDrawer(toolDrawer, activeBaseText);
            else if (name === 'trace') renderTraceDrawer(toolDrawer, analysis);
        });
    });

    turnEl.querySelector('#btn-inline-pdf')?.addEventListener('click', openPrintableDossier);
    turnEl.querySelector('#btn-inline-md')?.addEventListener('click', exportMarkdown);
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

// ===== TIROIR 1B : RAISONNEMENT CONDITIONNEL, ANGLES MORTS & EXCLUSIONS =====
function renderReasoningDrawer(drawerEl, rr) {
    if (!rr || (!rr.applicable_rules?.length && !rr.proven_threats?.length)) {
        drawerEl.innerHTML = '<div class="drawer-head"><strong>Raisonnement conditionnel</strong></div><p style="font-size:0.82rem;color:var(--ink-3);">Aucun raisonnement détaillé disponible.</p>';
        drawerEl.hidden = false;
        return;
    }
    const fs = rr.fact_sheet || {};
    const rules = rr.applicable_rules || [];
    const excluded = rr.excluded_reasons || [];
    const blindSpots = rr.blind_spots || [];
    const r9Notices = rr.r9_notices || [];
    const actions = rr.recommended_actions || [];

    drawerEl.innerHTML = `
        <div class="drawer-head">
            <strong>Raisonnement logique &amp; applicabilité</strong>
            <span class="tag">${escapeHtml(fs.actor_role || '—')} · ${escapeHtml(fs.org_type || '—')} · ${escapeHtml(fs.model_origin || '—')}</span>
        </div>
        ${blindSpots.length ? `
            <div class="drawer-group-title" style="color:var(--p0-ink);">Angles morts sur vos contrôles actuels</div>
            <div class="drawer-items">
                ${blindSpots.map(b => `<div class="drawer-item-row" style="background:var(--p0-bg);border-color:var(--p0-border);cursor:default;"><span class="drawer-item-main"><strong style="color:var(--p0-ink);">${escapeHtml(b)}</strong></span></div>`).join('')}
            </div>
        ` : ''}
        <div class="drawer-group-title">Actions A · B · C · D prouvées (${actions.length})</div>
        <div class="drawer-items">
            ${actions.map(a => `
                <button type="button" class="drawer-item-row" data-open-id="${escapeHtml(a.node_id || '')}">
                    <span class="drawer-item-main">
                        <strong>${escapeHtml(a.code)}. ${escapeHtml(a.title_fr)}</strong>
                        <small>${escapeHtml(a.rationale_fr)} · <em>selon ${escapeHtml((a.sources_cited || []).join(', '))}</em></small>
                    </span>
                    <span class="drawer-item-tags">
                        <span class="tag tag-${(a.priority || 'P1').toLowerCase()}">${escapeHtml(a.priority)}</span>
                        <span class="tag tag-owner">${escapeHtml(a.owner)}</span>
                    </span>
                </button>
            `).join('')}
        </div>
        <div class="drawer-group-title">Articles AI Act retenus et leur condition d'applicabilité (${rules.length})</div>
        <div class="drawer-items">
            ${rules.map(r => `
                <button type="button" class="drawer-item-row" data-open-id="${escapeHtml(r.node_id || '')}">
                    <span class="drawer-item-main">
                        <strong>${escapeHtml(r.title_fr)}</strong>
                        <small>Condition : ${escapeHtml(r.condition_matched)} — ${escapeHtml(r.gap_note)}</small>
                    </span>
                    <span class="drawer-item-tags"><span class="tag tag-official">${escapeHtml(r.article_ref)}</span></span>
                </button>
            `).join('')}
        </div>
        ${excluded.length ? `
            <div class="drawer-group-title">Articles et mesures volontairement écartés (pourquoi)</div>
            <ul style="padding-left:1.15rem;font-size:0.79rem;color:var(--ink-2);line-height:1.55;">
                ${excluded.map(ex => `<li>${escapeHtml(ex)}</li>`).join('')}
            </ul>
        ` : ''}
    `;
    drawerEl.hidden = false;
    drawerEl.querySelectorAll('[data-open-id]').forEach(btn => {
        if (!btn.dataset.openId) return;
        btn.addEventListener('click', () => {
            const found = itemsById.get(btn.dataset.openId);
            if (found) openModal(found.item, found.referentiel);
        });
    });
}

// ===== TIROIR 2 : PLAN D'ACTION & GAP (P0–P2 + RACI + CSV JIRA) =====
function renderPlaybookDrawer(drawerEl, playbook, rr = {}) {
    const allActions = playbook.flatMap(l => (l.actions || []).map(a => ({ ...a, _layer: l.layer })));
    const done = allActions.filter(a => implementedMeasures.has(a.id)).length;
    const p0Todo = allActions.filter(a => a.priority === 'P0' && !implementedMeasures.has(a.id)).length;
    const pct = allActions.length ? Math.round((done / allActions.length) * 100) : 0;

    drawerEl.innerHTML = `
        <div class="drawer-head">
            <div>
                <strong>Plan d'action &amp; Gap Analysis</strong>
                <span style="margin-left:0.6rem;font-size:0.78rem;color:var(--ink-2);">${done}/${allActions.length} en place (${pct}%) · ${p0Todo} P0 restant${p0Todo > 1 ? 's' : ''}</span>
            </div>
            <button type="button" class="btn-secondary" id="btn-drawer-csv">Exporter CSV (Jira)</button>
        </div>
        <div class="drawer-items">
            ${allActions.map(act => {
                const checked = implementedMeasures.has(act.id);
                const pCls = (act.priority || 'P2').toLowerCase();
                return `
                    <div class="pb-drawer-row ${checked ? 'done' : ''}">
                        <input type="checkbox" class="gap-check" data-gap-id="${escapeHtml(act.id)}" ${checked ? 'checked' : ''}>
                        <div class="pb-drawer-body" data-open-id="${escapeHtml(act.id)}">
                            <div class="pb-drawer-top">
                                <strong>${escapeHtml(act.title)}</strong>
                                <span style="display:inline-flex;gap:0.3rem;flex-wrap:wrap;">
                                    <span class="tag tag-${pCls}">${escapeHtml(act.priority_label || act.priority)}</span>
                                    <span class="tag tag-owner">${escapeHtml(act.owner || '')}</span>
                                </span>
                            </div>
                            <small>${escapeHtml(act.acceptance_criterion || act.short_summary || '')}</small>
                        </div>
                    </div>
                `;
            }).join('') || '<p style="font-size:0.82rem;color:var(--ink-3);">Aucune action technique remontée.</p>'}
        </div>
    `;
    drawerEl.hidden = false;

    drawerEl.querySelector('#btn-drawer-csv')?.addEventListener('click', exportCsv);
    drawerEl.querySelectorAll('.gap-check').forEach(cb => {
        cb.addEventListener('change', () => {
            if (cb.checked) implementedMeasures.add(cb.dataset.gapId);
            else implementedMeasures.delete(cb.dataset.gapId);
            saveGapState();
            renderPlaybookDrawer(drawerEl, playbook);
        });
    });
    drawerEl.querySelectorAll('[data-open-id]').forEach(el => {
        el.addEventListener('click', () => {
            const found = itemsById.get(el.dataset.openId);
            if (found) openModal(found.item, found.referentiel);
        });
    });
}

// ===== TIROIR 3 : SIMULATEUR « ET SI… ? » EN 1 CLIC =====
function renderWhatIfDrawer(drawerEl, currentText) {
    const low = (currentText || '').toLowerCase();
    const scenarios = [];
    if (/\b(agent|mcp|erp|écriture|ecriture|autonome|virement|paiement)\b/.test(low)) {
        scenarios.push({
            label: 'Passer en lecture seule (sans outils d\'écriture MCP/ERP)',
            target: 'Nous sommes déployeur en interne. Un assistant RAG basé sur un LLM interroge en lecture seule notre base documentaire interne. Aucun appel d\'API en écriture ni serveur MCP. Un humain valide chaque réponse.',
        });
    } else {
        scenarios.push({
            label: 'Connecter un agent autonome en écriture à l\'ERP via MCP',
            target: `${currentText} Évolution : ajout d'un agent IA autonome appelant nos APIs ERP en écriture via un serveur MCP et lisant des emails entrants.`,
        });
    }
    if (/\b(recrutement|cv|rh|scoring|crédit|credit|embauche)\b/.test(low)) {
        scenarios.push({
            label: 'Limiter à une aide rédactionnelle interne (hors Annexe III)',
            target: 'Nous sommes déployeur en interne d\'un assistant LLM d\'aide à la rédaction de textes et de synthèses documentaires à usage interne général, avec validation humaine systématique.',
        });
    } else {
        scenarios.push({
            label: 'Étendre à du scoring RH / CV (impact Annexe III)',
            target: `${currentText} Le système est utilisé pour la pré-sélection et le scoring de CV pour les équipes RH en Europe.`,
        });
    }
    scenarios.push({
        label: 'Ajouter supervision SOC / SIEM (D3FEND & NIST 800-53)',
        target: `${currentText} Le système est supervisé par notre SOC avec journalisation SIEM, contrôles NIST 800-53 et contre-mesures MITRE D3FEND.`,
    });

    drawerEl.innerHTML = `
        <div class="drawer-head"><strong>Simulateur d'arbitrage « Et si… ? »</strong><span style="font-size:0.76rem;color:var(--ink-3);">Calcul en ~0,1 s</span></div>
        <div class="whatif-buttons">
            ${scenarios.map((s, i) => `<button type="button" class="whatif-btn" data-wi="${i}">${escapeHtml(s.label)}</button>`).join('')}
        </div>
        <div id="wi-out" class="whatif-result" hidden></div>
    `;
    drawerEl.hidden = false;

    const outBox = drawerEl.querySelector('#wi-out');
    drawerEl.querySelectorAll('[data-wi]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const sc = scenarios[parseInt(btn.dataset.wi, 10)];
            drawerEl.querySelectorAll('[data-wi]').forEach(b => b.classList.toggle('active', b === btn));
            outBox.hidden = false;
            outBox.innerHTML = '<div style="font-size:0.8rem;color:var(--ink-2);">Calcul de l\'arbitrage…</div>';
            try {
                const resp = await fetch(`${API_BASE}/diff`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        text_before: currentText,
                        text_after: sc.target,
                        options: { depth: 2, include_unreviewed: true, include_brief: false, language: 'fr' },
                    }),
                });
                const diff = await resp.json();
                const avoided = [...(diff.removed_risks || []), ...(diff.removed_obligations || [])].slice(0, 5);
                const added = [...(diff.added_risks || []), ...(diff.added_obligations || [])].slice(0, 5);
                outBox.innerHTML = `
                    <div class="whatif-banner">
                        <div>
                            <strong>${escapeHtml(diff.delta_headline)}</strong>
                            <div style="font-size:0.74rem;color:var(--ink-3);">Repère cible : ${escapeHtml(diff.after_summary?.qualification_hint || '—')}</div>
                        </div>
                        <button type="button" class="btn-secondary" id="btn-adopt-wi">Analyser cette variante</button>
                    </div>
                    <div class="whatif-cols">
                        <div class="whatif-col good">
                            <h4>Évités (-${(diff.removed_risks || []).length} risques · -${(diff.removed_obligations || []).length} obligations)</h4>
                            <ul>${avoided.map(x => `<li>${escapeHtml(x.title)}<small>${escapeHtml(REFERENTIEL_LABELS[x.referentiel] || x.referentiel)}</small></li>`).join('') || '<li>Aucun élément retiré</li>'}</ul>
                        </div>
                        <div class="whatif-col risk">
                            <h4>Ajoutés (+${(diff.added_risks || []).length} risques · +${(diff.added_obligations || []).length} obligations)</h4>
                            <ul>${added.map(x => `<li>${escapeHtml(x.title)}<small>${escapeHtml(REFERENTIEL_LABELS[x.referentiel] || x.referentiel)}</small></li>`).join('') || '<li>Aucun nouvel élément</li>'}</ul>
                        </div>
                    </div>
                `;
                outBox.querySelector('#btn-adopt-wi')?.addEventListener('click', () => startNewAnalysis(sc.target));
            } catch {
                outBox.innerHTML = '<div style="font-size:0.8rem;color:var(--p0-ink);">Simulation indisponible.</div>';
            }
        });
    });
}

// ===== TIROIR 4 : TRACE D'AUDIT =====
function renderTraceDrawer(drawerEl, analysis) {
    const ents = analysis.situation?.entities || [];
    drawerEl.innerHTML = `
        <div class="drawer-head">
            <strong>Trace d'audit &amp; couverture</strong>
            <span style="font-family:var(--font-mono);font-size:0.74rem;color:var(--ink-3);">${analysis.coverage.exact} reconnus · ${analysis.coverage.approx} approx. · ${analysis.coverage.non_couvert} non couverts</span>
        </div>
        <div class="anchor-list">
            ${ents.map(e => `<span class="tag ${e.anchor_status === 'exact' ? 'tag-validated' : 'tag-inferred'}">${escapeHtml(e.text)} → ${escapeHtml(e.concept_label || e.anchor_status)}</span>`).join('')}
        </div>
        <details style="margin-top:0.75rem;">
            <summary style="cursor:pointer;font-family:var(--font-mono);font-size:0.72rem;color:var(--ink-3);">JSON complet de la traversée</summary>
            <pre class="json-display">${escapeHtml(JSON.stringify({ situation: analysis.situation, trace: analysis.trace }, null, 2))}</pre>
        </details>
    `;
    drawerEl.hidden = false;
}

// ===== UTILITAIRES : BULLES, MARKDOWN SÛR, INDEXATION, MODALE, EXPORTS =====
function appendUserBubble(text) {
    const div = document.createElement('div');
    div.className = 'user-turn';
    div.innerHTML = `<div class="user-bubble">${escapeHtml(text)}</div>`;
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
    if (item.source_url) { urlLink.href = item.source_url; urlLink.hidden = false; }
    else urlLink.hidden = true;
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

// ===== EXPORTS (PDF / MARKDOWN / CSV) =====
function downloadFile(filename, content, mime) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = filename; a.click();
    URL.revokeObjectURL(url);
}

function exportCsv() {
    if (!currentAnalysis) return;
    const rows = [['Priorite', 'Couche', 'Proprietaire', 'Statut_Gap', 'Action', 'Referentiel', 'Reference', 'Critere_Acceptation']];
    const esc = v => `"${String(v ?? '').replace(/"/g, '""')}"`;
    for (const layer of currentAnalysis.technical_playbook || []) {
        for (const act of layer.actions || []) {
            rows.push([
                act.priority || 'P2', layer.layer, act.owner || '',
                implementedMeasures.has(act.id) ? 'En place' : 'A faire',
                act.title, REFERENTIEL_LABELS[act.referentiel] || act.referentiel,
                act.source_ref || '', act.acceptance_criterion || '',
            ]);
        }
    }
    downloadFile('cartographe-plan-action.csv', '\uFEFF' + rows.map(r => r.map(esc).join(',')).join('\n'), 'text/csv;charset=utf-8');
}

function exportMarkdown() {
    if (!currentAnalysis) return;
    const a = currentAnalysis;
    const lines = [
        '# Analyse Cartographe — IA × Cyber',
        '',
        '> **Aide à l\'analyse, pas un avis juridique.**',
        '',
        a._renderedSynthesis || a.summary || '',
        '',
        '## Référentiels mobilisés',
        ...(a.par_referentiel || []).map(r => `- **${REFERENTIEL_LABELS[r.referentiel] || r.referentiel}** (v${r.version})`),
    ];
    downloadFile('cartographe-analyse.md', lines.join('\n') + '\n', 'text/markdown;charset=utf-8');
}

function openPrintableDossier() {
    if (!currentAnalysis) return;
    const a = currentAnalysis;
    const exec = a.executive_summary || {};
    const allActions = (a.technical_playbook || []).flatMap(l => l.actions || []);
    const todo = allActions.filter(x => !implementedMeasures.has(x.id));
    const now = new Date().toLocaleDateString('fr-FR', { day: '2-digit', month: 'long', year: 'numeric' });
    const synthHtml = renderMarkdownSafe(a._renderedSynthesis || a.summary || '');

    const html = `<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><title>Note d'analyse Cartographe</title>
    <style>
      body{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text",sans-serif;color:#111214;max-width:860px;margin:2.5rem auto;padding:0 1.5rem;line-height:1.6;font-size:13.5px;}
      header{border-bottom:2px solid #111214;padding-bottom:1rem;margin-bottom:1.5rem;display:flex;justify-content:space-between;align-items:flex-end;gap:1rem;}
      h1{margin:0;font-family:"Iowan Old Style",Georgia,serif;font-size:1.65rem;font-weight:500;}
      h3{font-family:ui-monospace,Menlo,monospace;font-size:0.78rem;text-transform:uppercase;letter-spacing:0.05em;color:#4B4E56;margin-top:1.35rem;}
      .disc{border:1px solid #D6D5CE;background:#F9F9F7;color:#4B4E56;padding:0.25rem 0.6rem;border-radius:3px;font-size:0.74rem;}
      .print-btn{background:#111214;color:#fff;border:none;padding:0.45rem 0.9rem;border-radius:4px;cursor:pointer;font-size:0.8rem;}
      table{width:100%;border-collapse:collapse;margin-top:0.65rem;font-size:0.84rem;}
      th,td{text-align:left;padding:0.5rem 0.6rem;border-bottom:1px solid #E5E4DF;vertical-align:top;}
      th{font-family:ui-monospace,Menlo,monospace;font-size:0.69rem;text-transform:uppercase;color:#7A7D85;}
      @media print{.print-btn{display:none;} body{margin:0.5cm auto;}}
    </style></head><body>
    <header>
      <div><h1>Note d'analyse IA × Cyber</h1><div style="color:#4B4E56;font-size:0.8rem;margin-top:0.2rem;">Cartographe · ${escapeHtml(now)} · Rôle : ${escapeHtml(exec.role || 'Non précisé')}</div></div>
      <div style="display:flex;gap:0.5rem;align-items:center;"><span class="disc">Aide à l'analyse, pas un avis juridique</span><button class="print-btn" onclick="window.print()">Imprimer / PDF</button></div>
    </header>
    <div>${synthHtml}</div>
    <h3>Actions prioritaires restantes (${todo.length})</h3>
    <table><thead><tr><th>Priorité</th><th>Équipe</th><th>Mesure</th><th>Source</th></tr></thead><tbody>
      ${todo.slice(0, 14).map(x => `<tr><td><strong>${escapeHtml(x.priority)}</strong></td><td>${escapeHtml(x.owner || '')}</td><td>${escapeHtml(x.title)}</td><td>${escapeHtml(REFERENTIEL_LABELS[x.referentiel] || x.referentiel)} · ${escapeHtml(x.source_ref || '')}</td></tr>`).join('')}
    </tbody></table>
    </body></html>`;

    const w = window.open('', '_blank');
    if (w) { w.document.open(); w.document.write(html); w.document.close(); }
}
