// web/graph.js — Graphe Décisionnel Utile (4 colonnes concrètes : Contexte -> Menaces <- Barrières | Cadre)
// + Vue complète détaillée à la demande pour les experts

export const FAMILY_LABELS = {
    Acteur: 'Acteur',
    SystemeIA: 'Système IA',
    VoletAttaque: 'Volet Attaque',
    VoletDefense: 'Volet Défense',
    Element: 'Élément',
    Pilotage: 'Pilotage',
};

export const REFERENTIEL_COLORS = {
    'mitre-atlas': '#dc2626',
    'nist-ai-rmf': '#2563eb',
    'nist-ai-600-1': '#0d9488',
    'nist-ai-100-2': '#ea580c',
    'owasp-llm-2025': '#7c3aed',
    'owasp-llm-2026': '#9333ea',
    'owasp-agentic-2026': '#c026d3',
    'ai-act': '#b45309',
    'nist-csf-2-0': '#0284c7',
    'nist-800-53-r5': '#1d4ed8',
    'mitre-d3fend': '#15803d',
    'nist-cyber-ai-profile': '#0369a1',
    'iso-42001': '#059669',
    'internal-excel': '#4f46e5',
    'terminologie-v0.1': '#475569',
    'saisie': '#111214',
};

export const REFERENTIEL_LABELS = {
    'mitre-atlas': 'MITRE ATLAS',
    'nist-ai-rmf': 'NIST AI RMF',
    'nist-ai-600-1': 'NIST AI 600-1',
    'nist-ai-100-2': 'NIST AI 100-2',
    'owasp-llm-2025': 'OWASP LLM 2025',
    'owasp-llm-2026': 'OWASP LLM 2026',
    'owasp-agentic-2026': 'OWASP Agentic 2026',
    'ai-act': 'AI Act (UE)',
    'nist-csf-2-0': 'NIST CSF 2.0',
    'nist-800-53-r5': 'NIST 800-53 r5',
    'mitre-d3fend': 'MITRE D3FEND',
    'nist-cyber-ai-profile': 'NIST Cyber AI Profile',
    'iso-42001': 'ISO/IEC 42001',
    'internal-excel': 'Exigences internes',
    'terminologie-v0.1': 'Ontologie',
    'saisie': 'Votre système',
};

const ROLE_STYLES = {
    context:    { bg: '#111214', border: '#111214', text: '#FFFFFF' },
    surface:    { bg: '#F2F1EE', border: '#4B4E56', text: '#111214' },
    threat:     { bg: '#FEF2F2', border: '#DC2626', text: '#7F1D1D' },
    barrier:    { bg: '#ECFDF5', border: '#15803D', text: '#064E3B' },
    obligation: { bg: '#FFFBEB', border: '#B45309', text: '#78350F' },
    sanction:   { bg: '#F5F3FF', border: '#6D28D9', text: '#4C1D95' },
};

const EDGE_COLORS = {
    context:  '#4B4E56',
    attack:   '#DC2626',
    defense:  '#15803D',
    legal:    '#B45309',
    pilotage: '#6D28D9',
};

/**
 * Initialise un graphe décisionnel lisible en 4 colonnes concrètes (sans boîtes abstraites génériques).
 * Retourne l'instance Cytoscape.
 */
export function renderDecisionGraph(containerEl, decisionGraph, { onNodeClick } = {}) {
    if (typeof cytoscape === 'undefined' || !containerEl || !decisionGraph) return null;

    const nodes = decisionGraph.nodes || [];
    const edges = decisionGraph.edges || [];
    if (!nodes.length) return null;

    // Regrouper par colonne (0..3) et calculer des positions espacées proprement
    const cols = [[], [], [], []];
    for (const n of nodes) {
        const c = Math.max(0, Math.min(3, n.col ?? 0));
        cols[c].push(n);
    }

    const isCompactPanel = (containerEl.clientWidth || 800) < 700;
    const colX = isCompactPanel ? [96, 308, 524, 738] : [115, 365, 625, 875];
    const rowStep = isCompactPanel ? 96 : 94;
    const headerY = 26;
    const startY = 92;

    const elements = [];

    // En-têtes de colonnes discrets (nœuds non interactifs)
    const colTitles = (decisionGraph.columns || [
        { index: 0, title: 'VOTRE SYSTÈME' },
        { index: 1, title: 'MENACES CONCRÈTES' },
        { index: 2, title: 'BARRIÈRES PRIORITAIRES' },
        { index: 3, title: 'CADRE & OBLIGATIONS' },
    ]);
    for (const ct of colTitles) {
        if (!cols[ct.index]?.length) continue;
        elements.push({
            group: 'nodes',
            data: { id: `col-hdr-${ct.index}`, label: ct.title.toUpperCase() },
            position: { x: colX[ct.index], y: headerY },
            selectable: false,
            grabbable: false,
            classes: 'col-header',
        });
    }

    // Centrer verticalement chaque colonne par rapport à la plus grande
    const maxRows = Math.max(...cols.map(c => c.length), 1);
    const totalH = (maxRows - 1) * rowStep;

    cols.forEach((colList, ci) => {
        const colH = (colList.length - 1) * rowStep;
        const offsetY = startY + Math.round((totalH - colH) / 2);
        colList.forEach((n, ri) => {
            const st = ROLE_STYLES[n.role_kind] || ROLE_STYLES.surface;
            const refTag = n.referentiel && n.referentiel !== 'saisie'
                ? (REFERENTIEL_LABELS[n.referentiel] || n.referentiel)
                : '';
            const prioPrefix = n.priority ? `[${n.priority}] ` : '';
            const displayLabel = refTag ? `${prioPrefix}${n.label}\n${refTag}` : `${prioPrefix}${n.label}`;

            elements.push({
                group: 'nodes',
                data: {
                    id: n.id,
                    label: displayLabel,
                    itemId: n.item_id || null,
                    referentiel: n.referentiel || '',
                    roleKind: n.role_kind,
                    bg: st.bg,
                    border: st.border,
                    textColor: st.text,
                    clickable: Boolean(n.item_id),
                },
                position: { x: colX[ci], y: offsetY + ri * rowStep },
                classes: n.item_id ? 'dg-node dg-clickable' : 'dg-node',
            });
        });
    });

    const nodeIdSet = new Set(nodes.map(n => n.id));
    edges.forEach((e, idx) => {
        if (!nodeIdSet.has(e.source) || !nodeIdSet.has(e.target)) return;
        elements.push({
            group: 'edges',
            data: {
                id: `dge-${idx}`,
                source: e.source,
                target: e.target,
                label: e.label || '',
                color: EDGE_COLORS[e.kind] || '#7A7D85',
            },
            classes: e.kind === 'legal' ? 'dg-edge dg-dashed' : 'dg-edge',
        });
    });

    const cy = cytoscape({
        container: containerEl,
        elements,
        layout: { name: 'preset' },
        zoomingEnabled: true,
        userZoomingEnabled: true,
        panningEnabled: true,
        userPanningEnabled: true,
        minZoom: 0.45,
        maxZoom: 2.0,
        wheelSensitivity: 0.14,
        style: [
            {
                selector: 'node.col-header',
                style: {
                    'label': 'data(label)',
                    'shape': 'rectangle',
                    'width': 195,
                    'height': 22,
                    'background-opacity': 0,
                    'border-width': 0,
                    'color': '#7A7D85',
                    'font-family': '"SF Mono", ui-monospace, Menlo, monospace',
                    'font-size': '10px',
                    'font-weight': 600,
                    'text-valign': 'center',
                    'text-halign': 'center',
                },
            },
            {
                selector: 'node.dg-node',
                style: {
                    'label': 'data(label)',
                    'shape': 'round-rectangle',
                    'width': 200,
                    'height': 66,
                    'padding': '8px',
                    'background-color': 'data(bg)',
                    'border-width': 1.5,
                    'border-color': 'data(border)',
                    'color': 'data(textColor)',
                    'font-family': '-apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif',
                    'font-size': '11px',
                    'font-weight': 500,
                    'text-valign': 'center',
                    'text-halign': 'center',
                    'text-wrap': 'wrap',
                    'text-max-width': 184,
                    'line-height': 1.28,
                },
            },
            {
                selector: 'node.dg-clickable',
                style: { 'cursor': 'pointer' },
            },
            {
                selector: 'node.dg-clickable:active, node.dg-clickable:selected',
                style: {
                    'border-width': 2.5,
                    'border-color': '#111214',
                },
            },
            {
                selector: 'node.dg-dimmed, edge.dg-dimmed',
                style: {
                    'opacity': 0.16,
                },
            },
            {
                selector: 'node.dg-focus',
                style: {
                    'border-width': 3,
                    'border-color': '#111214',
                    'opacity': 1,
                },
            },
            {
                selector: 'edge.dg-focus',
                style: {
                    'width': 2.6,
                    'line-opacity': 1,
                    'opacity': 1,
                },
            },
            {
                selector: 'edge.dg-edge',
                style: {
                    'width': 1.4,
                    'line-color': 'data(color)',
                    'line-opacity': 0.7,
                    'target-arrow-shape': 'triangle',
                    'target-arrow-color': 'data(color)',
                    'arrow-scale': 0.8,
                    'curve-style': 'bezier',
                    'label': 'data(label)',
                    'font-family': '"SF Mono", ui-monospace, Menlo, monospace',
                    'font-size': '9px',
                    'color': '#4B4E56',
                    'text-background-color': '#FFFFFF',
                    'text-background-opacity': 0.92,
                    'text-background-padding': '2px',
                    'text-rotation': 'none',
                },
            },
            {
                selector: 'edge.dg-dashed',
                style: { 'line-style': 'dashed' },
            },
        ],
    });

    cy.on('tap', 'node.dg-clickable', (evt) => {
        const d = evt.target.data();
        if (d.itemId && typeof onNodeClick === 'function') {
            onNodeClick(d.itemId, d.referentiel);
        }
    });

    setTimeout(() => {
        cy.resize();
        cy.fit(cy.elements(), 28);
    }, 30);

    return cy;
}

/**
 * Vue complète détaillée (à la demande pour les experts qui cliquent "Vue complète").
 */
export function renderFullGraph(containerEl, graphData, { onNodeClick, activeMode = null, requestedFrameworks = [] } = {}) {
    if (typeof cytoscape === 'undefined' || !containerEl || !graphData) return null;

    const FAMILY_ORDER = ['Acteur', 'SystemeIA', 'VoletAttaque', 'VoletDefense', 'Element', 'Pilotage'];
    let rawNodes = graphData.nodes || [];
    if (activeMode) {
        const reqSet = new Set(requestedFrameworks || []);
        const isCompliance = activeMode === 'compliance_audit';
        const allowed = isCompliance ? COMPLIANCE_REFERENTIELS : RISK_REFERENTIELS;
        const forbidden = isCompliance ? RISK_REFERENTIELS : COMPLIANCE_REFERENTIELS;
        const withoutForbidden = rawNodes.filter(n => !forbidden.has(n.source_id));
        const scoped = withoutForbidden.filter(n =>
            n.is_input_entity
            || n.source_id === 'saisie'
            || n.source_id === 'terminologie-v0.1'
            || allowed.has(n.source_id)
            || reqSet.has(n.source_id)
        );
        rawNodes = scoped.length >= 2 ? scoped : withoutForbidden;
    }
    const filteredNodes = rawNodes.slice(0, 60);
    const nodeIds = new Set(filteredNodes.map(n => n.id));
    const filteredEdges = (graphData.edges || []).filter(e => nodeIds.has(e.source) && nodeIds.has(e.target));

    const byFam = {};
    for (const n of filteredNodes) {
        (byFam[n.family] ||= []).push(n);
    }
    const positions = {};
    FAMILY_ORDER.forEach((fam, col) => {
        (byFam[fam] || []).sort((a, b) => b.score - a.score).forEach((n, i) => {
            positions[n.id] = { x: 90 + col * 240, y: 50 + i * 54 };
        });
    });

    const elements = [
        ...filteredNodes.map(n => ({
            group: 'nodes',
            data: {
                id: n.id,
                label: n.label,
                referentiel: n.source_id || '',
                refColor: REFERENTIEL_COLORS[n.source_id] || '#475569',
            },
            position: positions[n.id] || { x: 100, y: 100 },
            classes: 'full-node',
        })),
        ...filteredEdges.map((e, idx) => ({
            group: 'edges',
            data: {
                id: `fe-${idx}`,
                source: e.source,
                target: e.target,
                color: REFERENTIEL_COLORS[e.source_id] || '#94a3b8',
            },
            classes: 'full-edge',
        })),
    ];

    const cy = cytoscape({
        container: containerEl,
        elements,
        layout: { name: 'preset' },
        minZoom: 0.25,
        maxZoom: 2.2,
        wheelSensitivity: 0.14,
        style: [
            {
                selector: 'node.full-node',
                style: {
                    'label': 'data(label)',
                    'font-size': '9px',
                    'font-family': '-apple-system, sans-serif',
                    'text-valign': 'bottom',
                    'text-halign': 'center',
                    'text-margin-y': 4,
                    'width': 22,
                    'height': 22,
                    'background-color': '#FFFFFF',
                    'border-width': 2.2,
                    'border-color': 'data(refColor)',
                    'color': '#111214',
                    'text-wrap': 'wrap',
                    'text-max-width': 130,
                    'cursor': 'pointer',
                },
            },
            {
                selector: 'edge.full-edge',
                style: {
                    'width': 1.2,
                    'line-color': 'data(color)',
                    'line-opacity': 0.55,
                    'target-arrow-shape': 'triangle',
                    'target-arrow-color': 'data(color)',
                    'arrow-scale': 0.7,
                    'curve-style': 'bezier',
                },
            },
        ],
    });

    cy.on('tap', 'node.full-node', (evt) => {
        const d = evt.target.data();
        if (typeof onNodeClick === 'function') onNodeClick(d.id, d.referentiel);
    });

    setTimeout(() => {
        cy.resize();
        cy.fit(cy.elements(), 30);
    }, 30);

    return cy;
}

export const COMPLIANCE_REFERENTIELS = new Set([
    'ai-act',
    'iso-42001',
    'nist-ai-rmf',
    'nist-csf-2-0',
    'internal-excel',
]);

export const RISK_REFERENTIELS = new Set([
    'mitre-atlas',
    'owasp-llm-2026',
    'owasp-llm-2025',
    'owasp-agentic-2026',
    'mitre-d3fend',
    'nist-800-53-r5',
    'nist-ai-100-2',
    'nist-ai-600-1',
    'nist-cyber-ai-profile',
]);

export function filterReferentielsForMode(parRefList, activeMode, requestedFrameworks = []) {
    const list = parRefList || [];
    if (!list.length) return [];
    const reqSet = new Set(requestedFrameworks || []);
    const isCompliance = activeMode === 'compliance_audit';
    const allowed = isCompliance ? COMPLIANCE_REFERENTIELS : RISK_REFERENTIELS;
    const forbidden = isCompliance ? RISK_REFERENTIELS : COMPLIANCE_REFERENTIELS;
    const withoutForbidden = list.filter(pr => !forbidden.has(pr.referentiel || pr.id));
    const filtered = withoutForbidden.filter(pr => {
        const id = pr.referentiel || pr.id;
        return allowed.has(id) || reqSet.has(id);
    });
    return filtered.length ? filtered : withoutForbidden;
}

/**
 * 2e vue : Cartographie en étoile / araignée centrée sur les référentiels mobilisés,
 * filtrée selon la vue active (Conformité & Gouvernance vs Risques & Cyber).
 */
export function renderReferentielSpiderGraph(containerEl, analysis, { onNodeClick, activeMode = 'risk_direct' } = {}) {
    if (typeof cytoscape === 'undefined' || !containerEl || !analysis) return null;

    const reqFws = analysis.reasoning_report?.fact_sheet?.requested_frameworks || [];
    const parRef = filterReferentielsForMode(analysis.par_referentiel || [], activeMode, reqFws);
    if (!parRef.length) return null;

    const bucketsOrder = [
        ['obligations_exigences', 'Obligation'],
        ['risques_techniques_attaque', 'Risque'],
        ['vulnerabilites', 'Vulnérabilité'],
        ['dommages', 'Dommage'],
        ['mesures', 'Mesure'],
        ['objectifs_controle', 'Objectif'],
        ['sanctions_echeances', 'Sanction'],
        ['recommandations_methodes', 'Méthode'],
    ];

    const refEntries = parRef.map(pr => {
        const allItems = [];
        const seen = new Set();
        for (const [bKey, bKind] of bucketsOrder) {
            for (const it of (pr[bKey] || [])) {
                if (!it || !it.id || seen.has(it.id)) continue;
                seen.add(it.id);
                allItems.push({ item: it, kindLabel: bKind });
            }
        }
        return {
            refId: pr.referentiel,
            label: REFERENTIEL_LABELS[pr.referentiel] || pr.referentiel,
            color: REFERENTIEL_COLORS[pr.referentiel] || '#475569',
            totalCount: allItems.length,
            items: allItems,
        };
    }).filter(r => r.totalCount > 0);

    if (!refEntries.length) return null;

    // Trier : référentiels majeurs en tête, limiter à 10 branches max pour la lisibilité
    refEntries.sort((a, b) => b.totalCount - a.totalCount);
    const hubs = refEntries.slice(0, 10);

    const exec = analysis.executive_summary || {};
    const role = exec.role && exec.role !== 'Non précisé' ? exec.role : '';
    const centerLabel = role ? `Votre système\n(${role})` : 'Votre système IA';

    const nHubs = hubs.length;
    const maxLeavesPerHub = nHubs === 1 ? 8 : nHubs <= 5 ? 4 : nHubs <= 8 ? 3 : 2;
    const R1 = nHubs === 1 ? 0 : Math.max(205, nHubs * 26);
    const R2 = nHubs === 1 ? 235 : R1 + 195;
    const sectorSpan = (2 * Math.PI) / nHubs;

    const hexTint = (hex, ratio = 0.12) => {
        const m = /^#?([0-9a-f]{6})$/i.exec(hex || '');
        if (!m) return '#F8FAFC';
        const n = parseInt(m[1], 16);
        const r = Math.round(((n >> 16) & 255) * ratio + 255 * (1 - ratio));
        const g = Math.round(((n >> 8) & 255) * ratio + 255 * (1 - ratio));
        const b = Math.round((n & 255) * ratio + 255 * (1 - ratio));
        return `rgb(${r},${g},${b})`;
    };

    const elements = [];
    const shownItemToHub = new Map();

    // Si 1 seul référentiel retenu (ex. question pure AI Act), placer ce référentiel au centre et éclater ses éléments sur 360°
    if (nHubs === 1) {
        const only = hubs[0];
        elements.push({
            group: 'nodes',
            data: {
                id: 'sp:center',
                label: `${only.label}\n(${only.totalCount} élém.)`,
            },
            position: { x: 0, y: 0 },
            classes: 'sp-center',
        });
        const leaves = only.items.slice(0, maxLeavesPerHub);
        const stepA = (2 * Math.PI) / Math.max(1, leaves.length);
        leaves.forEach((entry, li) => {
            const a = -Math.PI / 2 + li * stepA;
            const lx = Math.round(R2 * Math.cos(a));
            const ly = Math.round(R2 * Math.sin(a));
            const rawTitle = (entry.item.title || entry.item.source_ref || '').trim();
            const shortTitle = rawTitle.length > 44 ? rawTitle.slice(0, 42).trim() + '…' : rawTitle;
            const leafId = `sp:item:${entry.item.id}`;
            elements.push({
                group: 'nodes',
                data: {
                    id: leafId,
                    itemId: entry.item.id,
                    referentiel: only.refId,
                    label: shortTitle,
                    color: only.color,
                    bgTint: hexTint(only.color, 0.14),
                },
                position: { x: lx, y: ly },
                classes: 'sp-leaf',
            });
            elements.push({
                group: 'edges',
                data: {
                    id: `sp:spoke:0:${li}`,
                    source: 'sp:center',
                    target: leafId,
                    color: only.color,
                },
                classes: 'sp-spoke',
            });
        });
    } else {
        // Centre de l'étoile
        elements.push({
            group: 'nodes',
            data: {
                id: 'sp:center',
                label: centerLabel,
            },
            position: { x: 0, y: 0 },
            classes: 'sp-center',
        });

        hubs.forEach((hub, hi) => {
            // Démarrer en haut (-PI/2) pour une répartition équilibrée
            const angle = -Math.PI / 2 + hi * sectorSpan;
            const hx = Math.round(R1 * Math.cos(angle));
            const hy = Math.round(R1 * Math.sin(angle));
            const hubNodeId = `sp:ref:${hub.refId}`;

            elements.push({
                group: 'nodes',
                data: {
                    id: hubNodeId,
                    label: `${hub.label}\n${hub.totalCount} élém.`,
                    refId: hub.refId,
                    color: hub.color,
                },
                position: { x: hx, y: hy },
                classes: 'sp-hub',
            });

            elements.push({
                group: 'edges',
                data: {
                    id: `sp:spoke:${hi}`,
                    source: 'sp:center',
                    target: hubNodeId,
                    color: hub.color,
                },
                classes: 'sp-spoke',
            });

            // Feuilles sur l'anneau externe, réparties en éventail dans le secteur du référentiel
            const leaves = hub.items.slice(0, maxLeavesPerHub);
            const lCount = leaves.length;
            const fanSpread = Math.min(sectorSpan * 0.78, Math.max(0.32, (lCount - 1) * 0.24));

            leaves.forEach((entry, li) => {
                const frac = lCount === 1 ? 0 : (li / (lCount - 1)) - 0.5;
                const leafAngle = angle + frac * fanSpread;
                const radialJitter = (lCount >= 3 && li % 2 === 1) ? 38 : 0;
                const rLeaf = R2 + radialJitter;
                const lx = Math.round(rLeaf * Math.cos(leafAngle));
                const ly = Math.round(rLeaf * Math.sin(leafAngle));

                const rawTitle = (entry.item.title || entry.item.source_ref || '').trim();
                const shortTitle = rawTitle.length > 44 ? rawTitle.slice(0, 42).trim() + '…' : rawTitle;
                const leafId = `sp:item:${entry.item.id}`;
                shownItemToHub.set(entry.item.id, { leafId, refId: hub.refId });

                elements.push({
                    group: 'nodes',
                    data: {
                        id: leafId,
                        itemId: entry.item.id,
                        referentiel: hub.refId,
                        label: shortTitle,
                        color: hub.color,
                        bgTint: hexTint(hub.color, 0.13),
                    },
                    position: { x: lx, y: ly },
                    classes: 'sp-leaf',
                });

                elements.push({
                    group: 'edges',
                    data: {
                        id: `sp:twig:${hi}:${li}`,
                        source: hubNodeId,
                        target: leafId,
                        color: hub.color,
                    },
                    classes: 'sp-twig',
                });
            });
        });
    }

    // Fils transversaux de toile d'araignée : vrais ponts inter-référentiels issus du graphe
    const crossEdgeTypes = new Set(['MITIGATES', 'MAPS_TO', 'CAUSES', 'SANCTIONED_BY', 'REQUIRES', 'ACHIEVES']);
    const addedCross = new Set();
    for (const ge of (analysis.graph?.edges || [])) {
        if (!crossEdgeTypes.has(ge.type)) continue;
        const sMeta = shownItemToHub.get(ge.source);
        const tMeta = shownItemToHub.get(ge.target);
        if (!sMeta || !tMeta || sMeta.refId === tMeta.refId) continue;
        const key = `${sMeta.leafId}->${tMeta.leafId}`;
        const revKey = `${tMeta.leafId}->${sMeta.leafId}`;
        if (addedCross.has(key) || addedCross.has(revKey)) continue;
        addedCross.add(key);
        elements.push({
            group: 'edges',
            data: {
                id: `sp:cross:${addedCross.size}`,
                source: sMeta.leafId,
                target: tMeta.leafId,
                label: ge.type,
            },
            classes: 'sp-cross',
        });
    }

    // Relier aussi discrètement les hubs adjacents sur l'anneau 1 par des fils de toile structurels (si ≥ 3 hubs)
    if (nHubs >= 3) {
        for (let i = 0; i < nHubs; i++) {
            const next = (i + 1) % nHubs;
            elements.push({
                group: 'edges',
                data: {
                    id: `sp:ring:${i}`,
                    source: `sp:ref:${hubs[i].refId}`,
                    target: `sp:ref:${hubs[next].refId}`,
                },
                selectable: false,
                classes: 'sp-ring',
            });
        }
    }

    const cy = cytoscape({
        container: containerEl,
        elements,
        layout: { name: 'preset' },
        zoomingEnabled: true,
        userZoomingEnabled: true,
        panningEnabled: true,
        userPanningEnabled: true,
        minZoom: 0.3,
        maxZoom: 2.2,
        wheelSensitivity: 0.14,
        style: [
            {
                selector: 'node.sp-center',
                style: {
                    'label': 'data(label)',
                    'shape': 'ellipse',
                    'width': 114,
                    'height': 114,
                    'background-color': '#111214',
                    'border-width': 3,
                    'border-color': '#4B4E56',
                    'color': '#FFFFFF',
                    'font-family': '-apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif',
                    'font-size': '11px',
                    'font-weight': 600,
                    'text-valign': 'center',
                    'text-halign': 'center',
                    'text-wrap': 'wrap',
                    'text-max-width': 98,
                    'line-height': 1.25,
                    'cursor': 'pointer',
                },
            },
            {
                selector: 'node.sp-hub',
                style: {
                    'label': 'data(label)',
                    'shape': 'round-rectangle',
                    'width': 132,
                    'height': 46,
                    'padding': '6px',
                    'background-color': 'data(color)',
                    'border-width': 2,
                    'border-color': '#FFFFFF',
                    'color': '#FFFFFF',
                    'font-family': '-apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif',
                    'font-size': '10.5px',
                    'font-weight': 600,
                    'text-valign': 'center',
                    'text-halign': 'center',
                    'text-wrap': 'wrap',
                    'text-max-width': 122,
                    'line-height': 1.22,
                    'cursor': 'pointer',
                },
            },
            {
                selector: 'node.sp-leaf',
                style: {
                    'label': 'data(label)',
                    'shape': 'round-rectangle',
                    'width': 142,
                    'height': 38,
                    'padding': '5px',
                    'background-color': 'data(bgTint)',
                    'border-width': 1.6,
                    'border-color': 'data(color)',
                    'color': '#111214',
                    'font-family': '-apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif',
                    'font-size': '9.5px',
                    'font-weight': 500,
                    'text-valign': 'center',
                    'text-halign': 'center',
                    'text-wrap': 'wrap',
                    'text-max-width': 132,
                    'line-height': 1.18,
                    'cursor': 'pointer',
                },
            },
            {
                selector: 'edge.sp-spoke',
                style: {
                    'width': 2.2,
                    'line-color': 'data(color)',
                    'line-opacity': 0.72,
                    'curve-style': 'straight',
                },
            },
            {
                selector: 'edge.sp-twig',
                style: {
                    'width': 1.3,
                    'line-color': 'data(color)',
                    'line-opacity': 0.55,
                    'curve-style': 'straight',
                },
            },
            {
                selector: 'edge.sp-ring',
                style: {
                    'width': 0.85,
                    'line-color': '#CBD5E1',
                    'line-style': 'dotted',
                    'line-opacity': 0.65,
                    'curve-style': 'straight',
                    'events': 'no',
                },
            },
            {
                selector: 'edge.sp-cross',
                style: {
                    'width': 1.3,
                    'line-color': '#64748B',
                    'line-style': 'dashed',
                    'line-opacity': 0.55,
                    'target-arrow-shape': 'triangle',
                    'target-arrow-color': '#64748B',
                    'arrow-scale': 0.65,
                    'curve-style': 'unbundled-bezier',
                    'control-point-distances': [32],
                },
            },
            {
                selector: 'node.sp-dimmed, edge.sp-dimmed',
                style: { 'opacity': 0.14 },
            },
            {
                selector: 'node.sp-focus',
                style: { 'border-width': 2.8, 'border-color': '#111214', 'opacity': 1 },
            },
            {
                selector: 'edge.sp-focus',
                style: { 'width': 2.4, 'line-opacity': 0.95, 'opacity': 1 },
            },
        ],
    });

    let activeHubId = null;
    const clearFocus = () => {
        activeHubId = null;
        cy.elements().removeClass('sp-dimmed sp-focus');
    };

    // Clic sur un hub référentiel : isoler sa branche + ses ponts croisés (reclic = reset)
    cy.on('tap', 'node.sp-hub', (evt) => {
        const hubNode = evt.target;
        const hid = hubNode.id();
        if (activeHubId === hid) {
            clearFocus();
            return;
        }
        activeHubId = hid;
        cy.elements().removeClass('sp-dimmed sp-focus');
        const center = cy.getElementById('sp:center');
        const branchEdges = hubNode.connectedEdges('.sp-spoke, .sp-twig');
        const leaves = branchEdges.connectedNodes('.sp-leaf');
        const crossEdges = leaves.connectedEdges('.sp-cross');
        const crossNeighbors = crossEdges.connectedNodes('.sp-leaf');
        const keep = center.union(hubNode).union(branchEdges).union(leaves).union(crossEdges).union(crossNeighbors);
        cy.elements().difference(keep).addClass('sp-dimmed');
        keep.addClass('sp-focus');
    });

    // Clic sur le centre ou le fond : réinitialiser le focus
    cy.on('tap', 'node.sp-center', clearFocus);
    cy.on('tap', (evt) => {
        if (evt.target === cy) clearFocus();
    });

    // Clic sur un élément feuille : ouvrir la modale du texte officiel
    cy.on('tap', 'node.sp-leaf', (evt) => {
        const d = evt.target.data();
        if (d.itemId && typeof onNodeClick === 'function') {
            onNodeClick(d.itemId, d.referentiel);
        }
    });

    setTimeout(() => {
        cy.resize();
        cy.fit(cy.elements(), 26);
    }, 30);

    return cy;
}

/**
 * Met en surbrillance dans la cartographie de droite le nœud d'un scénario (et son chemin entrée -> risque <- barrières).
 * Passer threatId=null pour réinitialiser.
 */
export function highlightDecisionScenario(cy, threatId) {
    if (!cy) return;
    cy.elements().removeClass('dg-dimmed dg-focus');
    if (!threatId) return;
    const target = cy.getElementById(`dg:threat:${threatId}`);
    if (!target || !target.length) return;
    const hood = target.closedNeighborhood();
    // Inclure aussi le nœud racine (dg:context) relié à la surface
    const root = cy.getElementById('dg:context');
    const keep = hood.union(hood.edgesWith(root)).union(root).union(cy.nodes('.col-header'));
    cy.elements().difference(keep).addClass('dg-dimmed');
    hood.addClass('dg-focus');
}
