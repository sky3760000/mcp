from fastapi import FastAPI
from pydantic import BaseModel
from typing import TypedDict
from langgraph.graph import StateGraph, END

import requests
import json

app = FastAPI()

MCP_URL = "http://127.0.0.1:8000/mcp"


# -------------------------
# STATE
# -------------------------
class AgentState(TypedDict):
    a: int
    b: int
    result: str


# -------------------------
# MCP LIFECYCLE FUNCTION
# -------------------------
def call_mcp_add(a, b):

    headers = {
        "accept": "application/json, text/event-stream",
        "content-type": "application/json"
    }

    # 1️⃣ initialize
    init_payload = {
        "jsonrpc": "2.0",
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "langgraph-test",
                "version": "1.0"
            }
        },
        "id": 1
    }

    init_response = requests.post(MCP_URL, headers=headers, json=init_payload)

    session_id = init_response.headers.get("mcp-session-id")

    headers["Mcp-Session-Id"] = session_id

    # 2️⃣ send initialized notification
    requests.post(
        MCP_URL,
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "method": "notifications/initialized"
        }
    )

    # 3️⃣ call tool
    tool_payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "add",
            "arguments": {
                "a": a,
                "b": b
            }
        },
        "id": 2
    }

    response = requests.post(MCP_URL, headers=headers, json=tool_payload)

    # parse SSE response
    lines = response.text.split("\n")
    data_line = next((l for l in lines if l.startswith("data: ")), None)

    if data_line:
        json_data = data_line[6:]
        result = json.loads(json_data)

        return result["result"]["structuredContent"]["result"]

    return "Error parsing response"


# -------------------------
# GRAPH NODE
# -------------------------
def mcp_test_node(state):

    a = state["a"]
    b = state["b"]

    result = call_mcp_add(a, b)

    return {"result": str(result)}


# -------------------------
# LANGGRAPH
# -------------------------
builder = StateGraph(AgentState)

builder.add_node("mcp_test", mcp_test_node)

builder.set_entry_point("mcp_test")

builder.add_edge("mcp_test", END)

graph = builder.compile()


# -------------------------
# API
# -------------------------
class Query(BaseModel):
    a: int
    b: int


@app.post("/test-mcp")
def test_mcp(query: Query):

    result = graph.invoke({
        "a": query.a,
        "b": query.b
    })

    return result