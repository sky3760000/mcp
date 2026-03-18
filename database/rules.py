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


def add_rule(field_pattern: str, error_type: str, description: str,
             example_raw: str | None = None, example_fixed: str | None = None,
             created_by: str = "human") -> int:
    """Add an intelligence-driven rule with a plain English description."""
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO rules (field_pattern, error_type, description, "
            "example_raw, example_fixed, created_by) VALUES (?,?,?,?,?,?)",
            (field_pattern, error_type, description, example_raw, example_fixed, created_by),
        )
        return cur.lastrowid


def update_rule(rule_id: int, description: str,
                example_raw: str | None = None,
                example_fixed: str | None = None) -> bool:
    """Update the description and examples for an existing rule."""
    with _conn() as c:
        cur = c.execute(
            "UPDATE rules SET description=?, example_raw=?, example_fixed=? WHERE id=?",
            (description, example_raw, example_fixed, rule_id),
        )
    return cur.rowcount > 0


def delete_rule(rule_id: int) -> bool:
    """Permanently delete a rule by ID."""
    with _conn() as c:
        cur = c.execute("DELETE FROM rules WHERE id=?", (rule_id,))
    return cur.rowcount > 0
