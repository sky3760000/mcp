"""
Configuration — src/config/settings.py
=======================================
All runtime configuration lives here, loaded from environment variables
(or a .env file at the project root).

LEARNING NOTE — Why centralise config?
---------------------------------------
Hard-coding values like ports, model names, or file paths across multiple
files makes the project brittle. Changing one thing means hunting through
every file. Instead, we define everything once here and import `settings`
wherever we need it. Pydantic-Settings handles:

  1. Reading values from the environment (or .env file).
  2. Type-casting (strings from env → int, float, etc.).
  3. Validation — if a required field is missing or has the wrong type,
     the app fails fast at startup with a clear error rather than crashing
     deep inside a request handler.

Usage:
    from src.config.settings import settings
    print(settings.mcp_url)  # http://127.0.0.1:8000/mcp
"""

from pathlib import Path

from pydantic_settings import BaseSettings

# Absolute path to the project root (three levels up from this file).
# Used as the default base for paths like the database file.
BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    # ── Database ──────────────────────────────────────────────────────────────
    # Path to the SQLite database file.
    # Defaults to company.db in the project root.
    database_url: str = str(BASE_DIR / "company.db")

    # ── MCP Server ────────────────────────────────────────────────────────────
    # The MCP tool server (src/mcp_server/server.py) listens here.
    # The agent connects to this address to call tools.
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8000

    @property
    def mcp_url(self) -> str:
        """Full HTTP URL the agent uses to reach the MCP server."""
        return f"http://{self.mcp_host}:{self.mcp_port}/mcp"

    # ── Agent Server ──────────────────────────────────────────────────────────
    # The AI agent API (src/agent/api/app.py) listens here.
    # 0.0.0.0 means "accept connections on all network interfaces".
    agent_host: str = "0.0.0.0"
    agent_port: int = 9000

    # ── LLM (Ollama) ──────────────────────────────────────────────────────────
    # Ollama runs locally — no API key needed.
    # llama3.1 is recommended because it supports tool/function calling,
    # which is required for the LangGraph agent to invoke MCP tools.
    ollama_model: str = "llama3.1"
    # temperature=0.0 → deterministic, factual answers (best for data queries).
    # Increase toward 1.0 for more creative / varied responses.
    ollama_temperature: float = 0.0

    # ── Logging ───────────────────────────────────────────────────────────────
    log_level: str = "INFO"

    # Pydantic-Settings config: auto-load from .env file if present.
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


# Module-level singleton — import this everywhere instead of instantiating
# Settings() multiple times.
settings = Settings()
