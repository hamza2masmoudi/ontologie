#!/usr/bin/env python3
"""ontology/validate.py — Validateur bloquant du schéma, des concepts, des nœuds/arêtes et des preuves R4."""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from cartographe.models import FAMILY_SPECIFIC_FIELDS, AssertedBy, EdgeBase, EdgeType, Family, NodeBase

SCHEMA_DIR = Path(__file__).parent / "schema"
CONCEPTS_DIR = Path(__file__).parent / "concepts"


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0

    def add_error(self, msg: str) -> None:
        self.errors.append(msg)

    def add_warning(self, msg: str) -> None:
        self.warnings.append(msg)


def normalize_text(text: str) -> str:
    """Normalise espaces et casse pour la vérification littérale R4."""
    return re.sub(r"\s+", " ", text).strip().lower()


def load_schema(schema_dir: Path = SCHEMA_DIR) -> tuple[dict[str, Any], dict[str, Any]]:
    with open(schema_dir / "kinds.yaml", encoding="utf-8") as f:
        kinds_data = yaml.safe_load(f)["families"]
    with open(schema_dir / "edges.yaml", encoding="utf-8") as f:
        edges_data = yaml.safe_load(f)["edges"]
    return kinds_data, edges_data


def _match_spec(specs: list[dict[str, Any]], family: str, kind: str) -> bool:
    for spec in specs:
        fam_ok = spec["family"] == "*" or spec["family"] == family
        kinds = spec.get("kinds", ["*"])
        kind_ok = "*" in kinds or kind in kinds
        if fam_ok and kind_ok:
            return True
    return False


def validate_evidence_r4(
    evidence_list: list[Any],
    context_label: str,
    raw_texts: dict[tuple[str, str], str] | None = None,
    result: ValidationResult | None = None,
) -> ValidationResult:
    res = result or ValidationResult()
    for idx, ev in enumerate(evidence_list):
        quote = ev.quote if hasattr(ev, "quote") else ev.get("quote", "")
        source_id = ev.source_id if hasattr(ev, "source_id") else ev.get("source_id", "")
        version = ev.version if hasattr(ev, "version") else ev.get("version", "")
        words = quote.split()
        if not quote or len(words) > 25:
            res.add_error(f"{context_label} evidence[{idx}]: quote invalide ({len(words)} mots, max 25)")
            continue
        if raw_texts is not None and (source_id, version) in raw_texts:
            norm_raw = normalize_text(raw_texts[(source_id, version)])
            norm_quote = normalize_text(quote)
            if norm_quote not in norm_raw:
                res.add_error(
                    f"{context_label} evidence[{idx}]: quote '{quote}' introuvable littéralement dans {source_id}:{version}"
                )
    return res


def validate_concepts(concepts_dir: Path = CONCEPTS_DIR, schema_dir: Path = SCHEMA_DIR) -> ValidationResult:
    """Valide tous les fichiers ontology/concepts/*.yaml."""
    res = ValidationResult()
    kinds_schema, _ = load_schema(schema_dir)
    valid_families = set(kinds_schema.keys())
    seen_ids: set[str] = set()
    parent_map: dict[str, str] = {}

    for yaml_file in sorted(concepts_dir.glob("*.yaml")):
        with open(yaml_file, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        concepts = data.get("concepts", [])
        if not concepts:
            res.add_warning(f"{yaml_file.name}: aucun concept trouvé")
            continue
        for c in concepts:
            cid = c.get("id", "")
            if not cid.startswith("concept:"):
                res.add_error(f"{yaml_file.name}: id concept invalide '{cid}' (doit commencer par 'concept:')")
                continue
            parts = cid.split(":")
            if len(parts) < 3 or parts[1] not in valid_families:
                res.add_error(f"{yaml_file.name}: famille invalide dans '{cid}'")
                continue
            if cid in seen_ids:
                res.add_error(f"{yaml_file.name}: id dupliqué '{cid}'")
            seen_ids.add(cid)
            if not c.get("label_fr"):
                res.add_error(f"{cid}: label_fr manquant")
            if c.get("asserted_by") not in ("spec", "human", "source", "rule", "llm"):
                res.add_error(f"{cid}: asserted_by invalide '{c.get('asserted_by')}'")
            if not c.get("source_id"):
                res.add_error(f"{cid}: source_id manquant")
            if c.get("review_status") not in ("validated", "unreviewed", "needs_human_review"):
                res.add_error(f"{cid}: review_status invalide '{c.get('review_status')}'")
            # Vérifier que chaque concept porte au moins un attribut métier propre à sa famille (hors 'authority' générique)
            fam_enum = Family(parts[1])
            specific_keys = [k for k in FAMILY_SPECIFIC_FIELDS.get(fam_enum, ()) if k != "authority"]
            if not any(c.get(k) not in (None, "", []) for k in specific_keys):
                res.add_error(f"{cid}: aucun attribut métier spécifique à la famille {fam_enum.value}")
            if c.get("parent"):
                parent_map[cid] = c["parent"]

    # Vérifier absence de cycle SUBCLASS_OF dans les concepts
    for cid in parent_map:
        visited: set[str] = set()
        curr: str | None = cid
        while curr and curr in parent_map:
            if curr in visited:
                res.add_error(f"Cycle SUBCLASS_OF détecté impliquant '{curr}'")
                break
            visited.add(curr)
            curr = parent_map[curr]

    return res


def validate_graph(
    nodes: list[NodeBase],
    edges: list[EdgeBase],
    schema_dir: Path = SCHEMA_DIR,
    raw_texts: dict[tuple[str, str], str] | None = None,
    allow_orphans: bool = False,
) -> ValidationResult:
    """Valide un graphe complet (nœuds, arêtes, schéma, contraintes dures, R3, R4)."""
    res = ValidationResult()
    kinds_schema, edges_schema = load_schema(schema_dir)

    node_map: dict[str, NodeBase] = {}
    for node in nodes:
        if node.id in node_map:
            res.add_error(f"Nœud dupliqué: {node.id}")
            continue
        node_map[node.id] = node

        fam = node.family.value
        if fam not in kinds_schema:
            res.add_error(f"Nœud {node.id}: famille non autorisée '{fam}'")
            continue
        allowed_kinds = kinds_schema[fam].get("kinds", {})
        if node.kind not in allowed_kinds:
            res.add_error(f"Nœud {node.id}: kind '{node.kind}' non autorisé dans '{fam}'")
            continue

        # Provenance R3
        prov = node.provenance
        if not (prov.source_id and prov.source_version and prov.source_ref and prov.source_url):
            res.add_error(f"Nœud {node.id}: provenance R3 incomplète")

        # Propriétés obligatoires (hors nœuds concept: qui sont des définitions taxonomiques)
        if not node.id.startswith("concept:"):
            kind_props = allowed_kinds[node.kind].get("properties", [])
            for prop in kind_props:
                if prop.get("required"):
                    pname = prop["name"]
                    # Mapping nom propriété YAML -> attribut NodeBase
                    attr_map = {
                        "type": ("entity_type",),
                        "gravity": ("incident_gravity", "gravity"),
                        "date": ("milestone_date",),
                        "name": ("name", "label_fr"),
                        "label": ("role_label", "label_fr"),
                        "description": ("role_description", "description", "definition"),
                        "article": ("article", "prohibited_article", "sanction_article"),
                        "target": ("sanction_target",),
                    }
                    candidates = attr_map.get(pname, (pname,))
                    val = next((getattr(node, c, None) for c in candidates if getattr(node, c, None) not in (None, "")), None)
                    if val is None and pname == "source" and prov.source_id:
                        val = prov.source_id
                    if val is None and pname == "valid_from" and prov.valid_from:
                        val = prov.valid_from
                    if val is None:
                        if pname in ("name", "title") and node.label_fr:
                            continue
                        res.add_error(f"Nœud {node.id} ({fam}:{node.kind}): propriété obligatoire '{pname}' manquante")

        if prov.evidence:
            validate_evidence_r4(prov.evidence, f"Nœud {node.id}", raw_texts, res)

    connected_ids: set[str] = set()
    subclass_adj: dict[str, list[str]] = {}

    for idx, edge in enumerate(edges):
        etype = edge.type.value
        if etype not in edges_schema:
            res.add_error(f"Arête[{idx}] {edge.source_id}->{edge.target_id}: type '{etype}' non autorisé")
            continue

        src = node_map.get(edge.source_id)
        tgt = node_map.get(edge.target_id)
        if not src:
            res.add_error(f"Arête[{idx}]: nœud source '{edge.source_id}' inexistant")
            continue
        if not tgt:
            res.add_error(f"Arête[{idx}]: nœud cible '{edge.target_id}' inexistant")
            continue

        connected_ids.add(src.id)
        connected_ids.add(tgt.id)

        spec = edges_schema[etype]
        if not _match_spec(spec["domain"], src.family.value, src.kind):
            res.add_error(
                f"Arête {etype} ({src.id}->{tgt.id}): domaine invalide {src.family.value}:{src.kind}"
            )
        if not _match_spec(spec["range"], tgt.family.value, tgt.kind):
            res.add_error(
                f"Arête {etype} ({src.id}->{tgt.id}): portée invalide {tgt.family.value}:{tgt.kind}"
            )

        # Provenance R3
        eprov = edge.provenance
        if not (eprov.source_id and eprov.source_version and eprov.source_ref and eprov.source_url):
            res.add_error(f"Arête {etype} ({src.id}->{tgt.id}): provenance R3 incomplète")

        # Contraintes dures
        if edge.type == EdgeType.MITIGATES and tgt.kind == "ProhibitedUse":
            res.add_error(f"Contrainte dure violée: MITIGATES vers ProhibitedUse ({src.id}->{tgt.id})")

        if edge.type == EdgeType.MAPS_TO:
            if src.provenance.source_id == tgt.provenance.source_id:
                res.add_error(
                    f"Contrainte dure violée: MAPS_TO intra-référentiel ({src.id}->{tgt.id})"
                )

        if src.kind == "Sanction" or tgt.kind == "Sanction":
            other = tgt if src.kind == "Sanction" else src
            if other.kind != "Norm" and other.family.value == "SystemeIA":
                res.add_error(f"Contrainte dure violée: Sanction rattachée à SystemeIA ({src.id}->{tgt.id})")

        if edge.type == EdgeType.SUBCLASS_OF:
            subclass_adj.setdefault(src.id, []).append(tgt.id)

        # Preuves R4
        if eprov.evidence:
            validate_evidence_r4(eprov.evidence, f"Arête {etype} ({src.id}->{tgt.id})", raw_texts, res)
        elif eprov.asserted_by in (AssertedBy.RULE, AssertedBy.LLM) and etype in (
            "IMPOSES_ON", "APPLIES_TO", "QUALIFIES_AS", "MAPS_TO", "SANCTIONED_BY"
        ):
            res.add_error(f"Preuve R4 manquante sur {etype} ({src.id}->{tgt.id}) asserted_by={eprov.asserted_by.value}")

    # Détection cycles SUBCLASS_OF (DFS 3 couleurs)
    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done

    def has_cycle(nid: str) -> bool:
        state[nid] = 1
        for nxt in subclass_adj.get(nid, []):
            if state.get(nxt) == 1:
                return True
            if state.get(nxt, 0) == 0 and has_cycle(nxt):
                return True
        state[nid] = 2
        return False

    for nid in subclass_adj:
        if state.get(nid, 0) == 0 and has_cycle(nid):
            res.add_error(f"Cycle SUBCLASS_OF détecté à partir de {nid}")
            break

    # Absence d'orphelins (hors concepts racines)
    if not allow_orphans and len(node_map) > 1:
        for nid in node_map:
            if nid not in connected_ids and not nid.startswith("concept:"):
                res.add_error(f"Nœud orphelin détecté: {nid}")

    return res


def main() -> int:
    res = validate_concepts()
    for w in res.warnings:
        print(f"[WARN] {w}")
    for e in res.errors:
        print(f"[ERROR] {e}")
    if not res.ok:
        print(f"Validation ÉCHOUÉE: {len(res.errors)} erreur(s)")
        return 1
    print("Validation concepts OK (0 erreur)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
