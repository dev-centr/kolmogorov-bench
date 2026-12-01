"""CLI entry point for kolmogorov-bench."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from kbench.catalog import sync_languages
from kbench.db import get_conn, init_schema
from kbench.export import export_devcentr_summary, export_parquet_mirror
from kbench.rosetta import import_rosetta_tasks
from kbench.runner import run_measurement_batch
from kbench.seed import seed_challenges_and_solutions

app = typer.Typer(help="Kolmogorov Complexity Language Benchmark (DevCentr).")
console = Console()


@app.command("init-db")
def cmd_init_db() -> None:
    """Apply the PostgreSQL schema and analytical views."""
    init_schema()
    console.print("[green]PostgreSQL schema initialized.[/green]")


@app.command("sync-languages")
def cmd_sync_languages(
    linguist: bool = typer.Option(True, help="Fetch GitHub Linguist programming languages."),
    pldb: bool = typer.Option(True, help="Fetch PLDB comprehensive language catalog."),
    rosetta: bool = typer.Option(True, help="Fetch Rosetta Code language index."),
) -> None:
    """Pull comprehensive language lists (including Bend and other experimental languages)."""
    stats = sync_languages(include_linguist=linguist, include_pldb=pldb, include_rosetta=rosetta)
    console.print("[green]Language catalog synchronized:[/green]", stats)


@app.command("seed-challenges")
def cmd_seed_challenges() -> None:
    """Seed the starter battery of multi-tier coding challenges and contrasting-paradigm solutions."""
    stats = seed_challenges_and_solutions()
    console.print("[green]Seeded challenges and starter solutions:[/green]", stats)


@app.command("import-rosetta")
def cmd_import_rosetta(
    tasks: Optional[list[str]] = typer.Option(None, help="Specific Rosetta Code task titles to import."),
    workers: int = typer.Option(4, help="Concurrent HTTP fetch workers."),
) -> None:
    """Harvest multi-language solutions from Rosetta Code into PostgreSQL."""
    stats = import_rosetta_tasks(tasks=tasks, workers=workers)
    console.print("[green]Rosetta Code import complete:[/green]", stats)


@app.command("measure")
def cmd_measure(
    run_label: str = typer.Option("default", help="Label for this benchmark run."),
    recompute_all: bool = typer.Option(False, help="Recompute metrics even for already-measured solutions."),
    workers: int = typer.Option(8, help="Concurrent compression worker threads."),
) -> None:
    """Compute approximate Kolmogorov complexity metrics across solutions."""
    stats = run_measurement_batch(run_label=run_label, recompute_all=recompute_all, workers=workers)
    console.print("[green]Measurement batch complete:[/green]", stats)


@app.command("report")
def cmd_report(limit: int = typer.Option(25, help="Maximum languages to display.")) -> None:
    """Print the relative Kolmogorov complexity leaderboard from PostgreSQL."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    r.language_name,
                    r.is_experimental,
                    r.challenges_compared,
                    r.mean_ratio_vs_median_lzma,
                    r.mean_ratio_vs_min_lzma,
                    r.stddev_ratio_vs_median_lzma,
                    d.avg_lzma_bytes,
                    d.avg_delta_lzma_bytes,
                    d.tier_lzma_slope
                FROM v_language_relative_scores r
                JOIN v_language_complexity_distribution d ON d.language_slug = r.language_slug
                ORDER BY r.mean_ratio_vs_median_lzma ASC
                LIMIT %s;
                """,
                (limit,),
            )
            rows = cur.fetchall()

    table = Table(title="Kolmogorov Complexity Distribution (Lower Ratio = Tighter Compression)")
    table.add_column("Language")
    table.add_column("Exp?")
    table.add_column("Tasks", justify="right")
    table.add_column("K / Median", justify="right")
    table.add_column("K / Best", justify="right")
    table.add_column("Ratio StdDev", justify="right")
    table.add_column("Avg LZMA B", justify="right")
    table.add_column("Boilerplate Δ B", justify="right")
    table.add_column("Tier Slope", justify="right")

    for r in rows:
        table.add_row(
            str(r["language_name"]),
            "yes" if r["is_experimental"] else "",
            str(r["challenges_compared"]),
            str(r["mean_ratio_vs_median_lzma"]),
            str(r["mean_ratio_vs_min_lzma"]),
            str(r["stddev_ratio_vs_median_lzma"] or "0"),
            str(r["avg_lzma_bytes"]),
            str(r["avg_delta_lzma_bytes"]),
            str(r["tier_lzma_slope"] if r["tier_lzma_slope"] is not None else "-"),
        )
    console.print(table)


@app.command("export-mirror")
def cmd_export_mirror(
    summary_out: Optional[Path] = typer.Option(None, help="Output path for DevCentr JSON summary."),
    mirror_dir: Optional[Path] = typer.Option(None, help="Output directory for Parquet mirror."),
) -> None:
    """Export DevCentr JSON summary and Zstd-compressed Parquet mirror snapshots."""
    summary_path = export_devcentr_summary(summary_out)
    manifest_path = export_parquet_mirror(mirror_dir)
    console.print(f"[green]DevCentr summary:[/green] {summary_path}")
    console.print(f"[green]Parquet mirror manifest:[/green] {manifest_path}")


if __name__ == "__main__":
    app()
