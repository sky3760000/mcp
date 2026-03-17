"""
Database seeding script.

Usage:
    make db
    # or
    PYTHONPATH=. python scripts/setup_db.py
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config.settings import settings  # noqa: E402

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id    INTEGER PRIMARY KEY,
    name  TEXT    NOT NULL,
    role  TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id       INTEGER PRIMARY KEY,
    user_id  INTEGER NOT NULL REFERENCES users(id),
    product  TEXT    NOT NULL
);
"""

_USERS = [
    (1, "Alice", "engineer"),
    (2, "Bob", "manager"),
    (3, "Charlie", "analyst"),
    (4, "Dishrin", "admin"),
]

_ORDERS = [
    (1, 1, "Laptop"),
    (2, 2, "Phone"),
    (3, 3, "Monitor"),
    (4, 4, "Keyboard"),
    (5, 1, "Headphones"),
]


def setup() -> None:
    db_path = settings.database_url
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(_SCHEMA)
        conn.executemany("INSERT OR REPLACE INTO users VALUES (?, ?, ?)", _USERS)
        conn.executemany("INSERT OR REPLACE INTO orders VALUES (?, ?, ?)", _ORDERS)
        conn.commit()
        print(f"Database ready: {db_path}")
        print(f"  {len(_USERS)} users, {len(_ORDERS)} orders seeded.")
    finally:
        conn.close()


if __name__ == "__main__":
    setup()
