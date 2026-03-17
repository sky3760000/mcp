
from langchain_community.chat_models import ChatOllama
from langgraph.graph import StateGraph, END
from typing import TypedDict

llm = ChatOllama(model="phi3:mini")

class AgentState(TypedDict):
    question: str
    response: str

def llm_node(state):
    prompt = f"""
You are a database assistant.

User question:
{state['question']}

Respond in a helpful way.
"""

    res = llm.invoke(prompt)

    return {"response": res.content}

builder = StateGraph(AgentState)
builder.add_node("llm_node", llm_node)
builder.set_entry_point("llm_node")
builder.add_edge("llm_node", END)

graph = builder.compile()

while True:
    q = input("Ask: ")
    result = graph.invoke({"question": q})
    print(result["response"])
