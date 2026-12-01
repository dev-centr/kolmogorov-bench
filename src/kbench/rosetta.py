"""Concurrent Rosetta Code harvester for scaling multi-language solution corpora."""

from __future__ import annotations

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx
from psycopg.types.json import Jsonb

from kbench.catalog import ROSETTA_API_URL, slugify
from kbench.db import get_conn

HEADER_RE = re.compile(r"^==\s*\{\{header\|([^}|]+)", re.MULTILINE | re.IGNORECASE)
LANG_BLOCK_RE = re.compile(
    r"<(?:syntaxhighlight|lang)\b[^>]*>(.*?)</(?:syntaxhighlight|lang)>",
    re.DOTALL | re.IGNORECASE,
)


def _fetch_task_wikitext(task_title: str) -> tuple[str, str]:
    headers = {"User-Agent": "DevCentr-KolmogorovBench/0.1 (+https://devcentr.org)"}
    params = {
        "action": "parse",
        "page": task_title,
        "prop": "wikitext",
        "format": "json",
    }
    with httpx.Client(headers=headers, timeout=30.0) as client:
        resp = client.get(ROSETTA_API_URL, params=params)
        resp.raise_for_status()
        data = resp.json()
        wikitext = data.get("parse", {}).get("wikitext", {}).get("*", "")
        return task_title, wikitext


def _extract_language_blocks(wikitext: str) -> list[tuple[str, str, str]]:
    matches = list(HEADER_RE.finditer(wikitext))
    results: list[tuple[str, str, str]] = []
    for idx, match in enumerate(matches):
        lang_name = match.group(1).strip()
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(wikitext)
        section = wikitext[start:end]
        code_match = LANG_BLOCK_RE.search(section)
        if not code_match:
            continue
        code = code_match.group(1).strip("\n")
        if len(code.strip()) < 4:
            continue
        results.append((slugify(lang_name), lang_name, code + "\n"))
    return results


def import_rosetta_tasks(tasks: list[str] | None = None, workers: int = 4) -> dict[str, int]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            if tasks:
                cur.execute(
                    "SELECT slug, rosetta_task FROM challenges WHERE rosetta_task = ANY(%s);",
                    (tasks,),
                )
            else:
                cur.execute("SELECT slug, rosetta_task FROM challenges WHERE rosetta_task IS NOT NULL;")
            challenge_rows = cur.fetchall()

    task_map = {r["rosetta_task"]: r["slug"] for r in challenge_rows if r["rosetta_task"]}
    if not task_map:
        return {"tasks_fetched": 0, "solutions_inserted": 0}

    fetched: list[tuple[str, str]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(_fetch_task_wikitext, list(task_map.keys())):
            fetched.append(res)

    lang_rows: dict[str, str] = {}
    sol_rows: list[dict[str, Any]] = []
    for task_title, wikitext in fetched:
        challenge_slug = task_map[task_title]
        for lang_slug, lang_name, code in _extract_language_blocks(wikitext):
            lang_rows[lang_slug] = lang_name
            sol_rows.append(
                {
                    "language_slug": lang_slug,
                    "challenge_slug": challenge_slug,
                    "variant": "rosetta",
                    "source_origin": "rosetta_code",
                    "source_hash": hashlib.sha256(code.encode("utf-8")).hexdigest(),
                    "source_code": code,
                    "metadata": Jsonb({"rosetta_task": task_title}),
                }
            )

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO languages (slug, name, source_catalogs)
                VALUES (%(slug)s, %(name)s, ARRAY['rosettacode'])
                ON CONFLICT (slug) DO NOTHING;
                """,
                [{"slug": s, "name": n} for s, n in lang_rows.items()],
            )
            cur.executemany(
                """
                INSERT INTO solutions (
                    language_slug, challenge_slug, variant, source_origin,
                    source_hash, source_code, verified, metadata
                )
                VALUES (
                    %(language_slug)s, %(challenge_slug)s, %(variant)s, %(source_origin)s,
                    %(source_hash)s, %(source_code)s, FALSE, %(metadata)s
                )
                ON CONFLICT (language_slug, challenge_slug, variant, source_hash) DO NOTHING;
                """,
                sol_rows,
            )
        conn.commit()

    return {"tasks_fetched": len(fetched), "solutions_parsed": len(sol_rows)}
