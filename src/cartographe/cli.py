# src/cartographe/cli.py
# CLI Typer — commandes: fetch, ingest, load, verify, stats, serve, eval

import asyncio
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from cartographe.config import settings
from cartographe.repo import Neo4jRepo, MemoryRepo

app = typer.Typer(
    name="cartographe",
    help="Cartographe — IA × Cyber ontology mapper",
    add_completion=False,
)
console = Console()


# ===== REPO FACTORY =====

async def get_repo(use_memory: bool = False):
    if use_memory:
        repo = MemoryRepo()
    else:
        repo = Neo4jRepo(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)
    await repo.connect()
    return repo


# ===== COMMANDES =====

@app.command()
def fetch(
    source: Optional[str] = typer.Argument(None, help="Source ID à télécharger (ou --all)"),
    all_sources: bool = typer.Option(False, "--all", help="Télécharger toutes les sources Tier 1"),
    tier: int = typer.Option(1, "--tier", help="Tier à télécharger (1, 2, 3)"),
    output_dir: Path = typer.Option(settings.data_raw_path, "--output", help="Répertoire de sortie"),
):
    """Télécharge les fichiers sources depuis les sites officiels."""
    console.print("[bold blue]FETCH[/bold blue] — Téléchargement des sources")

    if not all_sources and not source:
        console.print("[red]Erreur:[/red] Spécifier --all ou un source_id")
        raise typer.Exit(1)

    from cartographe.ingest.fetchers import fetch_all_sources, vendor_cytoscape

    results = fetch_all_sources(tier=tier, source_id=None if all_sources else source)
    table = Table(title="Résultat Fetch")
    table.add_column("Source")
    table.add_column("Statut")
    table.add_column("Fichiers")
    table.add_column("Détail")
    for r in results:
        table.add_row(r.source_id, r.status, str(len(r.files)), r.reason[:80])
    console.print(table)
    try:
        cyto = vendor_cytoscape()
        console.print(f"[green]Cytoscape vendoré:[/green] {cyto}")
    except Exception as exc:
        console.print(f"[yellow]Cytoscape non vendoré:[/yellow] {exc}")


@app.command()
def ingest(
    source: Optional[str] = typer.Argument(None, help="Source ID à parser (ou --all)"),
    all_sources: bool = typer.Option(False, "--all", help="Parser toutes les sources"),
    input_dir: Path = typer.Option(settings.data_raw_path, "--input", help="Répertoire fichiers bruts"),
    output_dir: Path = typer.Option(settings.ontology_path / "curated", "--output", help="Répertoire YAML curés"),
):
    """Parse les fichiers bruts et génère les YAML curés selon mapping."""
    console.print("[bold blue]INGEST[/bold blue] — Parsing fichiers bruts → YAML curés")

    if not all_sources and not source:
        console.print("[red]Erreur:[/red] Spécifier --all ou un source_id")
        raise typer.Exit(1)

    from cartographe.ingest.loader import ingest_sources

    res = ingest_sources(raw_dir=input_dir, curated_dir=output_dir, source_id=None if all_sources else source)
    table = Table(title="Résultat Ingest")
    table.add_column("Source")
    table.add_column("Nœuds")
    table.add_column("Arêtes")
    table.add_column("Détail")
    for sid, info in res.items():
        table.add_row(sid, str(info["nodes"]), str(info["edges"]), str(info["counts"]))
    console.print(table)


@app.command()
def load(
    source: Optional[str] = typer.Argument(None, help="Source ID à charger (ou --all)"),
    all_sources: bool = typer.Option(False, "--all", help="Charger toutes les sources"),
    curated_dir: Path = typer.Option(settings.ontology_path / "curated", "--input", help="Répertoire YAML curés"),
    memory: bool = typer.Option(False, "--memory", help="Utiliser MemoryRepo (tests)"),
):
    """Charge les YAML curés dans Neo4j (avec validateur)."""
    console.print("[bold blue]LOAD[/bold blue] — Chargement Neo4j")

    if not all_sources and not source:
        console.print("[red]Erreur:[/red] Spécifier --all ou un source_id")
        raise typer.Exit(1)

    from cartographe.ingest.loader import load_into_repo

    async def _load():
        repo = await get_repo(use_memory=memory)
        try:
            counts = await load_into_repo(repo, curated_dir=curated_dir, source_id=None if all_sources else source)
            console.print(f"[green]Chargement OK:[/green] {counts}")
        finally:
            await repo.close()

    asyncio.run(_load())


@app.command()
def verify(
    source: Optional[str] = typer.Argument(None, help="Source ID à vérifier (ou --all)"),
    all_sources: bool = typer.Option(False, "--all", help="Vérifier toutes les sources chargées"),
    strict: bool = typer.Option(True, "--strict/--no-strict", help="Échouer si écart"),
):
    """Vérification indépendante: recompte fichiers bruts vs Neo4j (code séparé des loaders)."""
    console.print("[bold blue]VERIFY[/bold blue] — Vérification indépendante raw vs Neo4j")

    from cartographe.ingest.loader import load_into_repo
    from cartographe.verify.verifier import verify_repo

    async def _verify():
        use_mem = False
        try:
            repo = await get_repo(use_memory=False)
        except Exception:
            repo = await get_repo(use_memory=True)
            await load_into_repo(repo, validate=False)
            use_mem = True
        try:
            items = await verify_repo(repo)
            table = Table(title=f"Verify ({'MemoryRepo' if use_mem else 'Neo4j'})")
            table.add_column("Source")
            table.add_column("Brut")
            table.add_column("Repo")
            table.add_column("Statut")
            table.add_column("Détail")
            mismatches = 0
            for it in items:
                if it.status == "MISMATCH":
                    mismatches += 1
                table.add_row(it.source_id, str(it.raw_count), str(it.repo_count), it.status, it.detail[:60])
            console.print(table)
            if strict and mismatches > 0:
                raise typer.Exit(1)
        finally:
            await repo.close()

    asyncio.run(_verify())


@app.command()
def stats(
    source: Optional[str] = typer.Argument(None, help="Source ID (ou --all)"),
    all_sources: bool = typer.Option(False, "--all", help="Stats de toutes les sources"),
    output: Optional[Path] = typer.Option(None, "--output", help="Fichier de sortie Markdown"),
):
    """Affiche les statistiques par source: version, date, comptage attendu vs chargé, % revu, statut."""
    console.print("[bold blue]STATS[/bold blue] — Statistiques des sources")

    from cartographe.ingest.fetchers import load_manifest

    manifest = load_manifest()
    table = Table(title="Sources — Comptages (manifest)")
    table.add_column("Source ID")
    table.add_column("Version")
    table.add_column("Date")
    table.add_column("Statut")
    table.add_column("Attendu")
    table.add_column("Chargé")

    md_lines = [
        "# SOURCES.md — État des sources (généré par `cartographe stats`)",
        "",
        "| Source ID | Version | Date | Statut | Attendu | Chargé | Raison |",
        "|---|---|---|---|---|---|---|",
    ]
    for e in manifest.get("sources", []):
        if not all_sources and source and e["source_id"] != source:
            continue
        table.add_row(
            e["source_id"],
            str(e.get("version", "")),
            str(e.get("publication_date", "")),
            str(e.get("status", "")),
            str(e.get("expected_count", "")),
            str(e.get("loaded_count", 0)),
        )
        md_lines.append(
            f"| {e['source_id']} | {e.get('version', '')} | {e.get('publication_date', '')} | "
            f"{e.get('status', '')} | {e.get('expected_count', '')} | {e.get('loaded_count', 0)} | {e.get('reason', '')} |"
        )
    console.print(table)

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
        console.print(f"[green]Output written to {output}[/green]")


@app.command()
def serve(
    host: str = typer.Option(settings.host, "--host"),
    port: int = typer.Option(settings.port, "--port"),
    reload: bool = typer.Option(False, "--reload"),
):
    """Lance l'API FastAPI sur host:port."""
    console.print(f"[bold blue]SERVE[/bold blue] — API sur http://{host}:{port}")

    import uvicorn
    uvicorn.run(
        "cartographe.api.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level=settings.log_level.lower(),
    )


@app.command()
def eval(
    corpus: Path = typer.Option(Path("eval/corpus.yaml"), "--corpus"),
    output: Path = typer.Option(Path("eval/report.md"), "--output"),
    grading: Path = typer.Option(Path("eval/grading_sheet.csv"), "--grading"),
):
    """Lance l'évaluation sur le corpus."""
    console.print("[bold blue]EVAL[/bold blue] — Évaluation corpus")

    import importlib.util
    spec = importlib.util.spec_from_file_location("run_eval", Path("eval/run_eval.py"))
    if spec is None or spec.loader is None:
        console.print("[red]Erreur:[/red] eval/run_eval.py introuvable")
        raise typer.Exit(1)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    asyncio.run(mod.run_evaluation())


@app.command()
def rebuild(
    memory: bool = typer.Option(False, "--memory", help="Utiliser MemoryRepo"),
):
    """Reconstruit tout depuis les fichiers bruts (clean + ingest + load + verify)."""
    console.print("[bold red]REBUILD[/bold red] — Reconstruction complète depuis fichiers bruts")

    from cartographe.ingest.loader import ingest_sources, load_into_repo
    from cartographe.verify.verifier import verify_repo

    async def _rebuild():
        console.print("1/3 Ingesting raw files...")
        ingest_sources()
        console.print("2/3 Loading into repository...")
        repo = await get_repo(use_memory=memory)
        try:
            counts = await load_into_repo(repo)
            console.print(f"[green]Loaded:[/green] {counts}")
            console.print("3/3 Independent verification...")
            items = await verify_repo(repo)
            mismatches = [it for it in items if it.status == "MISMATCH"]
            if mismatches:
                console.print(f"[red]Mismatches detected:[/red] {mismatches}")
                raise typer.Exit(1)
            console.print("[green]REBUILD COMPLETE (0 mismatches)[/green]")
        finally:
            await repo.close()

    asyncio.run(_rebuild())


@app.command("ingest-internal")
def ingest_internal(
    xlsx: Path = typer.Option(..., "--xlsx", help="Chemin du fichier Excel interne (.xlsx)"),
    output_dir: Path = typer.Option(settings.ontology_path / "curated", "--output"),
):
    """Importe les exigences internes depuis un fichier Excel (.xlsx) vers curated JSON."""
    from cartographe.ingest.loader import _save_parsed
    from cartographe.ingest.parsers.internal_excel import parse_internal_excel

    nodes, edges, counts = parse_internal_excel(xlsx)
    if not nodes:
        console.print(f"[yellow]Aucune exigence trouvée dans {xlsx}[/yellow]")
        raise typer.Exit(1)
    out = _save_parsed(output_dir, "internal-excel", nodes, edges, counts)
    console.print(f"[green]Import interne OK:[/green] {counts} -> {out}")


@app.command()
def review(
    target_id: Optional[str] = typer.Argument(None, help="ID du nœud ou 'src|TYPE|tgt' à valider/rejeter"),
    decision: str = typer.Option("validated", "--decision", help="validated | needs_human_review | rejected"),
    note: str = typer.Option("", "--note", help="Commentaire de revue humaine"),
):
    """Revue humaine (R6) : liste les revues ou enregistre une validation humaine explicite."""
    from cartographe.review import load_human_reviews, record_human_review

    if not target_id:
        revs = load_human_reviews()
        console.print(f"[bold blue]REVIEWS[/bold blue] — {len(revs)} revue(s) humaine(s) enregistrée(s)")
        for tid, info in list(revs.items())[:30]:
            console.print(f"  - {tid}: [green]{info['decision']}[/green] ({info['reviewed_at']})")
        return

    entry = record_human_review(target_id, decision, reviewer="human-cli", note=note)
    console.print(f"[green]Revue enregistrée:[/green] {entry}")


@app.command()
def check_env():
    """Vérifie l'environnement: Python, Docker, Ollama, réseau."""
    console.print("[bold blue]CHECK ENV[/bold blue]")

    import sys
    import subprocess

    checks = [
        ("Python 3.12+", sys.version_info >= (3, 12)),
        ("Docker", _check_cmd("docker --version")),
        ("Ollama", _check_cmd("ollama --version")),
        ("Réseau (eur-lex)", _check_network("https://eur-lex.europa.eu")),
        ("Réseau (NIST)", _check_network("https://nvlpubs.nist.gov")),
        ("Réseau (GitHub)", _check_network("https://raw.githubusercontent.com")),
    ]

    table = Table(title="Environnement")
    table.add_column("Composant")
    table.add_column("Statut")

    for name, ok in checks:
        table.add_row(name, "[green]OK[/green]" if ok else "[red]KO[/red]")

    console.print(table)


def _check_cmd(cmd: str) -> bool:
    try:
        subprocess.run(cmd.split(), capture_output=True, check=True, timeout=5)
        return True
    except Exception:
        return False


def _check_network(url: str) -> bool:
    try:
        import httpx
        with httpx.Client(timeout=5) as client:
            resp = client.head(url, follow_redirects=True)
            return resp.status_code < 400
    except Exception:
        return False


if __name__ == "__main__":
    app()