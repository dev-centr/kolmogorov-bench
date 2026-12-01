"""Fetch and merge comprehensive programming language catalogs into PostgreSQL."""

from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path
from typing import Any

import httpx
import yaml
from psycopg.types.json import Jsonb

from kbench.db import REPO_ROOT, get_conn

LINGUIST_URL = "https://raw.githubusercontent.com/github-linguist/linguist/main/lib/linguist/languages.yml"
PLDB_CSV_URL = "https://pldb.io/pldb.csv"
ROSETTA_API_URL = "https://rosettacode.org/w/api.php"
EXPERIMENTAL_PATH = REPO_ROOT / "data" / "experimental_languages.json"

SLUG_CLEAN_RE = re.compile(r"[^a-z0-9]+")


def slugify(name: str) -> str:
    s = name.strip().lower()
    s = s.replace("++", "pp").replace("#", "sharp").replace("*", "star")
    s = SLUG_CLEAN_RE.sub("-", s).strip("-")
    return s or "unknown"


def _merge_entry(
    catalog: dict[str, dict[str, Any]],
    *,
    slug: str,
    name: str,
    source: str,
    family: str | None = None,
    paradigms: list[str] | None = None,
    year_appeared: int | None = None,
    status: str | None = None,
    is_experimental: bool = False,
    extensions: list[str] | None = None,
    homepage_url: str | None = None,
    repo_url: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    if not slug or slug == "unknown":
        return
    cur = catalog.get(slug)
    if cur is None:
        catalog[slug] = {
            "slug": slug,
            "name": name,
            "family": family,
            "paradigms": sorted(set(paradigms or [])),
            "year_appeared": year_appeared,
            "status": status or ("experimental" if is_experimental else "mainstream"),
            "is_experimental": is_experimental,
            "extensions": sorted(set(extensions or [])),
            "source_catalogs": [source],
            "homepage_url": homepage_url,
            "repo_url": repo_url,
            "metadata": dict(metadata or {}),
        }
        return

    if source not in cur["source_catalogs"]:
        cur["source_catalogs"].append(source)
    if family and not cur["family"]:
        cur["family"] = family
    if paradigms:
        cur["paradigms"] = sorted(set(cur["paradigms"]) | set(paradigms))
    if year_appeared and not cur["year_appeared"]:
        cur["year_appeared"] = year_appeared
    if is_experimental:
        cur["is_experimental"] = True
        cur["status"] = "experimental"
    elif status and cur["status"] == "mainstream" and status != "mainstream":
        cur["status"] = status
    if extensions:
        cur["extensions"] = sorted(set(cur["extensions"]) | set(extensions))
    if homepage_url and not cur["homepage_url"]:
        cur["homepage_url"] = homepage_url
    if repo_url and not cur["repo_url"]:
        cur["repo_url"] = repo_url
    if metadata:
        cur["metadata"].update(metadata)


def fetch_linguist(client: httpx.Client, catalog: dict[str, dict[str, Any]]) -> int:
    resp = client.get(LINGUIST_URL, timeout=30.0)
    resp.raise_for_status()
    data = yaml.safe_load(resp.text)
    count = 0
    for name, info in data.items():
        if not isinstance(info, dict) or info.get("type") != "programming":
            continue
        slug = slugify(name)
        _merge_entry(
            catalog,
            slug=slug,
            name=name,
            source="linguist",
            family=info.get("group"),
            extensions=info.get("extensions") or [],
            metadata={
                "linguist_id": info.get("language_id"),
                "color": info.get("color"),
                "aliases": info.get("aliases") or [],
            },
        )
        count += 1
    return count


def fetch_pldb(client: httpx.Client, catalog: dict[str, dict[str, Any]]) -> int:
    resp = client.get(PLDB_CSV_URL, timeout=45.0, follow_redirects=True)
    resp.raise_for_status()
    reader = csv.DictReader(io.StringIO(resp.text))
    allowed_tags = {"pl", "esolang", "assembly", "querylanguage", "idl", "shader", "contractlanguage"}
    count = 0
    for row in reader:
        raw_tags = (row.get("tags") or row.get("type") or "").strip().lower()
        tag_set = {t.strip() for t in re.split(r"[\s,]+", raw_tags) if t.strip()}
        if not (tag_set & allowed_tags):
            continue
        name = (row.get("name") or row.get("title") or "").strip()
        if not name:
            continue
        year_raw = (row.get("appeared") or "").strip()
        year = int(year_raw) if year_raw.isdigit() and 1800 <= int(year_raw) <= 2100 else None
        if "esolang" in tag_set:
            status = "esoteric"
        elif year and year < 1985:
            status = "historical"
        else:
            status = "mainstream"
        slug = slugify(row.get("id") or row.get("pldbId") or name)
        _merge_entry(
            catalog,
            slug=slug,
            name=name,
            source="pldb",
            year_appeared=year,
            status=status,
            homepage_url=(row.get("website") or "").strip() or None,
            repo_url=(row.get("githubRepo") or "").strip() or None,
            metadata={
                "pldb_id": row.get("id") or row.get("pldbId"),
                "pldb_rank": row.get("rank"),
                "pldb_tags": sorted(tag_set),
                "creators": (row.get("creators") or "").strip() or None,
                "country": (row.get("country") or "").strip() or None,
            },
        )
        count += 1
    return count


def fetch_rosetta_languages(client: httpx.Client, catalog: dict[str, dict[str, Any]], max_pages: int = 12) -> int:
    params: dict[str, Any] = {
        "action": "query",
        "list": "categorymembers",
        "cmtitle": "Category:Programming_Languages",
        "cmtype": "subcat",
        "cmlimit": "500",
        "format": "json",
    }
    count = 0
    for _ in range(max_pages):
        resp = client.get(ROSETTA_API_URL, params=params, timeout=25.0)
        resp.raise_for_status()
        payload = resp.json()
        members = payload.get("query", {}).get("categorymembers", [])
        for m in members:
            raw_title = m.get("title", "")
            title = raw_title.removeprefix("Category:").strip()
            if not title or title.lower().startswith(("programming ", "languages ", "index.php")):
                continue
            slug = slugify(title)
            _merge_entry(
                catalog,
                slug=slug,
                name=title,
                source="rosettacode",
                metadata={"rosetta_title": title},
            )
            count += 1
        cont = payload.get("continue", {}).get("cmcontinue")
        if not cont:
            break
        params["cmcontinue"] = cont
    return count


def load_experimental_languages(catalog: dict[str, dict[str, Any]]) -> int:
    entries = json.loads(EXPERIMENTAL_PATH.read_text(encoding="utf-8"))
    for e in entries:
        _merge_entry(
            catalog,
            slug=e["slug"],
            name=e["name"],
            source="experimental_curated",
            family=e.get("family"),
            paradigms=e.get("paradigms") or [],
            year_appeared=e.get("year_appeared"),
            status=e.get("status", "experimental"),
            is_experimental=bool(e.get("is_experimental", True)),
            extensions=e.get("extensions") or [],
            homepage_url=e.get("homepage_url"),
            repo_url=e.get("repo_url"),
            metadata=e.get("metadata") or {},
        )
    return len(entries)


def sync_languages(
    *,
    include_linguist: bool = True,
    include_pldb: bool = True,
    include_rosetta: bool = True,
) -> dict[str, int]:
    catalog: dict[str, dict[str, Any]] = {}
    stats: dict[str, int] = {}

    headers = {"User-Agent": "DevCentr-KolmogorovBench/0.1 (+https://devcentr.org)"}
    with httpx.Client(headers=headers) as client:
        if include_linguist:
            try:
                stats["linguist"] = fetch_linguist(client, catalog)
            except Exception as exc:
                stats["linguist_error"] = 1
                print(f"[warn] Linguist fetch failed: {exc}")
        if include_pldb:
            try:
                stats["pldb"] = fetch_pldb(client, catalog)
            except Exception as exc:
                stats["pldb_error"] = 1
                print(f"[warn] PLDB fetch failed: {exc}")
        if include_rosetta:
            try:
                stats["rosettacode"] = fetch_rosetta_languages(client, catalog)
            except Exception as exc:
                stats["rosettacode_error"] = 1
                print(f"[warn] Rosetta Code fetch failed: {exc}")

    stats["experimental_curated"] = load_experimental_languages(catalog)

    upsert_sql = """
        INSERT INTO languages (
            slug, name, family, paradigms, year_appeared, status,
            is_experimental, extensions, source_catalogs, homepage_url,
            repo_url, metadata, updated_at
        )
        VALUES (
            %(slug)s, %(name)s, %(family)s, %(paradigms)s, %(year_appeared)s, %(status)s,
            %(is_experimental)s, %(extensions)s, %(source_catalogs)s, %(homepage_url)s,
            %(repo_url)s, %(metadata)s, NOW()
        )
        ON CONFLICT (slug) DO UPDATE SET
            name = EXCLUDED.name,
            family = COALESCE(EXCLUDED.family, languages.family),
            paradigms = (
                SELECT ARRAY(SELECT DISTINCT unnest(languages.paradigms || EXCLUDED.paradigms) ORDER BY 1)
            ),
            year_appeared = COALESCE(EXCLUDED.year_appeared, languages.year_appeared),
            status = CASE
                WHEN EXCLUDED.is_experimental THEN 'experimental'
                ELSE EXCLUDED.status
            END,
            is_experimental = languages.is_experimental OR EXCLUDED.is_experimental,
            extensions = (
                SELECT ARRAY(SELECT DISTINCT unnest(languages.extensions || EXCLUDED.extensions) ORDER BY 1)
            ),
            source_catalogs = (
                SELECT ARRAY(SELECT DISTINCT unnest(languages.source_catalogs || EXCLUDED.source_catalogs) ORDER BY 1)
            ),
            homepage_url = COALESCE(EXCLUDED.homepage_url, languages.homepage_url),
            repo_url = COALESCE(EXCLUDED.repo_url, languages.repo_url),
            metadata = languages.metadata || EXCLUDED.metadata,
            updated_at = NOW();
    """

    rows = [
        {**entry, "metadata": Jsonb(entry["metadata"])}
        for entry in catalog.values()
    ]

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.executemany(upsert_sql, rows)
        conn.commit()

    stats["total_merged"] = len(rows)
    return stats
