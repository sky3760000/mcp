from fastapi import FastAPI
from pydantic import BaseModel
from langchain_community.chat_models import ChatOllama
from langgraph.graph import StateGraph, END
from typing import TypedDict

app = FastAPI()

# Load Ollama model
llm = ChatOllama(model="phi3:mini")


# -------------------------
# LangGraph State
# -------------------------
class AgentState(TypedDict):
    question: str
    response: str


# -------------------------
# LangGraph Node
# -------------------------
def llm_node(state):

    prompt = f"""
You are a helpful database assistant.

User Question:
{state['question']}

Answer clearly.
"""

    result = llm.invoke(prompt)

    return {"response": result.content}


# -------------------------
# Build LangGraph
# -------------------------
builder = StateGraph(AgentState)

builder.add_node("llm_node", llm_node)

builder.set_entry_point("llm_node")

builder.add_edge("llm_node", END)

graph = builder.compile()


# -------------------------
# Request Schema
# -------------------------
class Query(BaseModel):
    question: str


# -------------------------
# API Endpoint
# -------------------------
@app.post("/ask")
def ask_agent(query: Query):

    result = graph.invoke({
        "question": query.question
    })

    return {
        "question": query.question,
        "answer": result["response"]
    }