"""Unit tests for database tool functions (uses an in-memory SQLite database)."""

import sqlite3
from contextlib import contextmanager
from unittest.mock import patch

import pytest

# ── Fixtures ──────────────────────────────────────────────────────────────────

_SEED_USERS = [
    (1, "Alice", "engineer"),
    (2, "Bob", "manager"),
    (3, "Dishrin", "admin"),
]
_SEED_ORDERS = [
    (1, 1, "Laptop"),
    (2, 2, "Phone"),
]


@pytest.fixture()
def in_memory_db():
    """Return a fresh in-memory SQLite connection pre-seeded with test data."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, role TEXT);
        CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, product TEXT);
        """
    )
    conn.executemany("INSERT INTO users VALUES (?, ?, ?)", _SEED_USERS)
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?)", _SEED_ORDERS)
    conn.commit()
    yield conn
    conn.close()


@contextmanager
def _patch_db(conn):
    """Context manager that patches get_db to yield the provided connection."""
    from contextlib import contextmanager as cm

    @cm
    def _fake_db():
        yield conn

    with patch("src.database.connection.get_db", _fake_db):
        yield


# ── User tool tests ───────────────────────────────────────────────────────────


def test_get_user_by_id_found(in_memory_db):
    from src.mcp_server.tools.user_tools import get_user_by_id

    with _patch_db(in_memory_db):
        result = get_user_by_id(1)

    assert result["name"] == "Alice"
    assert result["role"] == "engineer"


def test_get_user_by_id_not_found(in_memory_db):
    from src.mcp_server.tools.user_tools import get_user_by_id

    with _patch_db(in_memory_db):
        result = get_user_by_id(999)

    assert "error" in result


def test_find_users_by_role(in_memory_db):
    from src.mcp_server.tools.user_tools import find_users_by_role

    with _patch_db(in_memory_db):
        admins = find_users_by_role("admin")

    assert len(admins) == 1
    assert admins[0]["name"] == "Dishrin"


def test_find_users_by_role_case_insensitive(in_memory_db):
    from src.mcp_server.tools.user_tools import find_users_by_role

    with _patch_db(in_memory_db):
        result = find_users_by_role("ADMIN")

    assert len(result) == 1


def test_get_all_users(in_memory_db):
    from src.mcp_server.tools.user_tools import get_all_users

    with _patch_db(in_memory_db):
        users = get_all_users()

    assert len(users) == 3


# ── Order tool tests ──────────────────────────────────────────────────────────


def test_get_orders_by_user(in_memory_db):
    from src.mcp_server.tools.order_tools import get_orders_by_user

    with _patch_db(in_memory_db):
        orders = get_orders_by_user(1)

    assert len(orders) == 1
    assert orders[0]["product"] == "Laptop"
