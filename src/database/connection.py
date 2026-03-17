"""
Database Connection — src/database/connection.py
=================================================
Provides a single reusable context manager for SQLite access.

LEARNING NOTE — Why a context manager?
----------------------------------------
Instead of sprinkling `conn = sqlite3.connect(...)` and `conn.close()`
throughout the codebase, we centralise connection management here.

The `@contextmanager` pattern guarantees:
  - The connection is always closed, even if an exception is raised.
  - A failed operation is automatically rolled back (no partial writes).
  - Successful operations are committed before the connection closes.

Usage:
    from src.database.connection import get_db

    with get_db() as conn:
        rows = conn.execute("SELECT * FROM users").fetchall()
    # Connection is automatically closed here — no cleanup needed.

LEARNING NOTE — sqlite3.Row
-----------------------------
By default, sqlite3 returns plain tuples: (1, "Alice", "engineer").
Setting `conn.row_factory = sqlite3.Row` makes results behave like
dictionaries, so you can write `row["name"]` instead of `row[1]`.
`dict(row)` converts a Row to a plain Python dict, which is JSON-serialisable.
"""

import sqlite3
from contextlib import contextmanager
from typing import Generator

from src.config.settings import settings


@contextmanager
def get_db() -> Generator[sqlite3.Connection, None, None]:
    """Yield a SQLite connection with row factory and auto commit/rollback."""
    conn = sqlite3.connect(settings.database_url)
    conn.row_factory = sqlite3.Row

    # Enforce foreign-key constraints (SQLite disables them by default).
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
