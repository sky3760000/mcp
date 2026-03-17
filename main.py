from fastapi import FastAPI
from pydantic import BaseModel
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
# from langchain_community.chat_models import ChatOllama
from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, SystemMessage
from fastmcp import Client
import asyncio
import json

app = FastAPI()

MCP_URL = "http://127.0.0.1:8000/mcp"


# -------------------------
# MCP CALLER
# -------------------------
async def call_mcp_tool(tool_name: str, args: dict):
    async with Client(MCP_URL) as client:
        result = await client.call_tool(tool_name, args)
        # return result
        text = result.content[0].text
        try:
            return json.loads(text)   # ✅ converts "42" → 42, "{...}" → dict
        except (json.JSONDecodeError, TypeError):
            return text  

def run_mcp_tool(tool_name: str, args: dict):
    return asyncio.run(call_mcp_tool(tool_name, args))


# -------------------------
# MCP TEST ROUTES (no LLM, direct MCP call)
# -------------------------
@app.get("/test-mcp/add")
def test_add(a: int, b: int):
    result = run_mcp_tool("add", {"a": a, "b": b})
    return {"tool": "add", "result": result}

@app.get("/test-mcp/multiply")
def test_multiply(a: int, b: int):
    result = run_mcp_tool("multiply", {"a": a, "b": b})
    return {"tool": "multiply", "result": result}

@app.get("/test-mcp/user")
def test_user(user_id: int):
    result = run_mcp_tool("get_user_info", {"user_id": user_id})
    return {"tool": "get_user_info", "result": result}


# -------------------------
# LANGCHAIN TOOLS
# -------------------------
@tool
def lc_add(a: int, b: int) -> int:
    """Add two numbers together"""
    return run_mcp_tool("add", {"a": a, "b": b})

@tool
def lc_multiply(a: int, b: int) -> int:
    """Multiply two numbers together"""
    return run_mcp_tool("multiply", {"a": a, "b": b})

@tool
def lc_get_user_info(user_id: int) -> dict:
    """Get user details by ID"""
    return run_mcp_tool("get_user_info", {"user_id": user_id})

lc_tools = [lc_add, lc_multiply, lc_get_user_info]
tools_map = {t.name: t for t in lc_tools}


# -------------------------
# LANGGRAPH
# -------------------------
class AgentState(TypedDict):
    messages: Annotated[list, lambda x, y: x + y]

# ✅ llama3.1 supports tool calling + bind_tools required
llm = ChatOllama(model="llama3.1", temperature=0).bind_tools(lc_tools)



def llm_node(state: AgentState):
    response = llm.invoke(state["messages"])
    return {"messages": [response]}

def tool_node(state: AgentState):
    last_message = state["messages"][-1]
    results = []
    for tool_call in last_message.tool_calls:
        output = tools_map[tool_call["name"]].invoke(tool_call["args"])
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
# AGENT ROUTE
# -------------------------
class AgentQuery(BaseModel):
    prompt: str

@app.post("/agent")
def run_agent(query: AgentQuery):
    result = graph.invoke({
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
# ```

# ---

# ## Debugging Order
# ```
# 1. hit /test-mcp/add?a=5&b=3     ← confirms MCP server is reachable
# 2. hit /test-mcp/user?user_id=1   ← confirms tool args work
# 3. hit /agent with a prompt        ← if 1&2 pass but agent fails, it's an LLM issue