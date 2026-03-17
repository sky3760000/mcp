"""
Agent State — src/agent/graph/state.py
=======================================
Defines the shared state object that flows through every node in the
LangGraph graph.

LEARNING NOTE — What is State in LangGraph?
--------------------------------------------
LangGraph is built around the concept of a stateful graph. Every node
(function) in the graph receives the current state, does some work, and
returns a *partial update* to that state. LangGraph merges the update back
into the shared state before calling the next node.

Think of State as the "memory" of one conversation turn:
  - It starts with the user's message.
  - The LLM node adds an AI response (possibly with tool call requests).
  - The tool node adds the tool results.
  - The LLM node reads all of the above and produces the final answer.

LEARNING NOTE — Annotated[list, operator.add]
----------------------------------------------
The `Annotated` type hint tells LangGraph *how* to merge updates.
`operator.add` means "append new messages to the existing list" rather than
replacing it. This is what gives the agent its conversational memory within
a single request: every node can see the full history of messages so far.

Without this, each node update would overwrite the previous messages.
"""

import operator
from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    # The full conversation history for this request.
    # Each node appends to this list rather than replacing it.
    messages: Annotated[list[BaseMessage], operator.add]
