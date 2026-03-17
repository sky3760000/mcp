import re
import sqlite3
from config import DB_PATH


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_all_rules() -> list[dict]:
    with _conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM rules ORDER BY id").fetchall()]


def find_rule(field: str, error_type: str) -> dict | None:
    """Exact match: field_pattern (treated as regex) × error_type."""
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM rules WHERE error_type = ?", (error_type,)
        ).fetchall()
    for row in rows:
        if re.search(row["field_pattern"], field, re.IGNORECASE):
            return dict(row)
    return None


def add_rule(field_pattern: str, error_type: str, strategy: str,
             transform_expr: str | None = None, default_value: str | None = None,
             example_raw: str | None = None, example_fixed: str | None = None) -> int:
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO rules (field_pattern, error_type, strategy, transform_expr, "
            "default_value, example_raw, example_fixed) VALUES (?,?,?,?,?,?,?)",
            (field_pattern, error_type, strategy, transform_expr, default_value,
             example_raw, example_fixed),
        )
        return cur.lastrowid
