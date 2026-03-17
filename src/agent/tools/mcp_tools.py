"""
MCP Tool Wrappers — src/agent/tools/mcp_tools.py
=================================================
Bridges the gap between LangChain's tool system and the MCP server.

LEARNING NOTE — Two layers of "tools"
---------------------------------------
This project has two tool layers that are easy to confuse:

  Layer 1 — MCP Tools (src/mcp_server/server.py)
    Defined with @mcp.tool(). These run on the MCP server (port 8000)
    and have direct access to the database.

  Layer 2 — LangChain Tools (this file)
    Defined with @tool. These are what the LLM actually "sees" and
    decides to call. Each one is a thin wrapper that:
      1. Receives arguments from the LLM.
      2. Makes an HTTP call to the MCP server.
      3. Returns the result back into the conversation.

Why two layers? Because LangChain and MCP are independent standards.
LangChain needs tools as Python callables with a specific interface.
MCP tools run as a separate service. This file is the adapter between them.

LEARNING NOTE — asyncio.run() inside a sync function
------------------------------------------------------
The MCP client (fastmcp.Client) is async, but LangGraph's tool_node
calls tools synchronously. The solution: wrap the async call in
`asyncio.run()`, which creates a temporary event loop, runs the coroutine
to completion, and returns the result synchronously.

This works here because tool_node runs in a thread pool (FastAPI sync
route → sync LangGraph graph → sync tool call), so there is no existing
event loop to conflict with.

LEARNING NOTE — Why does the docstring matter so much?
-------------------------------------------------------
The LLM never sees the function body — only the name and docstring.
The docstring IS the tool's "API contract" with the model. If it's vague,
the model will guess wrong. If it's specific, the model calls the right
tool with the right arguments every time.

Compare:
  Bad:  "Gets user info."
  Good: "Find all users with a specific role (e.g. 'admin', 'engineer')."
"""

import asyncio
import json

from fastmcp import Client
from langchain_core.tools import tool

from src.config.settings import settings


def _call_mcp(tool_name: str, args: dict):
    """
    Call an MCP tool by name and return its result synchronously.

    Opens a fresh HTTP connection to the MCP server for each call.
    The result is parsed from JSON if possible, otherwise returned as a string.
    """
    async def _inner():
        # Client is a context manager — it handles the MCP handshake
        # (initialize → list_tools → call_tool) automatically.
        async with Client(settings.mcp_url) as client:
            result = await client.call_tool(tool_name, args)
            # MCP tool results are always text content; parse JSON if we can.
            text = result.content[0].text
            try:
                return json.loads(text)
            except (json.JSONDecodeError, TypeError):
                return text

    return asyncio.run(_inner())


# ── User Tools ────────────────────────────────────────────────────────────────
# LEARNING TIP: Each @tool here must mirror a @mcp.tool() in server.py.
# If you add a new MCP tool, add a matching wrapper here and include it
# in ALL_TOOLS so the LLM can use it.


@tool
def get_user(user_id: int) -> dict:
    """Get a single user's details by their numeric ID."""
    return _call_mcp("get_user", {"user_id": user_id})


@tool
def list_users() -> list:
    """List every user in the system."""
    return _call_mcp("list_users", {})


@tool
def find_user_by_role(role: str) -> list:
    """Find all users with a specific role (e.g. 'admin', 'engineer', 'manager')."""
    return _call_mcp("find_user_by_role", {"role": role})


# ── Order Tools ───────────────────────────────────────────────────────────────


@tool
def list_orders() -> list:
    """List all orders, each enriched with the ordering user's name."""
    return _call_mcp("list_orders", {})


@tool
def get_orders_for_user(user_id: int) -> list:
    """Get every order placed by a specific user."""
    return _call_mcp("get_orders_for_user", {"user_id": user_id})


# ── Registry ──────────────────────────────────────────────────────────────────
# ALL_TOOLS is passed to bind_tools() so the LLM knows what it can call.
# TOOLS_MAP is used by tool_node to look up and invoke tools by name.
# Always keep these two in sync when adding new tools.

ALL_TOOLS = [get_user, list_users, find_user_by_role, list_orders, get_orders_for_user]
TOOLS_MAP: dict = {t.name: t for t in ALL_TOOLS}
