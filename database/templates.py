import sqlite3
import uuid
import json
from config import DB_PATH


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_approved_templates() -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM templates WHERE status='approved' ORDER BY name"
        ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d["schema"] = json.loads(d["schema_json"])
        result.append(d)
    return result


def get_template(name: str) -> dict | None:
    with _conn() as c:
        row = c.execute(
            "SELECT * FROM templates WHERE name=? AND status='approved'", (name,)
        ).fetchone()
    if not row:
        return None
    d = dict(row)
    d["schema"] = json.loads(d["schema_json"])
    return d


def suggest_template(name: str, schema: dict) -> str:
    tid = str(uuid.uuid4())
    with _conn() as c:
        c.execute(
            "INSERT OR IGNORE INTO templates (id, name, schema_json, status) VALUES (?,?,?,?)",
            (tid, name, json.dumps(schema), "pending"),
        )
    return tid


def approve_template(template_id: str) -> bool:
    with _conn() as c:
        c.execute("UPDATE templates SET status='approved' WHERE id=?", (template_id,))
    return True


def get_pending_templates() -> list[dict]:
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM templates WHERE status='pending' ORDER BY created_at DESC"
        ).fetchall()]


def delete_template(template_id: str) -> bool:
    """Permanently delete a template by ID."""
    with _conn() as c:
        cur = c.execute("DELETE FROM templates WHERE id=?", (template_id,))
    return cur.rowcount > 0
