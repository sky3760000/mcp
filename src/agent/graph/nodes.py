"""
Graph Nodes — src/agent/graph/nodes.py
=======================================
The two core processing units of the LangGraph agent.

LEARNING NOTE — What is a Node?
---------------------------------
In LangGraph, a "node" is simply a Python function that:
  - Receives the current AgentState.
  - Does some work (call an LLM, execute tools, etc.).
  - Returns a dict with partial state updates.

LangGraph merges the returned dict back into the state before
routing to the next node. This is the entire execution model.

LEARNING NOTE — The agentic loop
----------------------------------
The agent doesn't call tools directly. Instead it follows a loop:

  1. llm_node  → LLM reads the conversation and decides what to do.
                 If it needs data, it emits a "tool call" (not an answer).
  2. tool_node → Executes the requested tool(s), appends results.
  3. llm_node  → LLM reads the tool results and either:
                   a) Calls more tools  → loop continues.
                   b) Has enough info   → produces a final answer.

This loop is what makes the system "agentic" — the model autonomously
decides how many steps are needed to answer a question.

LEARNING NOTE — bind_tools()
------------------------------
`.bind_tools(ALL_TOOLS)` tells the LLM what tools are available.
Under the hood, LangChain serialises each tool's name and docstring
into the prompt / function-calling API that Ollama understands.
The LLM then returns structured JSON when it wants to call a tool,
rather than free text.
"""

import json
import logging

from langchain_core.messages import AIMessage, ToolMessage
from langchain_ollama import ChatOllama

from src.agent.graph.state import AgentState
from src.agent.tools.mcp_tools import ALL_TOOLS, TOOLS_MAP
from src.config.settings import settings

logger = logging.getLogger(__name__)

# Initialise the LLM once at module load time (not per request).
# bind_tools() injects the tool schemas so the model knows it can call them.
_llm = ChatOllama(
    model=settings.ollama_model,
    temperature=settings.ollama_temperature,
).bind_tools(ALL_TOOLS)


def llm_node(state: AgentState) -> dict:
    """
    Send the full conversation history to the LLM and get a response.

    The LLM either:
      - Returns a plain text answer  → graph routes to END.
      - Returns tool_calls           → graph routes to tool_node.
    """
    logger.debug("llm_node invoked with %d messages", len(state["messages"]))
    response = _llm.invoke(state["messages"])
    # Return a partial state update — LangGraph appends this to the messages list.
    return {"messages": [response]}


def tool_node(state: AgentState) -> dict:
    """
    Execute every tool call the LLM requested in the previous step.

    The LLM's last message may contain one or more tool_calls. We run
    each one, wrap the output in a ToolMessage, and return them all.
    LangGraph appends these to the state so the LLM can read the results
    on the next iteration.

    LEARNING NOTE — ToolMessage
    ----------------------------
    A ToolMessage pairs a tool result with its tool_call_id. This id links
    the result back to the specific tool call the LLM made, which is
    essential for models that support parallel tool calling (calling
    multiple tools in one response).
    """
    last: AIMessage = state["messages"][-1]
    results = []

    for call in last.tool_calls:
        logger.debug("Calling tool %s with args %s", call["name"], call["args"])
        try:
            output = TOOLS_MAP[call["name"]].invoke(call["args"])
        except Exception as exc:
            # Return the error as the tool result — the LLM will see it
            # and can decide how to handle it (retry, explain to user, etc.)
            logger.exception("Tool %s failed", call["name"])
            output = {"error": str(exc)}

        results.append(
            ToolMessage(
                content=json.dumps(output),
                tool_call_id=call["id"],
            )
        )

    return {"messages": results}
