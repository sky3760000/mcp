import sqlite3
import uuid
from datetime import datetime
from config import DB_PATH


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_job(file_path: str, mode: str) -> str:
    jid = str(uuid.uuid4())
    with _conn() as c:
        c.execute(
            "INSERT INTO jobs (id, file_path, mode) VALUES (?,?,?)",
            (jid, file_path, mode),
        )
    return jid


def update_progress(job_id: str, chunk: int, total: int,
                    rows_done: int = 0, total_rows: int = 0,
                    status: str = "running", tickets: int = 0) -> None:
    with _conn() as c:
        c.execute(
            "UPDATE jobs SET processed_chunks=?, total_chunks=?, processed_rows=?, "
            "total_rows=?, status=?, tickets_created=tickets_created+? WHERE id=?",
            (chunk, total, rows_done, total_rows, status, tickets, job_id),
        )


def complete_job(job_id: str, output_path: str | None = None,
                 error: str | None = None) -> None:
    status = "failed" if error else "done"
    with _conn() as c:
        c.execute(
            "UPDATE jobs SET status=?, output_path=?, error_message=?, completed_at=? WHERE id=?",
            (status, output_path, error, datetime.utcnow().isoformat(), job_id),
        )


def get_job(job_id: str) -> dict | None:
    with _conn() as c:
        row = c.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    return dict(row) if row else None


def cancel_job(job_id: str) -> bool:
    """Mark a queued or running job as cancelled. Returns True if a row was updated."""
    with _conn() as c:
        cur = c.execute(
            "UPDATE jobs SET status='cancelled', completed_at=? "
            "WHERE id=? AND status IN ('queued','running')",
            (datetime.utcnow().isoformat(), job_id),
        )
    return cur.rowcount > 0


def get_all_jobs(limit: int = 50) -> list[dict]:
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()]
