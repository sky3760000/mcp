from fastapi import FastAPI
from pydantic import BaseModel
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, SystemMessage
from fastmcp import Client
from contextlib import asynccontextmanager
import json

MCP_URL = "http://127.0.0.1:8000/mcp"

# -------------------------
# GLOBAL MCP CLIENT
# -------------------------
mcp_client: Client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global mcp_client
    async with Client(MCP_URL) as client:
        mcp_client = client
        yield


app = FastAPI(lifespan=lifespan)


# -------------------------
# MCP CALLER — pure async, no asyncio.run()
# -------------------------
async def call_mcp_tool(tool_name: str, args: dict):
    return await mcp_client.call_tool(tool_name, args)


# -------------------------
# MCP TEST ROUTES — async
# -------------------------
@app.get("/test-mcp/add")
async def test_add(a: int, b: int):
    result = await call_mcp_tool("add", {"a": a, "b": b})
    return {"tool": "add", "result": result}

@app.get("/test-mcp/multiply")
async def test_multiply(a: int, b: int):
    result = await call_mcp_tool("multiply", {"a": a, "b": b})
    return {"tool": "multiply", "result": result}

@app.get("/test-mcp/user")
async def test_user(user_id: int):
    result = await call_mcp_tool("get_user_info", {"user_id": user_id})
    return {"tool": "get_user_info", "result": result}


# -------------------------
# LANGCHAIN TOOLS — all async
# -------------------------
@tool
async def lc_add(a: int, b: int) -> int:
    """Add two numbers together"""
    return await call_mcp_tool("add", {"a": a, "b": b})

@tool
async def lc_multiply(a: int, b: int) -> int:
    """Multiply two numbers together"""
    return await call_mcp_tool("multiply", {"a": a, "b": b})

@tool
async def lc_get_user_info(user_id: int) -> dict:
    """Get user details by ID"""
    return await call_mcp_tool("get_user_info", {"user_id": user_id})

lc_tools = [lc_add, lc_multiply, lc_get_user_info]
tools_map = {t.name: t for t in lc_tools}


# -------------------------
# LANGGRAPH — all async
# -------------------------
class AgentState(TypedDict):
    messages: Annotated[list, lambda x, y: x + y]

llm = ChatOllama(model="llama3.1", temperature=0).bind_tools(lc_tools)


async def llm_node(state: AgentState):
    response = await llm.ainvoke(state["messages"])   # ✅ ainvoke
    return {"messages": [response]}

async def tool_node(state: AgentState):
    last_message = state["messages"][-1]
    results = []
    for tool_call in last_message.tool_calls:
        output = await tools_map[tool_call["name"]].ainvoke(tool_call["args"])  # ✅ ainvoke
        results.append(
            ToolMessage(
                content=json.dumps(output),
                tool_call_id=tool_call["id"]
            )
        )
    return {"messages": results}

def should_continue(state: AgentState):
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return END

builder = StateGraph(AgentState)
builder.add_node("llm", llm_node)
builder.add_node("tools", tool_node)
builder.set_entry_point("llm")
builder.add_conditional_edges("llm", should_continue, {"tools": "tools", END: END})
builder.add_edge("tools", "llm")

graph = builder.compile()


# -------------------------
# AGENT ROUTE — async
# -------------------------
class AgentQuery(BaseModel):
    prompt: str

@app.post("/agent")
async def run_agent(query: AgentQuery):
    result = await graph.ainvoke({        # ✅ ainvoke
        "messages": [
            SystemMessage(content="You MUST use the available tools to answer. Never answer from memory."),
            HumanMessage(content=query.prompt)
        ]
    })

    final = next(
        (m.content for m in reversed(result["messages"]) if isinstance(m, AIMessage) and m.content),
        "No response"
    )

    return {"response": final}

# run with: uvicorn agent_server:app --port 9000