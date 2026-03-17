import asyncio
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse

import database.jobs as db_jobs
from api.schemas import JobCreate
from agents.orchestrator import run_stream
import database.jobs as db_jobs
from config import OUTPUT_DIR

import os
import threading

router = APIRouter(prefix="/jobs", tags=["jobs"])


# In-memory registry of running stream generators
_stream_registry: dict[str, any] = {}


@router.get("/")
def list_jobs(limit: int = 50):
    return db_jobs.get_all_jobs(limit)


@router.get("/{job_id}")
def get_job(job_id: str):
    job = db_jobs.get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@router.post("/")
def start_job(body: JobCreate):
    if not os.path.exists(body.file_path):
        raise HTTPException(400, f"File not found: {body.file_path}")

    job_id = db_jobs.create_job(body.file_path, body.mode)

    if body.mode == "batch":
        # Run in background thread
        def _run():
            from agents.orchestrator import run_batch
            from output_writer import write_output
            try:
                final_state = run_batch(job_id, body.file_path)
                out_path = write_output(final_state, OUTPUT_DIR)
                db_jobs.complete_job(job_id, out_path)
            except Exception as e:
                db_jobs.complete_job(job_id, error=str(e))

        t = threading.Thread(target=_run, daemon=True)
        t.start()

    return {"job_id": job_id, "mode": body.mode, "status": "queued"}


@router.get("/{job_id}/stream")
async def stream_job_events(job_id: str):
    """SSE endpoint — yields progress events for a streaming job."""
    job = db_jobs.get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    async def event_generator():
        from agents.orchestrator import run_stream
        from output_writer import write_output

        try:
            loop = asyncio.get_event_loop()
            gen = run_stream(job_id, job["file_path"])

            for chunk_num, total, state in gen:
                payload = {
                    "chunk": chunk_num,
                    "total": total,
                    "rows": len(state.get("output_rows", [])),
                    "tickets": len(state.get("tickets_created", [])),
                    "pct": round(chunk_num / total * 100, 1),
                }
                yield {"data": json.dumps(payload)}
                await asyncio.sleep(0)  # yield control

            # Final
            out_path = write_output(state, OUTPUT_DIR)
            db_jobs.complete_job(job_id, out_path)
            yield {"data": json.dumps({"status": "done", "output": out_path})}

        except Exception as e:
            db_jobs.complete_job(job_id, error=str(e))
            yield {"data": json.dumps({"status": "error", "message": str(e)})}

    return EventSourceResponse(event_generator())
