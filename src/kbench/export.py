"""Export DevCentr JSON benchmark summaries and DuckDB Parquet public mirror snapshots."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb

from kbench.db import REPO_ROOT, get_conn, get_database_url

EXPORTS_DIR = REPO_ROOT / "exports"
MIRROR_DIR = EXPORTS_DIR / "mirror"


def _json_default(val: Any) -> Any:
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, datetime):
        return val.isoformat()
    raise TypeError(f"Unsupported type: {type(val)}")


def export_devcentr_summary(output_path: Path | None = None) -> Path:
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    target = output_path or (EXPORTS_DIR / "devcentr-summary.json")

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*)::INT AS n FROM languages;")
            total_languages = cur.fetchone()["n"]

            cur.execute("SELECT COUNT(*)::INT AS n FROM languages WHERE is_experimental = TRUE;")
            experimental_languages = cur.fetchone()["n"]

            cur.execute("SELECT COUNT(*)::INT AS n FROM challenges;")
            total_challenges = cur.fetchone()["n"]

            cur.execute("SELECT COUNT(*)::INT AS n FROM complexity_metrics;")
            total_measured = cur.fetchone()["n"]

            cur.execute("SELECT * FROM v_language_complexity_distribution ORDER BY avg_lzma_bytes ASC;")
            distributions = cur.fetchall()

            cur.execute("SELECT * FROM v_language_relative_scores ORDER BY mean_ratio_vs_median_lzma ASC;")
            relative_scores = cur.fetchall()

            cur.execute("SELECT * FROM v_challenge_baselines ORDER BY complexity_tier ASC, challenge_slug ASC;")
            challenge_baselines = cur.fetchall()

    payload = {
        "schema_version": "0.1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_totals": {
            "languages_cataloged": total_languages,
            "experimental_languages_cataloged": experimental_languages,
            "challenges": total_challenges,
            "solutions_measured": total_measured,
        },
        "language_relative_scores": relative_scores,
        "language_distributions": distributions,
        "challenge_baselines": challenge_baselines,
    }
    target.write_text(json.dumps(payload, indent=2, default=_json_default) + "\n", encoding="utf-8")
    return target


def export_parquet_mirror(mirror_dir: Path | None = None) -> Path:
    out_dir = mirror_dir or MIRROR_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    tables = [
        "languages",
        "challenges",
        "solutions",
        "complexity_metrics",
        "benchmark_runs",
    ]
    pg_url = get_database_url()
    con = duckdb.connect(":memory:")
    try:
        con.execute("INSTALL postgres; LOAD postgres;")
        con.execute(f"ATTACH '{pg_url}' AS pg (TYPE POSTGRES, READ_ONLY);")

        manifest_files = []
        for table in tables:
            pq_path = (out_dir / f"{table}.parquet").as_posix()
            con.execute(f"COPY (SELECT * FROM pg.{table}) TO '{pq_path}' (FORMAT PARQUET, COMPRESSION ZSTD);")
            row_count = con.execute(f"SELECT COUNT(*) FROM pg.{table};").fetchone()[0]
            manifest_files.append(
                {
                    "table": table,
                    "file": f"{table}.parquet",
                    "rows": int(row_count),
                    "bytes": (out_dir / f"{table}.parquet").stat().st_size,
                }
            )
    finally:
        con.close()

    manifest = {
        "schema_version": "0.1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "format": "parquet+zstd",
        "files": manifest_files,
        "query_example": "duckdb -c \"SELECT * FROM read_parquet('languages.parquet') WHERE is_experimental = true;\"",
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest_path
