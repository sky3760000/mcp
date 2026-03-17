"""
AI Agent Server
===============
LangGraph-powered agent backed by MCP tools.

Run:
    make run-agent
    # or
    PYTHONPATH=. uvicorn src.agent.api.app:app --host 0.0.0.0 --port 9000 --reload
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.agent.api.middleware import RequestLoggingMiddleware
from src.agent.api.routes import agent, health
from src.config.settings import settings
from src.utils.logging import configure_logging

_STATIC = Path(__file__).parent / "static"

configure_logging(settings.log_level)

app = FastAPI(
    title="Company AI Agent",
    description="LangGraph agent that answers questions about company users and orders via MCP tools.",
    version="1.0.0",
)

# ── Middleware ────────────────────────────────────────────────────────────────
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ────────────────────────────────────────────────────────────────────
app.include_router(health.router)
app.include_router(agent.router)

# ── Static files + UI ─────────────────────────────────────────────────────────
app.mount("/static", StaticFiles(directory=_STATIC), name="static")


@app.get("/", include_in_schema=False)
def ui():
    return FileResponse(_STATIC / "index.html")
