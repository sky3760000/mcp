import sqlite3
import uuid
from datetime import datetime
from config import DB_PATH


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_approved_patterns() -> list[dict]:
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM patterns WHERE status='approved' ORDER BY approved_at DESC"
        ).fetchall()]


def add_pattern(pattern_regex: str, transformation: str,
                transform_expr: str | None = None,
                confidence_threshold: float = 0.85) -> str:
    pid = str(uuid.uuid4())
    with _conn() as c:
        c.execute(
            "INSERT INTO patterns (id, pattern_regex, transformation, transform_expr, "
            "confidence_threshold, approved_at) VALUES (?,?,?,?,?,?)",
            (pid, pattern_regex, transformation, transform_expr,
             confidence_threshold, datetime.utcnow().isoformat()),
        )
    return pid


def deprecate_pattern(pattern_id: str) -> None:
    with _conn() as c:
        c.execute("UPDATE patterns SET status='deprecated' WHERE id=?", (pattern_id,))
