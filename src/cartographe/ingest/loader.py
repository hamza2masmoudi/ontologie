"""src/cartographe/ingest/loader.py — Orchestration ingest (raw -> curated JSON), validation bloquante, et chargement GraphRepo."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import yaml

from cartographe.config import settings
from cartographe.ingest.fetchers import load_manifest, save_manifest
from cartographe.ingest.parsers.ai_act import parse_ai_act
from cartographe.ingest.parsers.iso_crosswalk import parse_iso_42001_crosswalk
from cartographe.ingest.parsers.mitre_atlas import parse_mitre_atlas
from cartographe.ingest.parsers.nist_ai_100_2 import parse_nist_ai_100_2
from cartographe.ingest.parsers.nist_ai_600_1 import parse_nist_ai_600_1
from cartographe.ingest.parsers.nist_ai_rmf import parse_nist_ai_rmf
from cartographe.ingest.parsers.owasp import (
    link_owasp_editions,
    parse_owasp_2025,
    parse_owasp_2026_pdf,
)
from cartographe.ingest.parsers.tier2 import (
    parse_mitre_d3fend,
    parse_nist_800_53_r5,
    parse_nist_csf_2_0,
    parse_nist_cyber_ai_profile,
)
from cartographe.review import apply_human_reviews
from cartographe.models import (
    FAMILY_SPECIFIC_FIELDS,
    AssertedBy,
    EdgeBase,
    EdgeType,
    Family,
    NodeBase,
    Provenance,
    ReviewStatus,
)
from cartographe.repo.base import GraphRepo

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
from ontology.validate import validate_graph  # noqa: E402


def load_concept_nodes_and_edges(concepts_dir: Path | None = None) -> tuple[list[NodeBase], list[EdgeBase]]:
    cdir = concepts_dir or (settings.ontology_path / "concepts")
    nodes: list[NodeBase] = []
    edges: list[EdgeBase] = []
    seen_ids: set[str] = set()
    parent_links: list[tuple[str, str]] = []

    for yaml_file in sorted(cdir.glob("*.yaml")):
        with open(yaml_file, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        for c in data.get("concepts", []):
            cid = c["id"]
            if cid in seen_ids:
                continue
            seen_ids.add(cid)
            parts = cid.split(":")
            fam = Family(parts[1])
            raw_kind = parts[2] if len(parts) >= 3 else "Component"
            # Mapping des concepts canoniques vers le kind autorisé de la famille
            if fam == Family.ACTEUR:
                if raw_kind in ("Entity", "IdentiteNonHumaine"):
                    kind = "Entity"
                else:
                    kind = "Role"
            elif fam == Family.SYSTEME_IA and raw_kind in ("LifecyclePhase", "Direction"):
                kind = "UseCase"
            else:
                kind = raw_kind
            prov = Provenance(
                source_id=c.get("source_id", "terminologie-v0.1"),
                source_version="0.1",
                source_ref=c.get("source_ref", "§4"),
                source_url="file://docs/terminologie.md",
                asserted_by=AssertedBy(c.get("asserted_by", "spec")),
                review_status=ReviewStatus(c.get("review_status", "needs_human_review")),
                valid_from=c.get("valid_from"),
                valid_to=c.get("valid_to"),
            )
            # Hydrater tous les attributs métier propres à la famille depuis le YAML
            family_kwargs: dict[str, Any] = {}
            for fname in FAMILY_SPECIFIC_FIELDS.get(fam, ()):
                if fname in c and c[fname] is not None:
                    family_kwargs[fname] = c[fname]
            # Conserver authority si renseigné (utile pour traçabilité même hors Element)
            if "authority" in c and c["authority"] is not None:
                family_kwargs.setdefault("authority", c["authority"])

            nodes.append(NodeBase(
                id=cid,
                label_fr=c["label_fr"],
                label_en=c.get("label_en"),
                aliases=c.get("aliases", []),
                definition=c.get("definition"),
                family=fam,
                kind=kind,
                text=(c.get("definition") or c["label_fr"])[:1200],
                provenance=prov,
                **family_kwargs,
            ))
            if c.get("parent"):
                parent_links.append((cid, c["parent"]))

    for child_id, parent_id in parent_links:
        if parent_id in seen_ids:
            edges.append(EdgeBase(
                source_id=child_id,
                target_id=parent_id,
                type=EdgeType.SUBCLASS_OF,
                provenance=Provenance(
                    source_id="terminologie-v0.1",
                    source_version="0.1",
                    source_ref="§4",
                    source_url="file://docs/terminologie.md",
                    asserted_by=AssertedBy.SPEC,
                    review_status=ReviewStatus.NEEDS_HUMAN_REVIEW,
                ),
            ))
    return nodes, edges


def _save_parsed(curated_dir: Path, source_id: str, nodes: list[NodeBase], edges: list[EdgeBase], counts: dict[str, int]) -> Path:
    curated_dir.mkdir(parents=True, exist_ok=True)
    out_file = curated_dir / f"parsed_{source_id}.json"
    payload = {
        "source_id": source_id,
        "counts": counts,
        "nodes": [n.model_dump(mode="json") for n in nodes],
        "edges": [e.model_dump(mode="json") for e in edges],
    }
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_file


def ingest_sources(
    raw_dir: Path | None = None,
    curated_dir: Path | None = None,
    source_id: str | None = None,
) -> dict[str, dict[str, Any]]:
    rdir = raw_dir or settings.data_raw_path
    cdir = curated_dir or (settings.ontology_path / "curated")
    concept_nodes, _ = load_concept_nodes_and_edges()
    known_concepts = {n.id for n in concept_nodes}

    results: dict[str, dict[str, Any]] = {}

    # 1. NIST AI RMF (doit passer avant 600-1 pour lier ACHIEVES)
    rmf_subcats: set[str] = set()
    if source_id in (None, "nist-ai-rmf"):
        nodes, edges, counts = parse_nist_ai_rmf(rdir)
        rmf_subcats = {n.id for n in nodes if n.kind == "ControlObjective"}
        if nodes:
            _save_parsed(cdir, "nist-ai-rmf", nodes, edges, counts)
        results["nist-ai-rmf"] = {"nodes": len(nodes), "edges": len(edges), "counts": counts}
    else:
        rmf_file = cdir / "parsed_nist-ai-rmf.json"
        if rmf_file.exists():
            d = json.loads(rmf_file.read_text(encoding="utf-8"))
            rmf_subcats = {n["id"] for n in d.get("nodes", []) if n.get("kind") == "ControlObjective"}

    # 2. NIST AI 600-1
    if source_id in (None, "nist-ai-600-1"):
        nodes, edges, counts = parse_nist_ai_600_1(rdir, known_rmf_subcats=rmf_subcats)
        if nodes:
            _save_parsed(cdir, "nist-ai-600-1", nodes, edges, counts)
        results["nist-ai-600-1"] = {"nodes": len(nodes), "edges": len(edges), "counts": counts}

    # 3. NIST AI 100-2
    if source_id in (None, "nist-ai-100-2"):
        nodes, edges, counts = parse_nist_ai_100_2(rdir)
        if nodes:
            _save_parsed(cdir, "nist-ai-100-2", nodes, edges, counts)
        results["nist-ai-100-2"] = {"nodes": len(nodes), "edges": len(edges), "counts": counts}

    # 4. MITRE ATLAS
    if source_id in (None, "mitre-atlas"):
        nodes, edges, counts = parse_mitre_atlas(rdir, known_concept_ids=known_concepts)
        if nodes:
            _save_parsed(cdir, "mitre-atlas", nodes, edges, counts)
        results["mitre-atlas"] = {"nodes": len(nodes), "edges": len(edges), "counts": counts}

    # 5. OWASP 2025, 2026, Agentic 2026
    nodes_2025: list[NodeBase] = []
    if source_id in (None, "owasp-llm-2025"):
        nodes_2025, edges_2025, counts_2025 = parse_owasp_2025(rdir)
        if nodes_2025:
            _save_parsed(cdir, "owasp-llm-2025", nodes_2025, edges_2025, counts_2025)
        results["owasp-llm-2025"] = {"nodes": len(nodes_2025), "edges": len(edges_2025), "counts": counts_2025}

    if source_id in (None, "owasp-llm-2026"):
        nodes_2026, edges_2026, counts_2026 = parse_owasp_2026_pdf(
            rdir, "owasp-llm-2026", "2026",
            Path("owasp-llm-2026/2026/owasp_llm_2026.pdf"), "LLM",
            "https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/",
        )
        if nodes_2025 and nodes_2026:
            edges_2026.extend(link_owasp_editions(nodes_2025, nodes_2026))
        if nodes_2026:
            _save_parsed(cdir, "owasp-llm-2026", nodes_2026, edges_2026, counts_2026)
        results["owasp-llm-2026"] = {"nodes": len(nodes_2026), "edges": len(edges_2026), "counts": counts_2026}

    if source_id in (None, "owasp-agentic-2026"):
        nodes_ag, edges_ag, counts_ag = parse_owasp_2026_pdf(
            rdir, "owasp-agentic-2026", "2026-agentic",
            Path("owasp-agentic-2026/2026/owasp_agentic_2026.pdf"), "ASI",
            "https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications/",
        )
        if nodes_ag:
            _save_parsed(cdir, "owasp-agentic-2026", nodes_ag, edges_ag, counts_ag)
        results["owasp-agentic-2026"] = {"nodes": len(nodes_ag), "edges": len(edges_ag), "counts": counts_ag}

    # 6. AI Act
    if source_id in (None, "ai-act"):
        nodes_aa, edges_aa, counts_aa = parse_ai_act(rdir, known_concepts=known_concepts)
        if nodes_aa:
            _save_parsed(cdir, "ai-act", nodes_aa, edges_aa, counts_aa)
        results["ai-act"] = {"nodes": len(nodes_aa), "edges": len(edges_aa), "counts": counts_aa}

    # 6b. Tier 2 officiels (NIST CSF 2.0, NIST 800-53 r5, MITRE D3FEND)
    if source_id in (None, "nist-csf-2-0"):
        n_csf, e_csf, c_csf = parse_nist_csf_2_0(rdir)
        if n_csf:
            _save_parsed(cdir, "nist-csf-2-0", n_csf, e_csf, c_csf)
        results["nist-csf-2-0"] = {"nodes": len(n_csf), "edges": len(e_csf), "counts": c_csf}

    if source_id in (None, "nist-800-53-r5"):
        n_853, e_853, c_853 = parse_nist_800_53_r5(rdir)
        if n_853:
            _save_parsed(cdir, "nist-800-53-r5", n_853, e_853, c_853)
        results["nist-800-53-r5"] = {"nodes": len(n_853), "edges": len(e_853), "counts": c_853}

    if source_id in (None, "mitre-d3fend"):
        n_d3f, e_d3f, c_d3f = parse_mitre_d3fend(rdir)
        if n_d3f:
            _save_parsed(cdir, "mitre-d3fend", n_d3f, e_d3f, c_d3f)
        results["mitre-d3fend"] = {"nodes": len(n_d3f), "edges": len(e_d3f), "counts": c_d3f}

    if source_id in (None, "nist-cyber-ai-profile"):
        n_cap, e_cap, c_cap = parse_nist_cyber_ai_profile(rdir)
        if n_cap:
            _save_parsed(cdir, "nist-cyber-ai-profile", n_cap, e_cap, c_cap)
        results["nist-cyber-ai-profile"] = {"nodes": len(n_cap), "edges": len(e_cap), "counts": c_cap}

    # 6c. Crosswalk officiel NIST -> ISO/IEC 42001 (identifiants de clauses uniquement, zéro texte ISO — R9)
    if source_id in (None, "iso-42001"):
        n_iso, e_iso, c_iso = parse_iso_42001_crosswalk(rdir, known_rmf_subcats=rmf_subcats)
        if n_iso:
            _save_parsed(cdir, "iso-42001", n_iso, e_iso, c_iso)
        results["iso-42001"] = {"nodes": len(n_iso), "edges": len(e_iso), "counts": c_iso}

    # 7. Correspondances inter-référentiels (P6: natives OWASP->ATLAS + candidates lexicales)
    if source_id is None:
        from cartographe.ingest.mappings import (
            extract_native_owasp_atlas_mappings,
            generate_candidate_mappings,
        )
        all_parsed_nodes: list[NodeBase] = []
        nodes_by_id: dict[str, NodeBase] = {}
        for jf in sorted(cdir.glob("parsed_*.json")):
            if jf.name == "parsed_mappings.json":
                continue
            d = json.loads(jf.read_text(encoding="utf-8"))
            for n in d.get("nodes", []):
                nb = NodeBase.model_validate(n)
                if nb.id not in nodes_by_id:
                    nodes_by_id[nb.id] = nb
                    all_parsed_nodes.append(nb)
        native_edges = extract_native_owasp_atlas_mappings(rdir, nodes_by_id)
        cand_edges = generate_candidate_mappings(all_parsed_nodes, top_k=3, min_score=0.22)
        map_edges = native_edges + cand_edges
        if map_edges:
            _save_parsed(
                cdir,
                "mappings",
                [],
                map_edges,
                {"native": len(native_edges), "candidates": len(cand_edges)},
            )
        results["mappings"] = {
            "nodes": 0,
            "edges": len(map_edges),
            "counts": {"native": len(native_edges), "candidates": len(cand_edges)},
        }
        from cartographe.ingest.enrich_graph import run_structural_enrichment
        struct_counts = run_structural_enrichment(cdir)
        results["structural"] = {"nodes": 0, "edges": sum(struct_counts.values()), "counts": struct_counts}

    return results


async def load_into_repo(
    repo: GraphRepo,
    curated_dir: Path | None = None,
    source_id: str | None = None,
    validate: bool = True,
) -> dict[str, int]:
    cdir = curated_dir or (settings.ontology_path / "curated")
    all_nodes, all_edges = load_concept_nodes_and_edges()
    seen_node_ids = {n.id for n in all_nodes}

    loaded_per_source: dict[str, int] = {}
    for json_file in sorted(cdir.glob("parsed_*.json")):
        data = json.loads(json_file.read_text(encoding="utf-8"))
        sid = data["source_id"]
        if source_id and sid != source_id:
            continue
        s_nodes = [NodeBase.model_validate(n) for n in data.get("nodes", [])]
        s_edges = [EdgeBase.model_validate(e) for e in data.get("edges", [])]
        for n in s_nodes:
            if n.id not in seen_node_ids:
                seen_node_ids.add(n.id)
                all_nodes.append(n)
        all_edges.extend(s_edges)
        loaded_per_source[sid] = len(s_nodes)

    # Filtrer arêtes vers des nœuds non chargés (ex: cross-source quand source unique)
    valid_edges = [e for e in all_edges if e.source_id in seen_node_ids and e.target_id in seen_node_ids]
    all_nodes, valid_edges = apply_human_reviews(all_nodes, valid_edges)

    if validate:
        res = validate_graph(all_nodes, valid_edges, allow_orphans=True)
        if not res.ok:
            raise ValueError(f"Validation bloquante échouée ({len(res.errors)} erreurs): {res.errors[:5]}")

    await repo.delete_all()
    await repo.create_nodes_batch(all_nodes)
    await repo.create_edges_batch(valid_edges)

    # Mettre à jour manifest.yaml
    manifest = load_manifest()
    for entry in manifest.get("sources", []):
        sid = entry["source_id"]
        if sid in loaded_per_source:
            cnt = loaded_per_source[sid]
            entry["loaded_count"] = cnt
            if cnt > 0:
                entry["status"] = "partial" if sid == "nist-ai-100-2" else "loaded"
                entry["reason"] = "Chargé depuis fichier brut officiel"
    save_manifest(manifest)

    return {"nodes": len(all_nodes), "edges": len(valid_edges), **loaded_per_source}
