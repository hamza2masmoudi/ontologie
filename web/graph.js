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
export function renderFullGraph(containerEl, graphData, { onNodeClick } = {}) {
    if (typeof cytoscape === 'undefined' || !containerEl || !graphData) return null;

    const FAMILY_ORDER = ['Acteur', 'SystemeIA', 'VoletAttaque', 'VoletDefense', 'Element', 'Pilotage'];
    const filteredNodes = (graphData.nodes || []).slice(0, 60);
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
