"""High-throughput concurrent measurement runner backed by PostgreSQL."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from psycopg.types.json import Jsonb

from kbench.db import create_pool, get_conn
from kbench.metrics import measure_source

UPSERT_METRIC_SQL = """
INSERT INTO complexity_metrics (
    solution_id, measured_at, raw_bytes, raw_chars, non_ws_bytes,
    loc, sloc, token_count, unique_tokens, halstead_volume,
    shannon_entropy_bits, zlib_bytes, lzma_bytes, zstd_bytes,
    brotli_bytes, boilerplate_delta_lzma_bytes, compression_ratio_lzma,
    compressor_versions
)
VALUES (
    %(solution_id)s, NOW(), %(raw_bytes)s, %(raw_chars)s, %(non_ws_bytes)s,
    %(loc)s, %(sloc)s, %(token_count)s, %(unique_tokens)s, %(halstead_volume)s,
    %(shannon_entropy_bits)s, %(zlib_bytes)s, %(lzma_bytes)s, %(zstd_bytes)s,
    %(brotli_bytes)s, %(boilerplate_delta_lzma_bytes)s, %(compression_ratio_lzma)s,
    %(compressor_versions)s
)
ON CONFLICT (solution_id) DO UPDATE SET
    measured_at = NOW(),
    raw_bytes = EXCLUDED.raw_bytes,
    raw_chars = EXCLUDED.raw_chars,
    non_ws_bytes = EXCLUDED.non_ws_bytes,
    loc = EXCLUDED.loc,
    sloc = EXCLUDED.sloc,
    token_count = EXCLUDED.token_count,
    unique_tokens = EXCLUDED.unique_tokens,
    halstead_volume = EXCLUDED.halstead_volume,
    shannon_entropy_bits = EXCLUDED.shannon_entropy_bits,
    zlib_bytes = EXCLUDED.zlib_bytes,
    lzma_bytes = EXCLUDED.lzma_bytes,
    zstd_bytes = EXCLUDED.zstd_bytes,
    brotli_bytes = EXCLUDED.brotli_bytes,
    boilerplate_delta_lzma_bytes = EXCLUDED.boilerplate_delta_lzma_bytes,
    compression_ratio_lzma = EXCLUDED.compression_ratio_lzma,
    compressor_versions = EXCLUDED.compressor_versions;
"""


def _measure_row(row: dict[str, Any]) -> dict[str, Any]:
    res = measure_source(row["source_code"], row["language_slug"])
    return {
        "solution_id": row["id"],
        "raw_bytes": res.raw_bytes,
        "raw_chars": res.raw_chars,
        "non_ws_bytes": res.non_ws_bytes,
        "loc": res.loc,
        "sloc": res.sloc,
        "token_count": res.token_count,
        "unique_tokens": res.unique_tokens,
        "halstead_volume": res.halstead_volume,
        "shannon_entropy_bits": res.shannon_entropy_bits,
        "zlib_bytes": res.zlib_bytes,
        "lzma_bytes": res.lzma_bytes,
        "zstd_bytes": res.zstd_bytes,
        "brotli_bytes": res.brotli_bytes,
        "boilerplate_delta_lzma_bytes": res.boilerplate_delta_lzma_bytes,
        "compression_ratio_lzma": res.compression_ratio_lzma,
        "compressor_versions": Jsonb(res.compressor_versions),
    }


def run_measurement_batch(
    *,
    run_label: str = "default",
    recompute_all: bool = False,
    workers: int = 8,
    batch_size: int = 500,
) -> dict[str, Any]:
    pool = create_pool(min_size=2, max_size=max(4, workers))
    try:
        with pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO benchmark_runs (run_label, config) VALUES (%s, %s) RETURNING id;",
                    (run_label, Jsonb({"workers": workers, "recompute_all": recompute_all})),
                )
                run_id = cur.fetchone()["id"]
            conn.commit()

        where = "" if recompute_all else "LEFT JOIN complexity_metrics m ON m.solution_id = s.id WHERE m.solution_id IS NULL"
        query = f"SELECT s.id, s.language_slug, s.challenge_slug, s.source_code FROM solutions s {where} ORDER BY s.id;"

        with pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query)
                rows = cur.fetchall()

        total_measured = 0
        langs_seen: set[str] = set()
        challenges_seen: set[str] = set()

        with ThreadPoolExecutor(max_workers=workers) as executor:
            for start in range(0, len(rows), batch_size):
                chunk = rows[start : start + batch_size]
                measured = list(executor.map(_measure_row, chunk))
                for r in chunk:
                    langs_seen.add(r["language_slug"])
                    challenges_seen.add(r["challenge_slug"])
                with pool.connection() as conn:
                    with conn.cursor() as cur:
                        cur.executemany(UPSERT_METRIC_SQL, measured)
                    conn.commit()
                total_measured += len(measured)

        with pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE benchmark_runs
                    SET finished_at = NOW(),
                        solutions_measured = %s,
                        languages_covered = %s,
                        challenges_covered = %s
                    WHERE id = %s;
                    """,
                    (total_measured, len(langs_seen), len(challenges_seen), run_id),
                )
            conn.commit()

        return {
            "run_id": run_id,
            "solutions_measured": total_measured,
            "languages_covered": len(langs_seen),
            "challenges_covered": len(challenges_seen),
        }
    finally:
        pool.close()
