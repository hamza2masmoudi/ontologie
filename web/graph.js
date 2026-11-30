// web/graph.js — Graphe Ontologie agrégé interactif (6 familles + compteurs sur arêtes + drill-down)

let cy = null;
let lastGraphData = null;
let currentMode = 'ontology';

export const FAMILY_LABELS = {
    Acteur: 'Acteur',
    SystemeIA: 'Système IA',
    VoletAttaque: 'Volet Attaque',
    VoletDefense: 'Volet Défense',
    Element: 'Élément',
    Pilotage: 'Pilotage',
};

export const FAMILY_COLORS = {
    Element: '#8b5cf6',
    Acteur: '#ec4899',
    SystemeIA: '#06b6d4',
    VoletAttaque: '#ef4444',
    VoletDefense: '#22c55e',
    Pilotage: '#f59e0b',
};

export const REFERENTIEL_COLORS = {
    'mitre-atlas': '#dc2626',
    'nist-ai-rmf': '#2563eb',
    'nist-ai-600-1': '#0d9488',
    'nist-ai-100-2': '#ea580c',
    'owasp-llm-2025': '#7c3aed',
    'owasp-llm-2026': '#9333ea',
    'owasp-agentic-2026': '#c026d3',
    'ai-act': '#d97706',
    'nist-csf-2-0': '#0284c7',
    'nist-800-53-r5': '#1d4ed8',
    'mitre-d3fend': '#15803d',
    'nist-cyber-ai-profile': '#0369a1',
    'iso-42001': '#059669',
    'internal-excel': '#4f46e5',
    'terminologie-v0.1': '#475569',
    'saisie': '#0891b2',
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
    'iso-42001': 'ISO/IEC 42001 (IDs)',
    'internal-excel': 'Exigences internes',
    'terminologie-v0.1': 'Ontologie',
    'saisie': 'Saisie utilisateur',
};

const FAMILY_ORDER = ['Acteur', 'SystemeIA', 'VoletAttaque', 'VoletDefense', 'Element', 'Pilotage'];

// Disposition hexagonale propre pour les 6 familles (aucun chevauchement d'arêtes)
const ONTOLOGY_POSITIONS = {
    Acteur: { x: 140, y: 120 },
    SystemeIA: { x: 430, y: 70 },
    Element: { x: 720, y: 120 },
    VoletAttaque: { x: 140, y: 360 },
    VoletDefense: { x: 430, y: 410 },
    Pilotage: { x: 720, y: 360 },
};

function computeDetailPositions(nodes, maxNodes = 80) {
    const positions = {};
    const familyNodes = {};
    for (const node of nodes) {
        if (!familyNodes[node.family]) familyNodes[node.family] = [];
        familyNodes[node.family].push(node);
    }
    const colWidth = 260;
    const startX = 100;
    FAMILY_ORDER.forEach((fam, col) => {
        const list = (familyNodes[fam] || []).sort((a, b) => b.score - a.score);
        list.forEach((n, i) => {
            positions[n.id] = { x: startX + col * colWidth, y: 70 + i * 58 };
        });
    });
    return positions;
}

export function initGraph(containerId, graphData) {
    if (typeof cytoscape === 'undefined') {
        console.error('Cytoscape.js not loaded');
        return null;
    }
    lastGraphData = graphData;
    const container = document.getElementById(containerId);
    if (!container) return null;

    if (cy) {
        cy.destroy();
        cy = null;
    }

    // Par défaut : Vue Ontologie agrégée (6 familles + arêtes avec compteurs cliquables)
    currentMode = 'ontology';
    cy = cytoscape({
        container,
        elements: [],
        layout: { name: 'preset' },
        zoomingEnabled: true,
        userZoomingEnabled: true,
        panningEnabled: true,
        userPanningEnabled: true,
        selectionType: 'single',
        minZoom: 0.3,
        maxZoom: 2.5,
        wheelSensitivity: 0.15,
    });

    showOntologyView(graphData);
    return cy;
}

export function showOntologyView(graphData) {
    if (!cy || !graphData) return;
    lastGraphData = graphData;
    currentMode = 'ontology';

    const nodeById = new Map(graphData.nodes.map(n => [n.id, n]));

    // Compter les nœuds par famille
    const nodesByFamily = {};
    for (const fam of FAMILY_ORDER) nodesByFamily[fam] = [];
    for (const n of graphData.nodes) {
        if (nodesByFamily[n.family]) nodesByFamily[n.family].push(n);
    }

    // Agréger toutes les arêtes détaillées par paire (sourceFamily -> targetFamily)
    const aggMap = new Map();
    for (const e of graphData.edges) {
        const sn = nodeById.get(e.source);
        const tn = nodeById.get(e.target);
        if (!sn || !tn) continue;
        const sf = sn.family;
        const tf = tn.family;
        const key = `${sf}__${tf}`;
        if (!aggMap.has(key)) {
            aggMap.set(key, {
                id: `agg-${sf}-${tf}`,
                sourceFamily: sf,
                targetFamily: tf,
                edges: [],
                bySource: {},
            });
        }
        const entry = aggMap.get(key);
        const refId = e.source_id || sn.source_id || tn.source_id || 'terminologie-v0.1';
        entry.edges.push({
            ...e,
            sourceLabel: sn.label,
            targetLabel: tn.label,
            sourceFamily: sf,
            targetFamily: tf,
            referentiel: refId,
        });
        entry.bySource[refId] = (entry.bySource[refId] || 0) + 1;
    }

    const elements = [];

    // 6 nœuds familles
    for (const fam of FAMILY_ORDER) {
        const fNodes = nodesByFamily[fam] || [];
        const cnt = fNodes.filter(n => !n.is_input_entity).length;
        elements.push({
            group: 'nodes',
            data: {
                id: fam,
                label: `${FAMILY_LABELS[fam] || fam}\n(${cnt})`,
                family: fam,
                count: cnt,
                familyColor: FAMILY_COLORS[fam] || '#64748b',
                isEmpty: cnt === 0,
                nodesList: fNodes,
            },
            position: ONTOLOGY_POSITIONS[fam],
            classes: cnt === 0 ? 'ontology-node empty-family' : 'ontology-node',
        });
    }

    // Arêtes agrégées avec label = nombre de liens
    for (const agg of aggMap.values()) {
        const count = agg.edges.length;
        // Couleur dominante = référentiel le plus fréquent sur cette liaison
        const dominantRef = Object.entries(agg.bySource).sort((a, b) => b[1] - a[1])[0]?.[0] || 'terminologie-v0.1';
        const dominantColor = REFERENTIEL_COLORS[dominantRef] || '#475569';
        const isLoop = agg.sourceFamily === agg.targetFamily;

        elements.push({
            group: 'edges',
            data: {
                id: agg.id,
                source: agg.sourceFamily,
                target: agg.targetFamily,
                label: `${count}`,
                count,
                sourceFamily: agg.sourceFamily,
                targetFamily: agg.targetFamily,
                dominantRef,
                edgeColor: dominantColor,
                detailEdges: agg.edges,
                bySource: agg.bySource,
            },
            classes: isLoop ? 'ontology-edge self-loop' : 'ontology-edge',
        });
    }

    cy.elements().remove();
    cy.add(elements);

    cy.style([
        {
            selector: 'node.ontology-node',
            style: {
                'label': 'data(label)',
                'shape': 'round-rectangle',
                'width': 152,
                'height': 68,
                'background-color': '#FFFFFF',
                'color': '#111214',
                'font-weight': 600,
                'font-size': '12px',
                'font-family': '-apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif',
                'text-valign': 'center',
                'text-halign': 'center',
                'text-wrap': 'wrap',
                'border-width': 2,
                'border-color': 'data(familyColor)',
                'cursor': 'pointer',
            },
        },
        {
            selector: 'node.empty-family',
            style: {
                'opacity': 0.35,
                'border-style': 'dashed',
                'background-color': '#F5F4F0',
            },
        },
        {
            selector: 'node.ontology-node:selected',
            style: {
                'background-color': '#111214',
                'color': '#FFFFFF',
                'border-color': '#111214',
                'border-width': 2.5,
            },
        },
        {
            selector: 'edge.ontology-edge',
            style: {
                'width': 'mapData(count, 1, 25, 2, 7)',
                'line-color': 'data(edgeColor)',
                'line-opacity': 0.72,
                'target-arrow-shape': 'triangle',
                'target-arrow-color': 'data(edgeColor)',
                'arrow-scale': 1.0,
                'curve-style': 'bezier',
                'control-point-step-size': 48,
                'label': 'data(label)',
                'font-family': '"SF Mono", ui-monospace, Menlo, monospace',
                'font-size': '11px',
                'font-weight': 600,
                'color': '#FFFFFF',
                'text-background-color': 'data(edgeColor)',
                'text-background-opacity': 1,
                'text-background-shape': 'roundrectangle',
                'text-background-padding': '4px',
                'text-border-color': '#FFFFFF',
                'text-border-width': 2,
                'text-border-opacity': 1,
                'z-index': 20,
            },
        },
        {
            selector: 'edge.self-loop',
            style: {
                'curve-style': 'bezier',
                'loop-direction': '-45deg',
                'loop-sweep': '-55deg',
                'control-point-step-size': 55,
            },
        },
        {
            selector: 'edge.ontology-edge:selected',
            style: {
                'line-color': '#111214',
                'line-opacity': 1,
                'target-arrow-color': '#111214',
                'text-background-color': '#111214',
                'color': '#FFFFFF',
                'width': 5,
                'z-index': 100,
            },
        },
    ]);

    cy.off('tap');
    cy.on('tap', 'edge.ontology-edge', (evt) => {
        const d = evt.target.data();
        document.dispatchEvent(new CustomEvent('ontologyEdgeSelected', { detail: d }));
    });
    cy.on('tap', 'node.ontology-node', (evt) => {
        const d = evt.target.data();
        document.dispatchEvent(new CustomEvent('ontologyFamilySelected', { detail: d }));
    });

    cy.resize();
    setTimeout(() => cy.fit(cy.elements(), 55), 50);
}

export function showDetailView(graphData, options = {}) {
    if (!cy || !graphData) return;
    lastGraphData = graphData;
    currentMode = 'detail';

    const { families = FAMILY_ORDER, maxNodes = 80 } = options;
    const filteredNodes = graphData.nodes.filter(n => families.includes(n.family)).slice(0, maxNodes);
    const nodeIds = new Set(filteredNodes.map(n => n.id));
    const filteredEdges = graphData.edges.filter(e => nodeIds.has(e.source) && nodeIds.has(e.target));
    const positions = computeDetailPositions(filteredNodes, maxNodes);

    const elements = [
        ...filteredNodes.map(n => ({
            group: 'nodes',
            data: {
                id: n.id,
                label: n.label,
                family: n.family,
                kind: n.kind,
                sourceId: n.source_id || 'terminologie-v0.1',
                score: n.score,
                familyColor: FAMILY_COLORS[n.family] || '#6b7280',
                refColor: REFERENTIEL_COLORS[n.source_id] || '#334155',
            },
            position: positions[n.id] || { x: 100, y: 100 },
            classes: n.is_input_entity ? 'detail-node input-entity' : 'detail-node',
        })),
        ...filteredEdges.map((e, idx) => ({
            group: 'edges',
            data: {
                id: `de-${idx}-${e.source}-${e.target}`,
                source: e.source,
                target: e.target,
                type: e.type,
                sourceId: e.source_id || 'terminologie-v0.1',
                edgeColor: REFERENTIEL_COLORS[e.source_id] || '#94a3b8',
            },
            classes: e.is_unreviewed ? 'detail-edge unreviewed' : 'detail-edge',
        })),
    ];

    cy.elements().remove();
    cy.add(elements);

    cy.style([
        {
            selector: 'node.detail-node',
            style: {
                'label': 'data(label)',
                'font-size': '9px',
                'font-family': '-apple-system, BlinkMacSystemFont, sans-serif',
                'text-valign': 'bottom',
                'text-halign': 'center',
                'text-margin-y': 5,
                'width': 'mapData(score, 0, 1, 18, 34)',
                'height': 'mapData(score, 0, 1, 18, 34)',
                'background-color': '#FFFFFF',
                'border-width': 2.5,
                'border-color': 'data(refColor)',
                'color': '#111214',
                'text-wrap': 'wrap',
                'text-max-width': 120,
            },
        },
        {
            selector: 'edge.detail-edge',
            style: {
                'width': 1.4,
                'line-color': 'data(edgeColor)',
                'line-opacity': 0.65,
                'target-arrow-shape': 'triangle',
                'target-arrow-color': 'data(edgeColor)',
                'curve-style': 'bezier',
                'arrow-scale': 0.75,
            },
        },
        {
            selector: 'edge.unreviewed',
            style: { 'line-style': 'dashed' },
        },
    ]);

    cy.off('tap');
    cy.on('tap', 'node.detail-node', (evt) => {
        document.dispatchEvent(new CustomEvent('detailNodeSelected', { detail: evt.target.data() }));
    });

    cy.resize();
    setTimeout(() => cy.fit(cy.elements(), 45), 50);
}

export function updateGraph(graphData, options = {}) {
    if (!cy) return;
    if (currentMode === 'ontology') {
        showOntologyView(graphData);
    } else {
        showDetailView(graphData, options);
    }
}

export function resizeGraph() {
    if (!cy) return;
    cy.resize();
    cy.fit(cy.elements(), 50);
}

export function highlightPath(chemin) {
    if (!cy || !chemin?.length) return;
    cy.elements().unselect();
}
