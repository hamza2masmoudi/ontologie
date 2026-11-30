"""src/cartographe/verify/verifier.py — Vérification indépendante raw vs GraphRepo + R4 (R5)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from cartographe.config import settings
from cartographe.ingest.fetchers import load_manifest
from cartographe.repo.base import GraphRepo


@dataclass
class VerifyItem:
    source_id: str
    raw_count: int
    repo_count: int
    status: str  # "OK" | "MISMATCH" | "NOT_LOADED"
    detail: str = ""


def _count_raw_independent(source_id: str, raw_dir: Path) -> tuple[int, str]:
    """Recompte indépendant des fichiers bruts sans réutiliser les parseurs (R5)."""
    if source_id == "ai-act":
        p = raw_dir / "ai-act" / "2024-1689+2026-1744" / "ai_act_2024_1689_en.html"
        if not p.exists():
            return 0, "HTML absent"
        txt = p.read_text(encoding="utf-8", errors="ignore")
        arts = set(re.findall(r"\bArticle\s+(\d+)\b", txt))
        return len(arts), f"{len(arts)} articles détectés dans XHTML officiel"

    if source_id == "iso-42001":
        p = raw_dir / "iso-42001" / "2023" / "NIST_AI_RMF_to_ISO_IEC_42001_Crosswalk.pdf"
        return (1, "Crosswalk officiel NIST AIRC (IDs uniquement, R9)") if p.exists() else (0, "Crosswalk absent")

    if source_id == "nist-cyber-ai-profile":
        p = raw_dir / "nist-cyber-ai-profile" / "draft" / "NIST.IR.8596.iprd.pdf"
        return (1, "PDF IR 8596 présent") if p.exists() else (0, "PDF absent")

    if source_id == "nist-ai-rmf":
        p = raw_dir / "nist-ai-rmf" / "1.0" / "playbook.json"
        if not p.exists():
            return 0, "fichier absent"
        data = json.loads(p.read_text(encoding="utf-8"))
        funcs = {x.get("type", "").upper() for x in data if x.get("type")}
        cats = {x.get("category", "") for x in data if x.get("category")}
        actions = sum(
            len([ln for ln in (x.get("section_actions") or "").splitlines() if re.match(r"^\s*[\*\-•]\s+\S", ln)])
            for x in data
        )
        return len(funcs) + len(cats) + len(data) + actions, f"{len(data)} subcats + {actions} actions"

    if source_id == "mitre-atlas":
        p = raw_dir / "mitre-atlas" / "latest" / "ATLAS-latest.yaml"
        if not p.exists():
            return 0, "fichier absent"
        d = yaml.safe_load(p.read_text(encoding="utf-8"))
        if not isinstance(d, dict):
            return 0, "YAML invalide"
        t = len(d.get("tactics", []))
        te = len(d.get("techniques", []))
        m = len(d.get("mitigations", []))
        c = len(d.get("case-studies", []))
        return t + te + m + c, f"{t} tactics, {te} tech, {m} mit, {c} cases"

    if source_id == "owasp-llm-2025":
        d = raw_dir / "owasp-llm-2025" / "2025"
        if not d.exists():
            return 0, "dossier absent"
        files = sorted(d.glob("LLM*.md"))
        return len(files), f"{len(files)} fichiers LLM*.md"

    if source_id == "nist-ai-600-1":
        p = raw_dir / "nist-ai-600-1" / "2024" / "NIST.AI.600-1.pdf"
        return (1, "PDF présent") if p.exists() else (0, "PDF absent")

    if source_id == "nist-ai-100-2":
        p = raw_dir / "nist-ai-100-2" / "E2025" / "nist.ai.100-2e2025.pdf"
        return (1, "PDF présent") if p.exists() else (0, "PDF absent")

    if source_id == "owasp-llm-2026":
        p = raw_dir / "owasp-llm-2026" / "2026" / "owasp_llm_2026.pdf"
        return (1, "PDF présent") if p.exists() else (0, "PDF absent")

    if source_id == "owasp-agentic-2026":
        p = raw_dir / "owasp-agentic-2026" / "2026" / "owasp_agentic_2026.pdf"
        return (1, "PDF présent") if p.exists() else (0, "PDF absent")

    if source_id == "nist-csf-2-0":
        p = raw_dir / "nist-csf-2-0" / "2.0" / "csf_2.0.oscal.json"
        if not p.exists():
            return 0, "OSCAL absent"
        d = json.loads(p.read_text(encoding="utf-8")).get("catalog", {})
        fns = d.get("groups", [])
        cats = [cg for fg in fns for cg in (fg.get("groups") or fg.get("controls", []))]
        subs = [ct for cg in cats for ct in cg.get("controls", [])]
        return len(fns) + len(cats) + len(subs), f"{len(fns)} fn, {len(cats)} cat, {len(subs)} subcats"

    if source_id == "nist-800-53-r5":
        p = raw_dir / "nist-800-53-r5" / "rev5" / "800-53_rev5.oscal.json"
        if not p.exists():
            return 0, "OSCAL absent"
        d = json.loads(p.read_text(encoding="utf-8")).get("catalog", {})
        grps = d.get("groups", [])
        ctrls = [c for g in grps for c in g.get("controls", [])]
        return len(grps) + len(ctrls), f"{len(grps)} familles, {len(ctrls)} contrôles de base"

    if source_id == "mitre-d3fend":
        p = raw_dir / "mitre-d3fend" / "latest" / "d3fend.json"
        if not p.exists():
            return 0, "JSON absent"
        graph = json.loads(p.read_text(encoding="utf-8")).get("@graph", [])
        ids = {x.get("d3f:d3fend-id") for x in graph if isinstance(x.get("d3f:d3fend-id"), str)}
        return len(ids), f"{len(ids)} techniques défensives D3FEND"

    return 0, "non téléchargé"


async def verify_repo(repo: GraphRepo, raw_dir: Path | None = None) -> list[VerifyItem]:
    rdir = raw_dir or settings.data_raw_path
    manifest = load_manifest()
    results: list[VerifyItem] = []

    for entry in manifest.get("sources", []):
        sid = entry["source_id"]
        if int(entry.get("tier", 3)) == 3:
            continue
        repo_count = await repo.count_nodes(source_id=sid)
        raw_count, detail = _count_raw_independent(sid, rdir)

        if entry.get("status") == "not_loaded" and repo_count == 0:
            results.append(VerifyItem(sid, raw_count, repo_count, "NOT_LOADED", entry.get("reason", "")))
            continue

        # Pour JSON/YAML structurés, égalité exacte attendue
        if sid in ("nist-ai-rmf", "mitre-atlas", "nist-csf-2-0", "nist-800-53-r5", "mitre-d3fend"):
            status = "OK" if raw_count == repo_count else "MISMATCH"
        elif sid == "owasp-llm-2025":
            status = "OK" if repo_count >= raw_count and raw_count == 10 else "MISMATCH"
        else:
            status = "OK" if (raw_count > 0 and repo_count > 0) else "MISMATCH"

        results.append(VerifyItem(sid, raw_count, repo_count, status, detail))

    return results
