"""Build the regenerable test data so the suite passes on a fresh clone.

`data/extracted/` and the SQLite DB are gitignored because they are derived from
`data/raw/`. Without this, every test that reads them fails until the build
commands from the README have been run by hand. Existing artifacts are reused, so
only the first run pays for the PDF extraction.
"""

from __future__ import annotations

import sqlite3

import pytest

from scripts import extract
from src.config import DB_PATH, EXTRACTED
from src.data.db import ingest


def _extracted_is_complete() -> bool:
    texts = [EXTRACTED / f"{name[:-4]}.txt" for name in extract.EXPECTED if name.endswith(".pdf")]
    sheets = [EXTRACTED / f"{name}.csv" for name in ("README", "accounts", "orders", "tickets")]
    return all(path.exists() for path in [*texts, *sheets])


def _db_is_built() -> bool:
    # sqlite3.connect() creates an empty file when none exists, so an existing
    # file proves nothing; look for the tables.
    if not DB_PATH.exists():
        return False
    conn = sqlite3.connect(DB_PATH)
    try:
        rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    finally:
        conn.close()
    return {"accounts", "orders", "tickets"} <= {name for (name,) in rows}


@pytest.fixture(scope="session", autouse=True)
def corpus() -> None:
    if not _extracted_is_complete():
        extract.main()
    if not _db_is_built():
        ingest()
