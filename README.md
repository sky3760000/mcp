# Company AI Agent — MCP + LangGraph + Ollama

> A hands-on learning project exploring **Agentic AI** and the **Model Context Protocol (MCP)**.
> Built with curiosity and a lot of coffee. ☕

An AI agent that answers natural-language questions about company data (users and orders)
by calling live tools via MCP — no hallucination, real data every time.

---

## What You Will Learn

Working through this project will give you a solid understanding of:

| Concept | Where to look |
| ------- | ------------- |
| **What MCP is and why it exists** | `src/mcp_server/server.py` |
| **How to expose a Python function as an MCP tool** | `src/mcp_server/server.py` |
| **How LangGraph state works** | `src/agent/graph/state.py` |
| **The agentic ReAct loop (Reason + Act)** | `src/agent/graph/graph.py` |
| **How nodes receive and update state** | `src/agent/graph/nodes.py` |
| **Bridging LangChain tools ↔ MCP tools** | `src/agent/tools/mcp_tools.py` |
| **Centralised config with Pydantic-Settings** | `src/config/settings.py` |
| **Safe database access with context managers** | `src/database/connection.py` |

Every file in `src/` contains detailed `LEARNING NOTE` comments explaining the
*why* behind each decision — read them alongside the code.

---

## How It Works

```
┌─────────────────────────────────────────────────────────────┐
│                     Browser / curl                          │
│          POST /agent  {"prompt": "who is the admin?"}       │
└────────────────────────┬────────────────────────────────────┘
                         │
               ┌─────────▼─────────┐
               │  Agent Server      │  :9000
               │  FastAPI           │
               │  LangGraph graph   │
               │  ┌──────────────┐  │
               │  │  LLM (Ollama)│  │   ← decides which tool to call
               │  └──────┬───────┘  │
               │         │ tool call│
               └─────────┼──────────┘
                         │  HTTP/MCP
               ┌─────────▼─────────┐
               │  MCP Tool Server   │  :8000
               │  FastMCP + FastAPI │   ← exposes tools over MCP protocol
               │  get_user          │
               │  list_users        │
               │  find_user_by_role │
               │  list_orders       │
               │  get_orders_for_user│
               └─────────┬──────────┘
                         │  SQL
               ┌─────────▼─────────┐
               │  SQLite Database   │
               │  company.db        │
               │  users + orders    │
               └────────────────────┘
```

### The Agentic Loop (simplified)

```
User asks: "Who is the admin?"
  → LLM thinks: "I need to search by role."
  → LLM calls: find_user_by_role(role="admin")
  → MCP server queries the database → returns Dishrin
  → LLM reads the result → answers: "The admin is Dishrin."
```

The LLM never guesses. It always fetches real data via tools.

---

## Project Structure

```
.
├── src/
│   ├── config/
│   │   └── settings.py          # Pydantic-settings — reads .env, typed config
│   ├── database/
│   │   ├── connection.py        # SQLite context manager (auto commit/rollback)
│   │   └── models.py            # Dataclass models (User, Order)
│   ├── mcp_server/
│   │   ├── server.py            # ★ FastMCP tool server — start here to learn MCP
│   │   └── tools/
│   │       ├── user_tools.py    # DB queries for users
│   │       └── order_tools.py   # DB queries for orders
│   └── agent/
│       ├── graph/
│       │   ├── state.py         # ★ AgentState — shared memory between nodes
│       │   ├── nodes.py         # ★ llm_node + tool_node — the agentic loop
│       │   └── graph.py         # ★ Graph wiring — conditional edges, routing
│       ├── tools/
│       │   └── mcp_tools.py     # ★ LangChain wrappers that call MCP tools
│       └── api/
│           ├── app.py           # FastAPI agent server + UI at /
│           ├── middleware.py    # Request logging middleware
│           └── routes/
│               ├── health.py    # GET  /health
│               └── agent.py     # POST /agent
├── scripts/
│   └── setup_db.py              # Seeds the SQLite database
├── tests/
│   ├── test_database.py         # Unit tests (in-memory SQLite)
│   └── test_agent_api.py        # API tests (mocked graph)
├── .env.example                 # Copy to .env and customise
├── .gitignore
├── Makefile                     # All developer commands
├── pyproject.toml
└── requirements.txt
```

> Files marked ★ are the most important ones to read if you are learning MCP / LangGraph.

---

## Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com) installed and running locally
- `llama3.1` model pulled — this model supports tool/function calling, which is
  required for the agent to invoke MCP tools

```bash
ollama pull llama3.1
```

---

## Quick Start

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd mcp

# 2. Copy and review environment config
cp .env.example .env

# 3. Create virtualenv, install dependencies, seed the database
make setup

# 4. Terminal A — start the MCP tool server (port 8000)
make run-mcp

# 5. Terminal B — start the AI agent + UI (port 9000)
make run-agent

# 6. Open the chat UI
open http://localhost:9000
```

---

## Usage

### Web UI

Navigate to `http://localhost:9000` for the built-in chat interface.
Click any quick-prompt chip or type your own question.

### API

```bash
# Ask who the admin is
curl -s -X POST http://localhost:9000/agent \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Who is the admin? I need to contact them."}' | jq .

# List all orders
curl -s -X POST http://localhost:9000/agent \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Show me all orders and who placed them."}' | jq .

# Health check
curl http://localhost:9000/health
```

---

## Configuration

All settings are controlled via environment variables (see `.env.example`):

| Variable             | Default        | Description               |
| -------------------- | -------------- | ------------------------- |
| `DATABASE_URL`       | `./company.db` | Path to SQLite database   |
| `MCP_HOST`           | `127.0.0.1`    | MCP server host           |
| `MCP_PORT`           | `8000`         | MCP server port           |
| `AGENT_HOST`         | `0.0.0.0`      | Agent server host         |
| `AGENT_PORT`         | `9000`         | Agent server port         |
| `OLLAMA_MODEL`       | `llama3.1`     | Ollama model name         |
| `OLLAMA_TEMPERATURE` | `0.0`          | LLM temperature           |
| `LOG_LEVEL`          | `INFO`         | Logging level             |

---

## MCP Tools Reference

| Tool                  | Description                             |
| --------------------- | --------------------------------------- |
| `get_user`            | Get a user by ID                        |
| `list_users`          | List all users                          |
| `find_user_by_role`   | Find users by role (admin, engineer, …) |
| `list_orders`         | List all orders with user names         |
| `get_orders_for_user` | Get orders for a specific user          |

---

## Development

```bash
make lint    # ruff linter
make test    # pytest — no live servers needed, uses mocks
```

---

## Extending the Project

Want to add a new capability? Here is the checklist:

1. **Add a query function** in `src/mcp_server/tools/` (e.g. `department_tools.py`).
2. **Register an MCP tool** in `src/mcp_server/server.py` using `@mcp.tool()`.
3. **Add a LangChain wrapper** in `src/agent/tools/mcp_tools.py` using `@tool`.
4. **Add it to `ALL_TOOLS`** in `mcp_tools.py` so the LLM can see it.
5. **Write a test** in `tests/`.

That's it. The agent picks up new tools automatically on restart.

---

## Authors

This project was created as a **fun learning exercise** to explore Agentic AI
and the Model Context Protocol (MCP). We built it to understand how modern AI
agents reason, call tools, and integrate with real data sources — by actually
doing it, not just reading about it.

| Name              | Email                                               |
| ----------------- | --------------------------------------------------- |
| **Dishrin Thapa** | [dishrint@gmail.com](mailto:dishrint@gmail.com)     |
| **Akash Pandey**  | [sky3760000@gmail.com](mailto:sky3760000@gmail.com) |

Feel free to reach out with questions, suggestions, or just to say hello. 👋

---

*Made with curiosity and a genuine love for building things.*
