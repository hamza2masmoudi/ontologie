#!/usr/bin/env python3
# eval/run_eval.py
# Lance l'évaluation sur le corpus et produit report.md + grading_sheet.csv

import asyncio
import csv
import json
import statistics
from pathlib import Path
from datetime import datetime
from collections import Counter, defaultdict

import httpx
import yaml


API_BASE = "http://localhost:8000/v1"
CORPUS_PATH = Path(__file__).parent / "corpus.yaml"
REPORT_PATH = Path(__file__).parent / "report.md"
GRADING_PATH = Path(__file__).parent / "grading_sheet.csv"


async def analyze_text(client: httpx.AsyncClient, text: str, options: dict = None) -> dict:
    """Appelle l'API /v1/analyze."""
    payload = {"text": text, "options": options or {}}
    resp = await client.post(f"{API_BASE}/analyze", json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def load_corpus() -> list[dict]:
    with open(CORPUS_PATH, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    entries = data["entries"]
    for e in entries:
        if e.get("text") == "__REPEAT_A_9000__":
            e["text"] = "A" * 9000
    return entries


async def run_evaluation():
    corpus = load_corpus()
    print(f"Loaded {len(corpus)} evaluation entries")

    results = []
    grading_rows = []
    latencies_ms: list[float] = []

    import os
    api_override = os.environ.get("CARTOGRAPHE_API_URL")
    if api_override:
        client_ctx = httpx.AsyncClient(base_url=api_override.rstrip("/"), timeout=60)
    else:
        from cartographe.api.main import app, _init_repo
        import cartographe.api.main as api_mod
        api_mod._repo = await _init_repo()
        transport = httpx.ASGITransport(app=app)
        client_ctx = httpx.AsyncClient(transport=transport, base_url="http://testserver/v1", timeout=60)
        print("Évaluation directe sur Cartographe API (ASGI in-process)")

    async with client_ctx as client:
        health = await client.get("/health")
        print(f"API Health: {health.json()}")

        for i, entry in enumerate(corpus, 1):
            print(f"[{i}/{len(corpus)}] {entry['id']} ({entry['type']})")
            t0 = datetime.now()
            try:
                resp = await client.post("/analyze", json={"text": entry["text"], "options": {"depth": 2, "include_unreviewed": True}}, timeout=30)
                resp.raise_for_status()
                analysis = resp.json()
                latencies_ms.append((datetime.now() - t0).total_seconds() * 1000.0)
                results.append({"entry": entry, "analysis": analysis})

                # Préparer ligne grading
                row = {
                    "entry_id": entry["id"],
                    "entry_type": entry["type"],
                    "entry_text": entry["text"][:200],
                    "expected_referentiels": ";".join(entry.get("expected_referentiels", [])),
                    "actual_referentiels": ";".join([r["referentiel"] for r in analysis.get("par_referentiel", [])]),
                    "coverage_exact": analysis.get("coverage", {}).get("exact", 0),
                    "coverage_approx": analysis.get("coverage", {}).get("approx", 0),
                    "coverage_uncovered": analysis.get("coverage", {}).get("non_couvert", 0),
                    "total_items": sum(len(r.get(k, [])) for r in analysis.get("par_referentiel", []) for k in r if isinstance(r[k], list)),
                    "summary": analysis.get("summary", "")[:200],
                    "pertinent": "",  # À remplir manuellement
                    "missing": "",
                    "false": "",
                }
                grading_rows.append(row)

            except Exception as e:
                print(f"  ERROR: {e}")
                results.append({"entry": entry, "error": str(e)})
                grading_rows.append({
                    "entry_id": entry["id"],
                    "entry_type": entry["type"],
                    "entry_text": entry["text"][:200],
                    "expected_referentiels": ";".join(entry.get("expected_referentiels", [])),
                    "actual_referentiels": "ERROR",
                    "coverage_exact": 0,
                    "coverage_approx": 0,
                    "coverage_uncovered": 0,
                    "total_items": 0,
                    "summary": f"ERROR: {e}",
                    "pertinent": "",
                    "missing": "",
                    "false": "",
                })

    # Générer report.md
    generate_report(results, corpus, latencies_ms)

    # Générer grading_sheet.csv
    generate_grading(grading_rows)

    print(f"\nReport: {REPORT_PATH}")
    print(f"Grading sheet: {GRADING_PATH}")


def generate_report(results: list[dict], corpus: list[dict], latencies_ms: list[float] | None = None):
    """Génère eval/report.md avec statistiques."""
    total = len(results)
    by_type = Counter(r["entry"]["type"] for r in results if "entry" in r)
    by_lang = Counter(r["entry"].get("language", "unknown") for r in results if "entry" in r)

    # Stats couverture
    coverages = []
    for r in results:
        if "analysis" in r:
            cov = r["analysis"].get("coverage", {})
            coverages.append({
                "exact": cov.get("exact", 0),
                "approx": cov.get("approx", 0),
                "uncovered": cov.get("non_couvert", 0),
            })

    # Items par référentiel
    ref_items = defaultdict(int)
    for r in results:
        if "analysis" in r:
            for ref in r["analysis"].get("par_referentiel", []):
                for key, items in ref.items():
                    if isinstance(items, list):
                        ref_items[ref["referentiel"]] += len(items)

    # Scores distribution
    scores_in = []
    scores_out = []
    for r in results:
        if "analysis" in r:
            # Simplification: on regarde si entry a expected_referentiels
            if r["entry"].get("expected_referentiels"):
                scores_in.append(r["analysis"].get("coverage", {}).get("exact", 0))
            else:
                scores_out.append(r["analysis"].get("coverage", {}).get("exact", 0))

    # Concepts non couverts fréquents
    uncovered_concepts = Counter()
    for r in results:
        if "analysis" in r:
            for c in r["analysis"].get("coverage", {}).get("concepts_non_couverts", []):
                uncovered_concepts[c.get("concept_le_plus_proche", "unknown")] += 1

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(f"# Evaluation Report\n\n")
        f.write(f"**Date**: {datetime.now().isoformat()}\n")
        f.write(f"**Total entries**: {total}\n\n")

        f.write("## Distribution par type d'entrée\n\n")
        for t, c in by_type.most_common():
            f.write(f"- {t}: {c}\n")
        f.write("\n")

        f.write("## Distribution par langue\n\n")
        for l, c in by_lang.most_common():
            f.write(f"- {l}: {c}\n")
        f.write("\n")

        f.write("## Couverture (moyennes)\n\n")
        if coverages:
            avg_exact = statistics.mean(c["exact"] for c in coverages)
            avg_approx = statistics.mean(c["approx"] for c in coverages)
            avg_uncovered = statistics.mean(c["uncovered"] for c in coverages)
            f.write(f"- Exact: {avg_exact:.1f}\n")
            f.write(f"- Approx: {avg_approx:.1f}\n")
            f.write(f"- Non couvert: {avg_uncovered:.1f}\n")
        f.write("\n")

        f.write("## Items par référentiel\n\n")
        for ref, count in sorted(ref_items.items(), key=lambda x: -x[1]):
            f.write(f"- {ref}: {count}\n")
        f.write("\n")

        f.write("## Distribution scores (dans périmètre vs hors périmètre)\n\n")
        if scores_in:
            f.write(f"Dans périmètre (n={len(scores_in)}): mean={statistics.mean(scores_in):.1f}, median={statistics.median(scores_in):.1f}\n")
        if scores_out:
            f.write(f"Hors périmètre (n={len(scores_out)}): mean={statistics.mean(scores_out):.1f}, median={statistics.median(scores_out):.1f}\n")
        f.write("\n")

        f.write("## Concepts non couverts les plus fréquents (top 20)\n\n")
        for concept, count in uncovered_concepts.most_common(20):
            f.write(f"- {concept}: {count}\n")
        f.write("\n")

        f.write("## Latences (p50/p95)\n\n")
        if latencies_ms:
            s_lat = sorted(latencies_ms)
            p50 = statistics.median(s_lat)
            p95 = s_lat[min(len(s_lat) - 1, int(0.95 * len(s_lat)))]
            f.write(f"- p50 : {p50:.1f} ms\n")
            f.write(f"- p95 : {p95:.1f} ms\n")
            f.write(f"- max : {max(s_lat):.1f} ms (n={len(s_lat)})\n\n")
        else:
            f.write("*Aucune mesure de latence*\n\n")

        f.write("---\n\n")
        f.write("*Note: Ce rapport est généré automatiquement. La notation humaine (grading_sheet.csv) est nécessaire pour calculer précision/rappel.*\n")


def generate_grading(grading_rows: list[dict]):
    """Génère eval/grading_sheet.csv pour notation humaine."""
    fieldnames = [
        "entry_id", "entry_type", "entry_text",
        "expected_referentiels", "actual_referentiels",
        "coverage_exact", "coverage_approx", "coverage_uncovered",
        "total_items", "summary",
        "pertinent", "missing", "false",
    ]

    with open(GRADING_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(grading_rows)


if __name__ == "__main__":
    asyncio.run(run_evaluation())