import sqlite3
import uuid
from datetime import datetime
from config import DB_PATH


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_ticket(job_id: str, raw_value: str, suggested_value: str,
                  pattern_description: str, confidence: float) -> str:
    tid = str(uuid.uuid4())
    with _conn() as c:
        c.execute(
            "INSERT INTO suggestion_tickets (id, job_id, raw_value, suggested_value, "
            "pattern_description, confidence) VALUES (?,?,?,?,?,?)",
            (tid, job_id, raw_value, suggested_value, pattern_description, confidence),
        )
    return tid


def get_pending_tickets(limit: int = 50) -> list[dict]:
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM suggestion_tickets WHERE status='pending' "
            "ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()]


def get_all_tickets(limit: int = 100, offset: int = 0) -> list[dict]:
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM suggestion_tickets ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset)
        ).fetchall()]


def get_ticket(ticket_id: str) -> dict | None:
    with _conn() as c:
        row = c.execute(
            "SELECT * FROM suggestion_tickets WHERE id=?", (ticket_id,)
        ).fetchone()
    return dict(row) if row else None


def resolve_ticket(ticket_id: str, status: str, comment: str | None = None) -> bool:
    """status: 'approved' | 'rejected'"""
    with _conn() as c:
        c.execute(
            "UPDATE suggestion_tickets SET status=?, human_comment=?, resolved_at=? WHERE id=?",
            (status, comment, datetime.utcnow().isoformat(), ticket_id),
        )
    return True


def pending_count() -> int:
    with _conn() as c:
        return c.execute(
            "SELECT COUNT(*) FROM suggestion_tickets WHERE status='pending'"
        ).fetchone()[0]
