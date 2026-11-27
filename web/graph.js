// web/graph.js — Cytoscape.js graph visualization
// Positions PRÉDÉFINIES par famille (colonnes)

let cy = null;
const FAMILY_COLORS = {
    Element: '#8b5cf6',
    Acteur: '#ec4899',
    SystemeIA: '#06b6d4',
    VoletAttaque: '#ef4444',
    VoletDefense: '#22c55e',
    Pilotage: '#f59e0b',
};

const FAMILY_COLUMNS = {
    Acteur: 0,
    SystemeIA: 1,
    VoletAttaque: 2,
    VoletDefense: 3,
    Element: 4,
    Pilotage: 5,
};

const FAMILY_ORDER = ['Acteur', 'SystemeIA', 'VoletAttaque', 'VoletDefense', 'Element', 'Pilotage'];

// Positions pré-calculées (x par famille, y réparti)
function computePositions(nodes, maxNodes = 80) {
    const positions = {};
    const familyCounts = {};
    const familyNodes = {};

    // Grouper par famille
    for (const node of nodes) {
        if (!familyNodes[node.family]) familyNodes[node.family] = [];
        familyNodes[node.family].push(node);
    }

    // Trier par score décroissant dans chaque famille
    for (const fam of FAMILY_ORDER) {
        if (familyNodes[fam]) {
            familyNodes[fam].sort((a, b) => b.score - a.score);
            // Limiter par famille proportionnellement
            const limit = Math.ceil(maxNodes * (familyNodes[fam].length / nodes.length));
            familyNodes[fam] = familyNodes[fam].slice(0, limit);
        }
    }

    // Calculer positions
    const colWidth = 280;
    const startX = 100;

    for (const fam of FAMILY_ORDER) {
        const nodesFam = familyNodes[fam] || [];
        const col = FAMILY_COLUMNS[fam];
        const x = startX + col * colWidth;

        nodesFam.forEach((node, i) => {
            const y = 80 + i * 60;
            positions[node.id] = { x, y };
        });
    }

    return positions;
}

export function initGraph(containerId, graphData) {
    if (typeof cytoscape === 'undefined') {
        console.error('Cytoscape.js not loaded');
        return;
    }

    const container = document.getElementById(containerId);
    if (!container) return;

    // Nettoyer instance précédente
    if (cy) { cy.destroy(); cy = null; }

    const positions = computePositions(graphData.nodes);

    const elements = [
        ...graphData.nodes.map(n => ({
            data: {
                id: n.id,
                label: n.label,
                family: n.family,
                kind: n.kind,
                score: n.score,
                isInput: n.is_input_entity,
                anchorStatus: n.anchor_status,
            },
            position: positions[n.id] || { x: 100, y: 100 },
            classes: `fam-${n.family} ${n.is_input_entity ? 'input-entity' : ''} ${n.anchor_status || ''}`,
        })),
        ...graphData.edges.map(e => ({
            data: {
                id: `e-${e.source}-${e.target}`,
                source: e.source,
                target: e.target,
                type: e.type,
                unreviewed: e.is_unreviewed,
            },
            classes: e.is_unreviewed ? 'unreviewed' : '',
        })),
    ];

    cy = cytoscape({
        container,
        elements,
        style: [
            {
                selector: 'node',
                style: {
                    'label': 'data(label)',
                    'font-size': '10px',
                    'font-family': 'system-ui, sans-serif',
                    'text-valign': 'center',
                    'text-halign': 'center',
                    'width': 'mapData(score, 0, 1, 20, 50)',
                    'height': 'mapData(score, 0, 1, 20, 50)',
                    'background-color': 'data(familyColor)',
                    'border-width': 2,
                    'border-color': '#fff',
                    'color': '#212529',
                    'text-wrap': 'wrap',
                    'text-max-width': 120,
                    'overlay-padding': '6px',
                    'z-index': 10,
                },
            },
            {
                selector: 'node.input-entity',
                style: {
                    'border-color': '#f59e0b',
                    'border-width': 3,
                    'box-shadow': '0 0 8px #f59e0b',
                },
            },
            {
                selector: 'node.exact',
                style: { 'border-color': '#16a34a', 'border-width': 3 },
            },
            {
                selector: 'node.approx',
                style: { 'border-color': '#f59e0b', 'border-width': 3, 'border-style': 'dashed' },
            },
            {
                selector: 'node.non_couvert',
                style: { 'border-color': '#dc2626', 'border-width': 2, 'opacity': 0.6 },
            },
            {
                selector: 'edge',
                style: {
                    'width': 1.5,
                    'line-color': '#9ca3af',
                    'target-arrow-shape': 'triangle',
                    'target-arrow-color': '#9ca3af',
                    'curve-style': 'bezier',
                    'arrow-scale': 0.8,
                    'z-index': 1,
                },
            },
            {
                selector: 'edge.unreviewed',
                style: {
                    'line-color': '#f59e0b',
                    'target-arrow-color': '#f59e0b',
                    'line-style': 'dashed',
                },
            },
            {
                selector: 'edge:selected',
                style: { 'line-color': '#2563eb', 'target-arrow-color': '#2563eb', 'width': 3 },
            },
            {
                selector: 'node:selected',
                style: { 'border-color': '#2563eb', 'border-width': 4, 'z-index': 100 },
            },
        ],
        layout: { name: 'preset' },
        zoomingEnabled: true,
        userZoomingEnabled: true,
        panningEnabled: true,
        userPanningEnabled: true,
        boxSelectionEnabled: true,
        selectionType: 'single',
        minZoom: 0.2,
        maxZoom: 3,
        wheelSensitivity: 0.15,
    });

    // Mapper couleurs familles
    cy.nodes().forEach(n => {
        const fam = n.data('family');
        n.data('familyColor', FAMILY_COLORS[fam] || '#6b7280');
    });

    // Interactions
    setupEventHandlers();

    // Fit initial
    setTimeout(() => cy.fit(cy.elements(), 50), 100);

    return cy;
}

function setupEventHandlers() {
    // Click node -> show details (could open modal)
    cy.on('tap', 'node', (evt) => {
        const node = evt.target;
        console.log('Node clicked:', node.data());
        // Could emit custom event for app.js to handle
        document.dispatchEvent(new CustomEvent('nodeSelected', { detail: node.data() }));
    });

    // Hover effects
    cy.on('mouseover', 'node', (evt) => {
        evt.target.style('transition-duration', '0ms');
    });

    // Keyboard navigation
    cy.on('tap', (evt) => {
        if (evt.target === cy) {
            // Click background -> unselect
            cy.elements().unselect();
        }
    });
}

export function updateGraph(graphData, options = {}) {
    if (!cy) return;

    const { families = FAMILY_ORDER, maxNodes = 80 } = options;
    const filteredNodes = graphData.nodes.filter(n => families.includes(n.family)).slice(0, maxNodes);
    const filteredNodeIds = new Set(filteredNodes.map(n => n.id));
    const filteredEdges = graphData.edges.filter(e => filteredNodeIds.has(e.source) && filteredNodeIds.has(e.target));

    const positions = computePositions(filteredNodes, maxNodes);

    // Mise à jour éléments
    const currentNodes = cy.nodes();
    const currentEdges = cy.edges();

    // Supprimer ceux plus présents
    currentNodes.filter(n => !filteredNodeIds.has(n.id())).remove();
    currentEdges.filter(e => !filteredNodeIds.has(e.source().id()) || !filteredNodeIds.has(e.target().id())).remove();

    // Ajouter/mettre à jour nœuds
    for (const node of filteredNodes) {
        const existing = cy.getElementById(node.id);
        if (existing.length) {
            existing.position(positions[node.id] || existing.position());
            existing.data({ label: node.label, score: node.score, isInput: node.is_input_entity, anchorStatus: node.anchor_status });
            existing.classes(`fam-${node.family} ${node.is_input_entity ? 'input-entity' : ''} ${node.anchor_status || ''}`);
        } else {
            cy.add({
                group: 'nodes',
                data: { id: node.id, label: node.label, family: node.family, kind: node.kind, score: node.score, isInput: node.is_input_entity, anchorStatus: node.anchor_status },
                position: positions[node.id] || { x: 100, y: 100 },
                classes: `fam-${node.family} ${node.is_input_entity ? 'input-entity' : ''} ${node.anchor_status || ''}`,
            });
        }
    }

    // Ajouter/mettre à jour arêtes
    for (const edge of filteredEdges) {
        const existing = cy.getElementById(`e-${edge.source}-${edge.target}`);
        if (!existing.length) {
            cy.add({
                group: 'edges',
                data: { id: `e-${edge.source}-${edge.target}`, source: edge.source, target: edge.target, type: edge.type, unreviewed: edge.is_unreviewed },
                classes: edge.is_unreviewed ? 'unreviewed' : '',
            });
        }
    }

    // Refit si demandé
    if (options.fit !== false) {
        cy.fit(cy.elements(), 50);
    }
}

export function showOntologyView(graphData) {
    if (!cy) return;

    // Vue agrégée par famille : nœuds = familles, arêtes = compteurs inter-familles
    const familyNodes = FAMILY_ORDER.map(fam => ({
        data: { id: `fam-${fam}`, label: fam, count: graphData.nodes.filter(n => n.family === fam).length },
        position: { x: 100 + FAMILY_COLUMNS[fam] * 280, y: 200 },
        classes: `fam-${fam} ontology-node`,
    }));

    const familyEdges = [];
    for (const edge of graphData.edges) {
        const sourceNode = graphData.nodes.find(n => n.id === edge.source);
        const targetNode = graphData.nodes.find(n => n.id === edge.target);
        if (sourceNode && targetNode && sourceNode.family !== targetNode.family) {
            familyEdges.push({ source: sourceNode.family, target: targetNode.family });
        }
    }

    // Compter arêtes inter-familles
    const edgeCounts = {};
    for (const e of familyEdges) {
        const key = `${e.source}→${e.target}`;
        edgeCounts[key] = (edgeCounts[key] || 0) + 1;
    }

    const familyEdgeElements = Object.entries(edgeCounts).map(([key, count]) => {
        const [source, target] = key.split('→');
        return {
            data: { id: `fam-e-${source}-${target}`, source: `fam-${source}`, target: `fam-${target}`, count, label: count.toString() },
            classes: 'ontology-edge',
        };
    });

    cy.elements().remove();
    cy.add([...familyNodes, ...familyEdgeElements]);

    // Style ontology
    cy.style()
        .selector('.ontology-node')
        .style({
            'label': 'data(label)',
            'font-size': '14px',
            'font-weight': 'bold',
            'width': 'mapData(count, 0, 100, 40, 100)',
            'height': 'mapData(count, 0, 100, 40, 100)',
            'background-color': 'data(familyColor)',
            'color': '#fff',
            'text-valign': 'center',
            'text-halign': 'center',
        })
        .selector('.ontology-edge')
        .style({
            'width': 'mapData(count, 1, 50, 2, 8)',
            'label': 'data(label)',
            'font-size': '10px',
            'line-color': '#9ca3af',
            'target-arrow-shape': 'triangle',
            'curve-style': 'bezier',
        })
        .update();

    familyNodes.forEach(n => {
        const node = cy.getElementById(n.data.id);
        if (node.length) node.data('familyColor', FAMILY_COLORS[n.data.label] || '#666');
    });

    cy.layout({ name: 'preset' }).run();
    cy.fit(cy.elements(), 50);
}

export function showDetailView(graphData) {
    if (!cy) return;
    // Revenir à la vue détaillée (initGraph)
    initGraph('cy-graph', graphData);
}

export function highlightPath(pathNodeIds) {
    if (!cy || !pathNodeIds.length) return;

    // Reset
    cy.elements().removeClass('highlighted');

    // Highlight nodes
    for (const id of pathNodeIds) {
        cy.getElementById(id).addClass('highlighted');
    }

    // Highlight edges between consecutive nodes
    for (let i = 0; i < pathNodeIds.length - 1; i++) {
        const edge = cy.edges(`[source="${pathNodeIds[i]}"][target="${pathNodeIds[i+1]}"]`);
        edge.addClass('highlighted');
    }

    // Style highlight
    if (!cy.style().selector('.highlighted').length) {
        cy.style()
            .selector('.highlighted')
            .style({
                'line-color': '#2563eb',
                'target-arrow-color': '#2563eb',
                'width': 4,
                'z-index': 1000,
                'background-color': '#2563eb',
                'border-color': '#1d4ed8',
                'border-width': 4,
            })
            .update();
    }

    // Fit to path
    const pathElements = cy.collection();
    pathNodeIds.forEach(id => pathElements.merge(cy.getElementById(id)));
    for (let i = 0; i < pathNodeIds.length - 1; i++) {
        pathElements.merge(cy.edges(`[source="${pathNodeIds[i]}"][target="${pathNodeIds[i+1]}"]`));
    }
    if (pathElements.length) cy.fit(pathElements, 50);
}