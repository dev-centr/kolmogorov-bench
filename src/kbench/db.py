"""PostgreSQL connection pooling and schema management."""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from dotenv import load_dotenv
from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_SQL_PATH = REPO_ROOT / "sql" / "001_schema.sql"


def get_database_url() -> str:
    load_dotenv(REPO_ROOT / ".env", override=False)
    url = os.getenv("KBENCH_DATABASE_URL")
    if url:
        return url
    user = os.getenv("KBENCH_PG_USER", "kbench")
    password = os.getenv("KBENCH_PG_PASSWORD", "")
    host = os.getenv("KBENCH_PG_HOST", "127.0.0.1")
    port = os.getenv("KBENCH_PG_PORT", "5439")
    db = os.getenv("KBENCH_PG_DB", "kolmogorov_bench")
    if not password:
        raise RuntimeError(
            "KBENCH_DATABASE_URL or KBENCH_PG_PASSWORD must be set in environment or .env"
        )
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


def create_pool(min_size: int = 2, max_size: int = 16) -> ConnectionPool:
    return ConnectionPool(
        conninfo=get_database_url(),
        min_size=min_size,
        max_size=max_size,
        kwargs={"row_factory": dict_row},
        open=True,
    )


@contextmanager
def get_conn() -> Iterator[Connection]:
    with Connection.connect(get_database_url(), row_factory=dict_row) as conn:
        yield conn


def init_schema() -> None:
    sql = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()
