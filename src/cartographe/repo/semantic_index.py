"""src/cartographe/repo/semantic_index.py — Index vectoriel sémantique hybride (bge-m3 local).

Rôle :
- Complète la recherche fulltext trigramme par une recherche sémantique dense multilingue
  (FR <-> EN) via le modèle d'embedding local Ollama `bge-m3`.
- Permet de retrouver les techniques MITRE ATLAS / OWASP / NIST pertinentes même lorsque
  l'utilisateur emploie un vocabulaire métier français implicite absent des mots-clés exacts.

Conformité R8 (confidentialité) :
- L'index persisté (`ontology/curated/semantic_index.npz` + `semantic_index_ids.json`)
  contient EXCLUSIVEMENT les vecteurs des nœuds statiques de l'ontologie officielle.
- Aucune saisie utilisateur n'est écrite sur disque ni journalisée : le vecteur requête est
  calculé à la volée en RAM (cache LRU mémoire indexé par SHA-256 uniquement).
- Fail-safe : si Ollama est indisponible ou l'index absent, retourne `[]` sans erreur.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any

import httpx
import numpy as np

from cartographe.config import settings
from cartographe.models import Family, NodeBase
from cartographe.retrieve.fr_labels import format_display_title

EMBED_MODEL = "bge-m3"
_INDEX_NPZ = "semantic_index.npz"
_INDEX_IDS = "semantic_index_ids.json"

# Cache RAM uniquement (R8 : zéro persistance des requêtes utilisateur)
_LOADED_MATRIX: np.ndarray | None = None
_LOADED_IDS: list[str] | None = None
_INDEX_CHECKED = False
_QUERY_VEC_CACHE: OrderedDict[str, np.ndarray] = OrderedDict()
_QUERY_CACHE_MAX = 64
_OLLAMA_DOWN_UNTIL: float = 0.0


def _index_paths(curated_dir: Path | None = None) -> tuple[Path, Path]:
    cdir = curated_dir or (settings.ontology_path / "curated")
    return cdir / _INDEX_NPZ, cdir / _INDEX_IDS


def _select_indexable_nodes(nodes: list[NodeBase]) -> list[NodeBase]:
    """Sélectionne les nœuds à forte valeur sémantique (~1 000 nœuds : attaque, défense, normes clés)."""
    selected: list[NodeBase] = []
    for n in nodes:
        if n.id.startswith("concept:"):
            continue
        src = n.provenance.source_id
        # Ne pas indexer les doublons OWASP 2025 (remplacés par 2026 via SUPERSEDES)
        if src == "owasp-llm-2025":
            continue
        if n.family == Family.VOLET_ATTAQUE and n.kind in ("Technique", "Vulnerability", "Harm", "ProhibitedUse"):
            selected.append(n)
        elif n.family == Family.ELEMENT and src == "nist-cyber-ai-profile":
            selected.append(n)
        elif n.family == Family.VOLET_DEFENSE and n.kind in ("ControlObjective", "ControlImplementation"):
            if src in (
                "mitre-atlas",
                "owasp-llm-2026",
                "owasp-agentic-2026",
                "nist-ai-600-1",
                "nist-cyber-ai-profile",
                "nist-800-53-r5",
                "nist-ai-rmf",
                "nist-csf-2-0",
                "iso-42001",
            ):
                selected.append(n)
            elif src == "mitre-d3fend" and not n.is_subtechnique:
                # Garder les techniques défensives D3FEND de premier niveau
                if len(selected) < 2200:
                    selected.append(n)
    return selected


def _node_embed_text(node: NodeBase) -> str:
    fr_title, official = format_display_title(
        node.provenance.source_id,
        node.provenance.source_ref or "",
        node.label_fr,
    )
    parts = [
        f"{node.provenance.source_id} {node.provenance.source_ref or ''}".strip(),
        fr_title,
    ]
    if official and official.lower() != fr_title.lower():
        parts.append(official)
    elif node.label_en and node.label_en.lower() != fr_title.lower():
        parts.append(node.label_en)
    body = (node.definition or node.text or "").strip().replace("\n", " ")
    if body:
        parts.append(body[:280])
    return " | ".join(p for p in parts if p)


def build_semantic_index(
    curated_dir: Path | None = None,
    ollama_url: str | None = None,
    model: str = EMBED_MODEL,
    batch_size: int = 32,
) -> dict[str, Any]:
    """Précalcule la matrice d'embeddings normalisés (float16) des nœuds officiels de l'ontologie."""
    import asyncio
    from cartographe.ingest.loader import load_into_repo
    from cartographe.repo.memory_repo import MemoryRepo

    repo = MemoryRepo()
    asyncio.run(load_into_repo(repo, validate=False))
    all_nodes = list(repo._nodes.values())
    targets = _select_indexable_nodes(all_nodes)
    targets.sort(key=lambda n: n.id)

    base_url = (ollama_url or settings.ollama_url).rstrip("/")
    texts = [_node_embed_text(n) for n in targets]
    node_ids = [n.id for n in targets]

    vectors: list[list[float]] = []
    with httpx.Client(timeout=120.0) as client:
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            resp = client.post(
                f"{base_url}/api/embed",
                json={"model": model, "input": batch},
            )
            resp.raise_for_status()
            data = resp.json()
            embs = data.get("embeddings") or []
            if len(embs) != len(batch):
                raise RuntimeError(f"Ollama /api/embed a renvoyé {len(embs)} vecteurs au lieu de {len(batch)}")
            vectors.extend(embs)

    mat = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    mat_norm = (mat / norms).astype(np.float16)

    npz_path, ids_path = _index_paths(curated_dir)
    np.savez_compressed(npz_path, embeddings=mat_norm)
    ids_path.write_text(
        json.dumps({"model": model, "dim": int(mat_norm.shape[1]), "ids": node_ids}, ensure_ascii=False),
        encoding="utf-8",
    )
    return {
        "indexed_nodes": len(node_ids),
        "dim": int(mat_norm.shape[1]),
        "npz_bytes": npz_path.stat().st_size,
        "model": model,
    }


def _ensure_loaded() -> bool:
    global _LOADED_MATRIX, _LOADED_IDS, _INDEX_CHECKED
    if _INDEX_CHECKED:
        return _LOADED_MATRIX is not None and _LOADED_IDS is not None
    _INDEX_CHECKED = True
    npz_path, ids_path = _index_paths()
    if not npz_path.exists() or not ids_path.exists():
        return False
    try:
        data = np.load(npz_path)
        mat = data["embeddings"].astype(np.float32)
        meta = json.loads(ids_path.read_text(encoding="utf-8"))
        ids = meta.get("ids") or []
        if len(ids) == mat.shape[0] and mat.shape[0] > 0:
            _LOADED_MATRIX = mat
            _LOADED_IDS = ids
            return True
    except Exception:
        return False
    return False


async def semantic_search(
    query_text: str,
    top_k: int = 12,
    min_sim: float = 0.56,
    ollama_url: str | None = None,
    timeout: float = 3.5,
) -> list[tuple[str, float]]:
    """Recherche cosinus hybride dans l'index ontologique via Ollama bge-m3 (RAM-only, fail-safe)."""
    global _OLLAMA_DOWN_UNTIL
    clean = (query_text or "").strip()
    if len(clean) < 12 or not _ensure_loaded():
        return []
    assert _LOADED_MATRIX is not None and _LOADED_IDS is not None

    qhash = hashlib.sha256(clean.encode("utf-8")).hexdigest()
    qvec = _QUERY_VEC_CACHE.get(qhash)
    if qvec is not None:
        _QUERY_VEC_CACHE.move_to_end(qhash)
    else:
        now = time.monotonic()
        if now < _OLLAMA_DOWN_UNTIL:
            return []
        base_url = (ollama_url or settings.ollama_url).rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(
                    f"{base_url}/api/embed",
                    json={"model": EMBED_MODEL, "input": clean[:1200]},
                )
                resp.raise_for_status()
                embs = resp.json().get("embeddings") or []
                if not embs:
                    return []
                vec = np.asarray(embs[0], dtype=np.float32)
                norm = float(np.linalg.norm(vec))
                if norm == 0.0:
                    return []
                qvec = vec / norm
                _QUERY_VEC_CACHE[qhash] = qvec
                while len(_QUERY_VEC_CACHE) > _QUERY_CACHE_MAX:
                    _QUERY_VEC_CACHE.popitem(last=False)
        except Exception:
            # Backoff court (30s) si Ollama est arrêté, zéro impact sur les performances
            _OLLAMA_DOWN_UNTIL = time.monotonic() + 30.0
            return []

    if qvec.shape[0] != _LOADED_MATRIX.shape[1]:
        return []
    sims = _LOADED_MATRIX @ qvec
    k = min(top_k, len(_LOADED_IDS))
    top_idx = np.argpartition(sims, -k)[-k:]
    top_idx = top_idx[np.argsort(sims[top_idx])[::-1]]

    results: list[tuple[str, float]] = []
    for idx in top_idx:
        sim = float(sims[idx])
        if sim >= min_sim:
            results.append((_LOADED_IDS[int(idx)], sim))
    return results


if __name__ == "__main__":
    info = build_semantic_index()
    print("Index sémantique bge-m3 généré :", info)
