"""
FastMCP server — exposes all tools consumed by LangGraph agents.
Run standalone: python mcp_server.py
Or import `mcp` and mount via FastAPI.
"""
import json
import asyncio
from typing import Any

from fastmcp import FastMCP

import database.rules as db_rules
import database.patterns as db_patterns
import database.tickets as db_tickets
import database.templates as db_templates
import database.jobs as db_jobs
import rag.rules_collection as rag_rules
import rag.patterns_collection as rag_patterns
from chunker import get_chunker
from config import CHUNK_SIZE, MCP_SERVER_HOST, MCP_SERVER_PORT

mcp = FastMCP("DataHarmonizer")

# ── File tools ──────────────────────────────────────────────────────────────

@mcp.tool()
def read_file_metadata(path: str) -> dict:
    """Return column names, dtypes, estimated row count and 3 sample rows."""
    chunker = get_chunker(path, CHUNK_SIZE)
    return chunker.metadata()


@mcp.tool()
def read_file_chunk(path: str, chunk_index: int = 0, chunk_size: int = CHUNK_SIZE) -> list[dict]:
    """Return a specific chunk (0-based index) as a list of row dicts."""
    chunker = get_chunker(path, chunk_size)
    for i, df in enumerate(chunker.chunks()):
        if i == chunk_index:
            return df.where(df.notna(), None).to_dict(orient="records")
    return []


# ── Rules + RAG ─────────────────────────────────────────────────────────────

@mcp.tool()
def query_rules(field: str, error_type: str) -> dict | None:
    """Exact regex match against the rules table. Returns strategy or None."""
    return db_rules.find_rule(field, error_type)


@mcp.tool()
def semantic_search_rules(description: str, top_k: int = 3) -> list[dict]:
    """ChromaDB semantic search over rules. Returns list with similarity scores."""
    return rag_rules.search(description, top_k)


# ── Patterns + RAG ──────────────────────────────────────────────────────────

@mcp.tool()
def get_patterns(status: str = "approved") -> list[dict]:
    """Return all approved patterns from the patterns table."""
    return db_patterns.get_approved_patterns()


@mcp.tool()
def semantic_search_patterns(raw_value: str, top_k: int = 3) -> list[dict]:
    """ChromaDB semantic search over approved patterns."""
    return rag_patterns.search(raw_value, top_k)


# ── Tickets ──────────────────────────────────────────────────────────────────

@mcp.tool()
def create_ticket(job_id: str, raw_value: str, suggested_value: str,
                  pattern_description: str, confidence: float) -> str:
    """Create a suggestion ticket for human review. Returns ticket ID."""
    return db_tickets.create_ticket(job_id, raw_value, suggested_value,
                                    pattern_description, confidence)


@mcp.tool()
def get_pending_tickets(limit: int = 50) -> list[dict]:
    """Return all tickets awaiting human approval."""
    return db_tickets.get_pending_tickets(limit)


@mcp.tool()
def approve_ticket(ticket_id: str, comment: str = "") -> dict:
    """
    Approve a suggestion ticket.
    Promotes the pattern to the patterns table and syncs ChromaDB.
    """
    ticket = db_tickets.get_ticket(ticket_id)
    if not ticket:
        return {"success": False, "error": "ticket not found"}

    db_tickets.resolve_ticket(ticket_id, "approved", comment or None)

    # Promote to patterns table
    import re as _re
    raw = ticket["raw_value"]
    suggested = ticket["suggested_value"]
    pattern_regex = _re.escape(raw)
    transform_expr = f"'{suggested}'"
    pid = db_patterns.add_pattern(
        pattern_regex=pattern_regex,
        transformation=ticket.get("pattern_description", ""),
        transform_expr=transform_expr,
    )
    rag_patterns.add_pattern(
        pattern_id=pid,
        pattern_regex=pattern_regex,
        transformation=ticket.get("pattern_description", ""),
        transform_expr=transform_expr,
        confidence_threshold=0.85,
    )
    return {"success": True, "pattern_id": pid}


@mcp.tool()
def reject_ticket(ticket_id: str, reason: str = "") -> dict:
    """Reject a suggestion ticket with an optional reason."""
    db_tickets.resolve_ticket(ticket_id, "rejected", reason or None)
    return {"success": True}


# ── Templates ────────────────────────────────────────────────────────────────

@mcp.tool()
def list_templates() -> list[dict]:
    """Return all approved output templates."""
    return db_templates.get_approved_templates()


@mcp.tool()
def apply_template(data: list[dict], template_name: str) -> dict:
    """
    Attempt to map data columns to the named template schema.
    Returns {mapped_data, unmapped_columns, missing_required, confidence}.
    """
    tmpl = db_templates.get_template(template_name)
    if not tmpl:
        return {"error": f"Template '{template_name}' not found"}

    schema: dict = tmpl["schema"]
    if not data:
        return {"mapped_data": [], "unmapped_columns": [], "missing_required": [], "confidence": 0.0}

    sample_cols = set(data[0].keys())
    tmpl_cols = set(schema.keys())

    # Build case-insensitive mapping
    col_map: dict[str, str] = {}
    for sc in sample_cols:
        for tc in tmpl_cols:
            if sc.lower().replace(" ", "_") == tc.lower().replace(" ", "_"):
                col_map[sc] = tc
                break

    mapped_data = []
    for row in data:
        mapped_row = {}
        for src, dst in col_map.items():
            mapped_row[dst] = row.get(src)
        mapped_data.append(mapped_row)

    unmapped = list(sample_cols - set(col_map.keys()))
    missing_required = [
        c for c, spec in schema.items()
        if spec.get("required") and c not in col_map.values()
    ]
    confidence = len(col_map) / max(len(tmpl_cols), 1)

    return {
        "mapped_data": mapped_data,
        "unmapped_columns": unmapped,
        "missing_required": missing_required,
        "confidence": round(confidence, 3),
        "template_name": template_name,
    }


@mcp.tool()
def suggest_template(inferred_schema: dict, suggested_name: str = "auto") -> str:
    """Create a pending template from an inferred schema. Returns template ID."""
    return db_templates.suggest_template(suggested_name, inferred_schema)


# ── Jobs ─────────────────────────────────────────────────────────────────────

@mcp.tool()
def create_job(file_path: str, mode: str) -> str:
    """Create a new processing job. Returns job ID."""
    return db_jobs.create_job(file_path, mode)


@mcp.tool()
def update_job_progress(job_id: str, chunk: int, total: int,
                        rows_done: int = 0, total_rows: int = 0,
                        status: str = "running", new_tickets: int = 0) -> None:
    """Update chunk-level progress for a running job."""
    db_jobs.update_progress(job_id, chunk, total, rows_done, total_rows, status, new_tickets)


@mcp.tool()
def get_job_status(job_id: str) -> dict:
    """Return current status and progress for a job."""
    job = db_jobs.get_job(job_id)
    return job or {"error": "job not found"}


if __name__ == "__main__":
    mcp.run(host=MCP_SERVER_HOST, port=MCP_SERVER_PORT)
