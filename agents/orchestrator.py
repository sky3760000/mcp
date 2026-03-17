"""
LangGraph Supervisor — builds and runs the pipeline StateGraph.

Flow per chunk:
  classifier (once) → extractor → [validator ‖ pattern_agent] → template_agent → END
"""
import asyncio
from langgraph.graph import StateGraph, END

from .state import PipelineState
from .classifier import classifier_agent
from .extractor import extractor_agent
from .validator import validator_agent
from .pattern_agent import pattern_agent
from .template_agent import template_agent
from chunker import get_chunker
from config import CHUNK_SIZE
import database.jobs as db_jobs


# ── Build graph ──────────────────────────────────────────────────────────────

def _build_graph() -> StateGraph:
    g = StateGraph(PipelineState)

    g.add_node("classifier", classifier_agent)
    g.add_node("extractor", extractor_agent)
    g.add_node("validator", validator_agent)
    g.add_node("pattern_agent", pattern_agent)
    g.add_node("template_agent", template_agent)

    # Sequential: classifier → extractor
    g.set_entry_point("classifier")
    g.add_edge("classifier", "extractor")

    # Semi-parallel: extractor → validator & pattern run on shared state sequentially
    # (LangGraph parallel via Send requires separate state copies; for simplicity we
    #  run validator then pattern_agent, each reading/writing validated_chunk + issues)
    g.add_edge("extractor", "validator")
    g.add_edge("validator", "pattern_agent")
    g.add_edge("pattern_agent", "template_agent")
    g.add_edge("template_agent", END)

    return g.compile()


_graph = _build_graph()


# ── Public run functions ─────────────────────────────────────────────────────

def run_batch(job_id: str, file_path: str,
              progress_callback=None) -> PipelineState:
    """
    Process all chunks sequentially.
    progress_callback(chunk_idx, total_chunks, state) called after each chunk.
    """
    chunker = get_chunker(file_path, CHUNK_SIZE)
    total = chunker.total_chunks() or 1

    state: PipelineState = {
        "job_id": job_id,
        "file_path": file_path,
        "mode": "batch",
        "total_chunks": total,
        "current_chunk": 0,
        "output_rows": [],
        "tickets_created": [],
        "errors": [],
        "classification_done": False,
    }

    for chunk_idx in range(total):
        state["current_chunk"] = chunk_idx
        state = _graph.invoke(state)

        db_jobs.update_progress(
            job_id=job_id, chunk=chunk_idx + 1, total=total,
            rows_done=len(state.get("output_rows", [])),
            total_rows=total * CHUNK_SIZE,
            status="running",
            tickets=len(state.get("tickets_created", [])),
        )

        if progress_callback:
            progress_callback(chunk_idx + 1, total, state)

    return state


def run_stream(job_id: str, file_path: str):
    """
    Generator version — yields (chunk_idx, total, state) after each chunk.
    """
    chunker = get_chunker(file_path, CHUNK_SIZE)
    total = chunker.total_chunks() or 1

    state: PipelineState = {
        "job_id": job_id,
        "file_path": file_path,
        "mode": "stream",
        "total_chunks": total,
        "current_chunk": 0,
        "output_rows": [],
        "tickets_created": [],
        "errors": [],
        "classification_done": False,
    }

    for chunk_idx in range(total):
        state["current_chunk"] = chunk_idx
        state = _graph.invoke(state)

        db_jobs.update_progress(
            job_id=job_id, chunk=chunk_idx + 1, total=total,
            rows_done=len(state.get("output_rows", [])),
            total_rows=total * CHUNK_SIZE,
            status="running",
            tickets=len(state.get("tickets_created", [])),
        )

        yield chunk_idx + 1, total, state
