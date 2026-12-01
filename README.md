# Kolmogorov Complexity Language Benchmark (`kolmogorov-bench`)

An empirical benchmark suite and high-throughput dataset pipeline for **DevCentr** that measures how programming languages distribute approximate Kolmogorov complexity across a broad range of coding challenges.

## Research Question

The Invariance Theorem states that Kolmogorov complexity *K*(*x*) across any two Turing-complete languages differs by at most an additive constant `+ O(1)`. In practical software engineering, however, finite problem sizes live *inside* that constant and inside each language's representational bias:

- Which languages have a **low intercept** (compact on simple tasks) vs. a **low slope** (stay compact as problem complexity scales across tiers)?
- How much of a language's size is **ceremony/boilerplate** versus **problem-specific algorithmic structure**?
- How do modern and experimental substrates — array languages (**Uiua**, **BQN**), interaction-combinator languages (**Bend**, **HVM2**), algebraic-effect languages (**Koka**, **Effekt**, **Flix**), and content-addressed languages (**Unison**) — compare against mainstream systems and scripting languages?

## Architecture

1. **Local High-Throughput Database (PostgreSQL 17):** Docker Compose runs a tuned local PostgreSQL instance (`127.0.0.1:5439`) with MVCC concurrency, connection pooling (`psycopg_pool`), and SQL analytical views (`v_language_complexity_distribution`, `v_challenge_baselines`, `v_language_relative_scores`).
2. **Multi-Catalog Language Ingestion:** Merges programming languages from:
   - **GitHub Linguist** (`languages.yml`, `type: programming`)
   - **PLDB** (Programming Language Database — thousands of historical, esoteric, and modern languages)
   - **Rosetta Code** (`Category:Programming_Languages`)
   - **Curated Experimental Registry** (`data/experimental_languages.json` — **Bend**, **HVM2**, **Uiua**, **BQN**, **Unison**, **Koka**, **Roc**, **Mojo**, **MoonBit**, **Futhark**, **Lean 4**, **Idris 2**, **Verse**, and more)
3. **Multi-Proxy Complexity Measurement:** Computes raw/non-whitespace bytes, SLOC, token count, Halstead volume, Shannon byte entropy, and compressed upper bounds across **LZMA2 (preset 9)**, **Zstandard (level 19)**, **Brotli (quality 11)**, **DEFLATE**, plus a **boilerplate-conditioned LZMA delta** (`C(boilerplate + source) - C(boilerplate)`).
4. **Public Mirror & DevCentr Exports:**
   - `exports/devcentr-summary.json` — compact statistical summary ready for DevCentr dashboards and blog articles.
   - `exports/mirror/*.parquet` — Zstandard-compressed Parquet tables exported via DuckDB, designed for static public distribution on Cloudflare R2, Hugging Face Datasets, or GitHub Releases (queryable directly over HTTP with DuckDB without running a public Postgres server).

## Quickstart

```powershell
# 1. Configure local untracked .env from .env.example (set KBENCH_PG_PASSWORD)
# 2. Start local PostgreSQL 17
docker compose up -d

# 3. Create venv & install via uv
uv sync

# 4. Initialize schema, sync language catalogs, seed starter corpus, measure, and export
uv run kbench init-db
uv run kbench sync-languages
uv run kbench seed-challenges
uv run kbench measure --run-label initial-seed
uv run kbench report
uv run kbench export-mirror

# 5. Scale up with real multi-language solutions from Rosetta Code
uv run kbench import-rosetta --workers 6
uv run kbench measure --run-label rosetta-scale
uv run kbench export-mirror
```
