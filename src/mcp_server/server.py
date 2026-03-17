"""
MCP Tool Server — src/mcp_server/server.py
==========================================
The heart of the MCP layer. This server exposes company data as callable
"tools" that any MCP-compatible client (our agent, Claude Desktop, etc.)
can invoke over HTTP.

LEARNING NOTE — What is MCP?
------------------------------
MCP (Model Context Protocol) is an open standard that lets AI models
interact with external systems in a structured, safe way. Instead of the
LLM hallucinating data, it calls a *tool* — a typed function with a
clear name, description, and return value — and gets real data back.

Key idea: the LLM doesn't know HOW a tool works internally. It only sees
the tool's name and docstring, decides whether to call it, and receives
the result. This separation means you can swap the database, change the
query, or add caching without touching the agent at all.

LEARNING NOTE — Why FastMCP + FastAPI together?
-------------------------------------------------
FastMCP handles the MCP protocol (tool registration, JSON-RPC, SSE
transport). FastAPI handles standard HTTP concerns (routing, OpenAPI docs,
middleware). We mount the FastMCP ASGI app *inside* the FastAPI app so
both coexist on the same port.

  POST /mcp  ← MCP protocol messages (tool listing, tool calls)
  GET  /docs ← FastAPI's auto-generated API documentation

LEARNING NOTE — The @mcp.tool() decorator
-------------------------------------------
This is all it takes to expose a Python function as an MCP tool:

    @mcp.tool()
    def my_tool(param: int) -> dict:
        \"\"\"This docstring becomes the tool description the LLM reads.\"\"\"
        return {"result": param * 2}

FastMCP automatically:
  - Extracts the function signature to define the tool's input schema.
  - Uses the docstring as the tool description sent to the LLM.
  - Serialises the return value to JSON for the client.

The docstring is critical — the LLM reads it to decide WHEN to call the
tool. Write clear, specific descriptions.

Run:
    make run-mcp
    # or
    PYTHONPATH=. uvicorn src.mcp_server.server:app --host 127.0.0.1 --port 8000 --reload
"""

import logging

from fastapi import FastAPI
from fastmcp import FastMCP

from src.mcp_server.tools.order_tools import get_all_orders, get_orders_by_user
from src.mcp_server.tools.user_tools import find_users_by_role, get_all_users, get_user_by_id
from src.utils.logging import configure_logging

configure_logging()
logger = logging.getLogger(__name__)

# ── MCP Server Setup ──────────────────────────────────────────────────────────
# FastMCP is the library that implements the MCP protocol.
# The string "company-mcp-server" is the server's name — clients see this
# when they list available MCP servers.
mcp = FastMCP("company-mcp-server")

# http_app() returns an ASGI app that speaks the MCP protocol over HTTP/SSE.
# path="/mcp" means all MCP traffic goes to the /mcp endpoint.
mcp_app = mcp.http_app(path="/mcp")

# We wrap it in a standard FastAPI app so we also get /docs, middleware, etc.
# lifespan=mcp_app.lifespan ensures FastMCP's startup/shutdown hooks run.
app = FastAPI(
    title="Company MCP Server",
    description="Exposes company user and order data as MCP tools.",
    version="1.0.0",
    lifespan=mcp_app.lifespan,
    redirect_slashes=False,
)


# ── User Tools ────────────────────────────────────────────────────────────────
# Each function below is an MCP tool. The LLM will read the docstring and
# call the appropriate tool based on the user's question.
#
# LEARNING TIP: Try changing a docstring and restarting — you'll see the
# LLM pick different tools or fail to find the right one. The description
# quality directly affects agent accuracy.


@mcp.tool()
def get_user(user_id: int) -> dict:
    """Get a single user's details by their numeric ID."""
    logger.debug("get_user called", extra={"user_id": user_id})
    return get_user_by_id(user_id)


@mcp.tool()
def list_users() -> list:
    """List every user in the system."""
    logger.debug("list_users called")
    return get_all_users()


@mcp.tool()
def find_user_by_role(role: str) -> list:
    """Find all users that have a specific role (e.g. 'admin', 'engineer', 'manager')."""
    logger.debug("find_user_by_role called", extra={"role": role})
    return find_users_by_role(role)


# ── Order Tools ───────────────────────────────────────────────────────────────


@mcp.tool()
def list_orders() -> list:
    """List all orders, each enriched with the ordering user's name."""
    logger.debug("list_orders called")
    return get_all_orders()


@mcp.tool()
def get_orders_for_user(user_id: int) -> list:
    """Get every order placed by a specific user (identified by their ID)."""
    logger.debug("get_orders_for_user called", extra={"user_id": user_id})
    return get_orders_by_user(user_id)


# ── Mount ─────────────────────────────────────────────────────────────────────
# Mount the FastMCP ASGI app at root so /mcp is reachable.
# FastAPI routes defined above (/docs, etc.) still work alongside it.
app.mount("/", mcp_app)
