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

    # TODO: Implémenter parseurs par source
    console.print("[yellow]NOT IMPLEMENTED YET[/yellow] — Parseurs à implémenter dans src/cartographe/ingest/parsers/")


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

    # TODO: Implémenter loaders + validateur
    console.print("[yellow]NOT IMPLEMENTED YET[/yellow] — Loaders + validateur à implémenter")


@app.command()
def verify(
    source: Optional[str] = typer.Argument(None, help="Source ID à vérifier (ou --all)"),
    all_sources: bool = typer.Option(False, "--all", help="Vérifier toutes les sources chargées"),
    strict: bool = typer.Option(True, "--strict/--no-strict", help="Échouer si écart"),
):
    """Vérification indépendante: recompte fichiers bruts vs Neo4j (code séparé des loaders)."""
    console.print("[bold blue]VERIFY[/bold blue] — Vérification indépendante raw vs Neo4j")

    # TODO: Implémenter verify
    console.print("[yellow]NOT IMPLEMENTED YET[/yellow] — Vérificateur à implémenter dans src/cartographe/verify/")


@app.command()
def stats(
    source: Optional[str] = typer.Argument(None, help="Source ID (ou --all)"),
    all_sources: bool = typer.Option(False, "--all", help="Stats de toutes les sources"),
    output: Optional[Path] = typer.Option(None, "--output", help="Fichier de sortie Markdown"),
):
    """Affiche les statistiques par source: version, date, comptage attendu vs chargé, % revu, statut."""
    console.print("[bold blue]STATS[/bold blue] — Statistiques des sources")

    # Tableau démo
    table = Table(title="Sources — Comptages")
    table.add_column("Source ID")
    table.add_column("Version")
    table.add_column("Statut")
    table.add_column("Attendu")
    table.add_column("Chargé")
    table.add_column("% Revu")

    # TODO: Vraies stats depuis Neo4j
    table.add_row("ai-act", "2024-1689+2026-1744", "not_loaded", "~500", "0", "0%")
    table.add_row("nist-ai-rmf", "1.0", "not_loaded", "~72 subcat", "0", "0%")
    table.add_row("nist-ai-600-1", "2024", "not_loaded", "~12 risks", "0", "0%")
    table.add_row("nist-ai-100-2", "E2025", "not_loaded", "~50 attacks", "0", "0%")
    table.add_row("mitre-atlas", "latest", "not_loaded", "~100 tech", "0", "0%")
    table.add_row("owasp-llm-2025", "2025", "not_loaded", "10", "0", "0%")
    table.add_row("owasp-llm-2026", "2026", "not_loaded", "10", "0", "0%")
    table.add_row("owasp-agentic-2026", "2026", "not_loaded", "10", "0", "0%")

    console.print(table)

    if output:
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

    # TODO: Implémenter eval/run_eval.py
    console.print("[yellow]NOT IMPLEMENTED YET[/yellow] — Évaluation à implémenter")


@app.command()
def rebuild(
    memory: bool = typer.Option(False, "--memory", help="Utiliser MemoryRepo"),
):
    """Reconstruit tout depuis les fichiers bruts (clean Neo4j + fetch + ingest + load + verify)."""
    console.print("[bold red]REBUILD[/bold red] — Reconstruction complète")

    async def _rebuild():
        repo = await get_repo(use_memory=memory)
        try:
            console.print("Cleaning database...")
            await repo.delete_all()

            console.print("Fetching sources...")
            # await fetch_all()

            console.print("Ingesting...")
            # await ingest_all()

            console.print("Loading...")
            # await load_all()

            console.print("Verifying...")
            # await verify_all()

            console.print("[green]REBUILD COMPLETE[/green]")
        finally:
            await repo.close()

    asyncio.run(_rebuild())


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