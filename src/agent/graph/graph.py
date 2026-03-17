"""
LangGraph Graph — src/agent/graph/graph.py
==========================================
Assembles the two nodes (llm, tools) into a runnable agentic graph.

LEARNING NOTE — What is LangGraph?
------------------------------------
LangGraph is a framework for building stateful, multi-step AI agents as
directed graphs. Each node is a processing step; edges define the flow.

Think of it like a flowchart for your AI:

  [START] → [llm_node] → should I call a tool?
                              ├── yes → [tool_node] → back to [llm_node]
                              └── no  → [END]

This "ReAct" pattern (Reason + Act) is the standard agentic loop:
  1. The LLM reasons about what information it needs.
  2. It acts by calling a tool.
  3. It reasons again with the new information.
  4. It repeats until it can answer confidently.

LEARNING NOTE — Conditional edges
-----------------------------------
`add_conditional_edges` is how we implement "if/else" routing in a graph.
The second argument is a function (_should_continue) that inspects the
current state and returns the name of the next node to visit.

  _should_continue returns "tools"  → go to tool_node
  _should_continue returns END      → stop, return state to caller

LEARNING NOTE — Why compile the graph at module level?
---------------------------------------------------------
`builder.compile()` validates the graph (checks for missing nodes, dangling
edges, etc.) and converts it into an optimised runnable object. Doing this
once at import time means the first request isn't penalised by setup cost.
"""

from langchain_core.messages import AIMessage
from langgraph.graph import END, StateGraph

from src.agent.graph.nodes import llm_node, tool_node
from src.agent.graph.state import AgentState


def _should_continue(state: AgentState) -> str:
    """
    Routing function — decides what happens after the LLM responds.

    If the LLM's response contains tool_calls, the agent needs more
    information before it can answer → route to tool_node.

    If there are no tool_calls, the LLM has produced a final answer → END.
    """
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and last.tool_calls:
        return "tools"
    return END


def build_graph():
    """Build and compile the LangGraph agent graph."""
    builder = StateGraph(AgentState)

    # Register nodes — each is a Python function defined in nodes.py.
    builder.add_node("llm", llm_node)
    builder.add_node("tools", tool_node)

    # The graph always starts at the llm node.
    builder.set_entry_point("llm")

    # After the LLM responds, route conditionally based on tool calls.
    builder.add_conditional_edges(
        "llm",
        _should_continue,
        {"tools": "tools", END: END},
    )

    # After tools run, always go back to the LLM to process the results.
    builder.add_edge("tools", "llm")

    return builder.compile()


# Module-level singleton — compiled once at import time.
# Import this in routes: `from src.agent.graph.graph import graph`
graph = build_graph()
