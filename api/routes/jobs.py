import asyncio
import json
import os
import threading
import uuid

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from sse_starlette.sse import EventSourceResponse

import database.jobs as db_jobs
from config import OUTPUT_DIR, UPLOAD_DIR

router = APIRouter(prefix="/jobs", tags=["jobs"])

# ── Cancellation registry ─────────────────────────────────────────────────────
_cancel_events: dict[str, threading.Event] = {}


def _get_cancel_event(job_id: str) -> threading.Event:
    ev = threading.Event()
    _cancel_events[job_id] = ev
    return ev


def _cleanup_event(job_id: str) -> None:
    _cancel_events.pop(job_id, None)


# ── File upload ───────────────────────────────────────────────────────────────

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a tabular file. Returns the server-side path to use when creating a job."""
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    ext = os.path.splitext(file.filename or "upload")[1].lower()
    allowed = {".csv", ".tsv", ".txt", ".xlsx", ".xls", ".ods", ".json", ".xml"}
    if ext not in allowed:
        raise HTTPException(400, f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(allowed))}")

    safe_name = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join(UPLOAD_DIR, safe_name)

    contents = await file.read()
    with open(dest, "wb") as f:
        f.write(contents)

    return {
        "file_path": dest,
        "original_name": file.filename,
        "size_bytes": len(contents),
    }


# ── List / get ────────────────────────────────────────────────────────────────

@router.get("/")
def list_jobs(limit: int = 50):
    return db_jobs.get_all_jobs(limit)


@router.get("/{job_id}")
def get_job(job_id: str):
    job = db_jobs.get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


# ── Create + start ────────────────────────────────────────────────────────────

@router.post("/")
def start_job(file_path: str = Form(...), mode: str = Form("batch")):
    if not os.path.exists(file_path):
        raise HTTPException(400, "Uploaded file not found on server. Please re-upload.")

    if mode not in ("batch", "stream"):
        raise HTTPException(400, "mode must be 'batch' or 'stream'")

    job_id = db_jobs.create_job(file_path, mode)
    cancel_event = _get_cancel_event(job_id)

    def _run_batch():
        try:
            # Import inside try so any ImportError is caught and reported
            from agents.orchestrator import run_batch
            from output_writer import write_output

            # Mark running immediately so the UI reflects activity right away
            db_jobs.update_progress(job_id=job_id, chunk=0, total=1, status="running")

            final_state = run_batch(job_id, file_path, cancel_event=cancel_event)

            if cancel_event.is_set():
                db_jobs.cancel_job(job_id)
            else:
                out_path = write_output(final_state, OUTPUT_DIR)
                db_jobs.complete_job(job_id, out_path)
        except Exception as e:
            db_jobs.complete_job(job_id, error=str(e))
        finally:
            _cleanup_event(job_id)

    def _run_stream():
        try:
            from agents.orchestrator import run_stream
            from output_writer import write_output

            # Mark running immediately — SSE hook connects when it sees 'running'
            db_jobs.update_progress(job_id=job_id, chunk=0, total=1, status="running")

            final_state = None
            for _chunk, _total, state in run_stream(job_id, file_path, cancel_event=cancel_event):
                final_state = state
                if cancel_event.is_set():
                    db_jobs.cancel_job(job_id)
                    return

            if final_state:
                out_path = write_output(final_state, OUTPUT_DIR)
                db_jobs.complete_job(job_id, out_path)
        except Exception as e:
            db_jobs.complete_job(job_id, error=str(e))
        finally:
            _cleanup_event(job_id)

    target = _run_batch if mode == "batch" else _run_stream
    threading.Thread(target=target, daemon=True).start()

    return {"job_id": job_id, "mode": mode, "status": "queued"}


# ── Cancel ────────────────────────────────────────────────────────────────────

@router.post("/{job_id}/cancel")
def cancel_job(job_id: str):
    job = db_jobs.get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job["status"] not in ("queued", "running"):
        raise HTTPException(400, f"Job is already '{job['status']}' — cannot cancel")

    if job_id in _cancel_events:
        _cancel_events[job_id].set()

    db_jobs.cancel_job(job_id)
    return {"success": True, "job_id": job_id}


# ── SSE stream (progress reader for stream-mode jobs) ─────────────────────────

@router.get("/{job_id}/stream")
async def stream_job_events(job_id: str):
    """SSE endpoint — polls DB progress for a stream-mode job and pushes events to UI."""
    job = db_jobs.get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    async def event_generator():
        last_chunk = -1
        while True:
            j = db_jobs.get_job(job_id)
            if not j:
                return

            status = j["status"]
            chunk = j.get("processed_chunks", 0)
            total = j.get("total_chunks") or 1

            if chunk != last_chunk:
                last_chunk = chunk
                payload = {
                    "chunk": chunk,
                    "total": total,
                    "rows": j.get("processed_rows", 0),
                    "tickets": j.get("tickets_created", 0),
                    "pct": round(chunk / total * 100, 1) if total else 0,
                }
                yield {"data": json.dumps(payload)}

            if status in ("done", "failed", "cancelled"):
                yield {"data": json.dumps({"status": status})}
                return

            await asyncio.sleep(1)

    return EventSourceResponse(event_generator())
