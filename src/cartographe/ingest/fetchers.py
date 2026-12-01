"""src/cartographe/ingest/fetchers.py — Téléchargement des sources officielles et hachage SHA-256 (R1, R2, R10)."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import yaml

from cartographe.config import settings


@dataclass
class FetchResult:
    source_id: str
    status: str  # "fetched" | "not_loaded"
    files: list[dict[str, str]]
    reason: str = ""


OWASP_2025_FILES = [
    "LLM01_PromptInjection.md",
    "LLM02_SensitiveInformationDisclosure.md",
    "LLM03_SupplyChain.md",
    "LLM04_DataModelPoisoning.md",
    "LLM05_ImproperOutputHandling.md",
    "LLM06_ExcessiveAgency.md",
    "LLM07_SystemPromptLeakage.md",
    "LLM08_VectorAndEmbeddingWeaknesses.md",
    "LLM09_Misinformation.md",
    "LLM10_UnboundedConsumption.md",
]

FETCH_SPECS: dict[str, list[tuple[str, str] | tuple[str, str, dict[str, str]]]] = {
    "ai-act": [
        (
            "https://publications.europa.eu/resource/celex/32024R1689",
            "ai_act_2024_1689_en.html",
            {"Accept": "application/xhtml+xml", "Accept-Language": "eng"},
        ),
        (
            "https://publications.europa.eu/resource/celex/32024R1689",
            "ai_act_2024_1689_fr.html",
            {"Accept": "application/xhtml+xml", "Accept-Language": "fra"},
        ),
        (
            "https://publications.europa.eu/resource/celex/32026R1744",
            "omnibus_2026_1744_en.html",
            {"Accept": "application/xhtml+xml", "Accept-Language": "eng"},
        ),
    ],
    "nist-ai-rmf": [
        ("https://airc.nist.gov/docs/playbook.json", "playbook.json"),
    ],
    "nist-ai-600-1": [
        ("https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf", "NIST.AI.600-1.pdf"),
    ],
    "nist-ai-100-2": [
        ("https://nvlpubs.nist.gov/nistpubs/ai/nist.ai.100-2e2025.pdf", "nist.ai.100-2e2025.pdf"),
        ("https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.2400-102e2026.ipd.pdf", "NIST.SP.2400-102e2026.ipd.pdf"),
    ],
    "mitre-atlas": [
        ("https://raw.githubusercontent.com/mitre-atlas/atlas-data/main/dist/v6/ATLAS-2026.10.yaml", "ATLAS-latest.yaml"),
        ("https://raw.githubusercontent.com/mitre-atlas/atlas-data/main/dist/manifest.yaml", "manifest.yaml"),
    ],
    "owasp-llm-2025": [
        (
            f"https://raw.githubusercontent.com/OWASP/www-project-top-10-for-large-language-model-applications/main/2_0_vulns/{fn}",
            fn,
        )
        for fn in OWASP_2025_FILES
    ],
    "owasp-llm-2026": [
        ("https://genai.owasp.org/download/56857/?tmstv=1785822482", "owasp_llm_2026.pdf"),
    ],
    "owasp-agentic-2026": [
        ("https://genai.owasp.org/download/52117/?tmstv=1765059207", "owasp_agentic_2026.pdf"),
    ],
    "nist-csf-2-0": [
        (
            "https://raw.githubusercontent.com/usnistgov/oscal-content/main/nist.gov/CSF/v2.0/json/NIST_CSF_v2.0_catalog.json",
            "csf_2.0.oscal.json",
        ),
    ],
    "nist-800-53-r5": [
        (
            "https://raw.githubusercontent.com/usnistgov/oscal-content/main/nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog.json",
            "800-53_rev5.oscal.json",
        ),
    ],
    "mitre-d3fend": [
        ("https://d3fend.mitre.org/ontologies/d3fend.json", "d3fend.json"),
    ],
    "nist-cyber-ai-profile": [
        ("https://nvlpubs.nist.gov/nistpubs/ir/2025/NIST.IR.8596.iprd.pdf", "NIST.IR.8596.iprd.pdf"),
    ],
    "iso-42001": [
        ("https://airc.nist.gov/docs/NIST_AI_RMF_to_ISO_IEC_42001_Crosswalk.pdf", "NIST_AI_RMF_to_ISO_IEC_42001_Crosswalk.pdf"),
    ],
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(manifest_path: Path | None = None) -> dict[str, Any]:
    path = manifest_path or (settings.ontology_path / "sources" / "manifest.yaml")
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_manifest(data: dict[str, Any], manifest_path: Path | None = None) -> None:
    path = manifest_path or (settings.ontology_path / "sources" / "manifest.yaml")
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)


def fetch_source(
    source_entry: dict[str, Any],
    data_raw_dir: Path | None = None,
    client: httpx.Client | None = None,
) -> FetchResult:
    source_id = source_entry["source_id"]
    version = str(source_entry.get("version", "latest"))
    base_dir = (data_raw_dir or settings.data_raw_path) / source_id / version

    specs = FETCH_SPECS.get(source_id)
    if not specs:
        return FetchResult(
            source_id=source_id,
            status="not_loaded",
            files=source_entry.get("files", []),
            reason=source_entry.get("reason", "Aucun fetcher configuré"),
        )

    own_client = client is None
    if own_client:
        client = httpx.Client(timeout=30, follow_redirects=True, headers={"User-Agent": "Cartographe/0.1"})

    downloaded: list[dict[str, str]] = []
    errors: list[str] = []
    try:
        for spec in specs:
            url = spec[0]
            filename = spec[1]
            extra_headers = spec[2] if len(spec) > 2 else None
            target = base_dir / filename
            try:
                resp = client.get(url, headers=extra_headers) if extra_headers else client.get(url)
                if resp.status_code == 202 or resp.status_code >= 400 or len(resp.content) == 0:
                    errors.append(f"{url} -> HTTP {resp.status_code} ({len(resp.content)} bytes)")
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(resp.content)
                rel_path = f"data/raw/{source_id}/{version}/{filename}"
                downloaded.append({"path": rel_path, "sha256": sha256_file(target)})
            except Exception as exc:
                errors.append(f"{url} -> {exc}")
    finally:
        if own_client:
            client.close()

    if downloaded and not errors:
        return FetchResult(source_id=source_id, status="fetched", files=downloaded, reason="Téléchargé depuis source officielle")
    if downloaded and errors:
        return FetchResult(source_id=source_id, status="partial", files=downloaded, reason="; ".join(errors))
    return FetchResult(
        source_id=source_id,
        status="not_loaded",
        files=[{"path": f"data/raw/{source_id}/{version}/{spec[1]}", "sha256": "PENDING_DOWNLOAD"} for spec in specs],
        reason="; ".join(errors) or "Échec téléchargement",
    )


def fetch_all_sources(tier: int = 1, source_id: str | None = None) -> list[FetchResult]:
    manifest = load_manifest()
    results: list[FetchResult] = []
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with httpx.Client(timeout=30, follow_redirects=True, headers={"User-Agent": "Cartographe/0.1"}) as client:
        for entry in manifest.get("sources", []):
            if source_id and entry["source_id"] != source_id:
                continue
            if not source_id and int(entry.get("tier", 3)) > tier:
                continue
            if int(entry.get("tier", 3)) == 3:
                continue

            res = fetch_source(entry, client=client)
            entry["files"] = res.files
            entry["retrieved_at"] = now_iso
            if res.status == "not_loaded":
                entry["status"] = "not_loaded"
                entry["reason"] = res.reason
            else:
                entry["reason"] = res.reason
            results.append(res)

    save_manifest(manifest)
    write_files_to_drop_doc(manifest)
    return results


def write_files_to_drop_doc(manifest: dict[str, Any], output_path: Path | None = None) -> None:
    """Écrit docs/FICHIERS_A_DEPOSER.md pour toute source not_loaded nécessitant un dépôt manuel (R1, R12)."""
    doc_path = output_path or (settings.ontology_path.parent / "docs" / "FICHIERS_A_DEPOSER.md")
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# FICHIERS À DÉPOSER MANUELLEMENT (R1, R12)",
        "",
        "Ce fichier liste les sources inaccessibles automatiquement (anti-bot, fichier interne ou norme payante) et l'emplacement exact où déposer les fichiers bruts.",
        "",
    ]
    for entry in manifest.get("sources", []):
        if entry.get("status") == "not_loaded" and int(entry.get("tier", 3)) in (1, 2):
            lines.append(f"## {entry['source_id']} — {entry['name']} (Tier {entry['tier']})")
            lines.append(f"- **Raison** : {entry.get('reason', 'Inaccessible')}")
            if entry.get("urls"):
                lines.append("- **URLs officielles** :")
                for u in entry["urls"]:
                    lines.append(f"  - {u}")
            if entry.get("files"):
                lines.append("- **Chemins attendus** :")
                for f in entry["files"]:
                    lines.append(f"  - `{f['path']}`")
            lines.append("")
    doc_path.write_text("\n".join(lines), encoding="utf-8")


def vendor_cytoscape() -> Path:
    """Télécharge cytoscape.min.js dans web/vendor/ pour exécution entièrement hors ligne."""
    target = settings.web_path / "vendor" / "cytoscape.min.js"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.stat().st_size > 10000:
        return target
    url = "https://unpkg.com/cytoscape@3.30.4/dist/cytoscape.min.js"
    with httpx.Client(timeout=30, follow_redirects=True) as client:
        resp = client.get(url)
        resp.raise_for_status()
        target.write_bytes(resp.content)
    return target
