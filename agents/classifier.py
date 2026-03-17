"""
Classifier Agent
Detects file type, infers column semantics using llama3.1, runs once per file.
"""
import json
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

from .state import PipelineState
from chunker import get_chunker
from config import OLLAMA_MODEL, OLLAMA_BASE_URL, CHUNK_SIZE

_llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0)

SYSTEM = """You are a data schema analyst. Given column names and sample rows from a tabular file,
infer the semantic meaning of each column and its likely data type.
Respond ONLY with a valid JSON object: {"col_name": {"type": "string|integer|float|date|email|phone|boolean", "semantics": "short description"}, ...}
No markdown, no explanation."""


def classifier_agent(state: PipelineState) -> PipelineState:
    if state.get("classification_done"):
        return state   # Already classified — skip for subsequent chunks

    path = state["file_path"]
    chunker = get_chunker(path, CHUNK_SIZE)
    meta = chunker.metadata()

    columns = meta.get("columns", [])
    sample = meta.get("sample", [])
    estimated_rows = meta.get("estimated_rows") or 0
    total_chunks_est = chunker.total_chunks() or 1

    # Ask LLM to infer column semantics
    prompt = (
        f"Columns: {json.dumps(columns)}\n"
        f"Sample rows (first 3):\n{json.dumps(sample, default=str, indent=2)}"
    )
    resp = _llm.invoke([SystemMessage(content=SYSTEM), HumanMessage(content=prompt)])

    try:
        schema = json.loads(resp.content.strip())
    except json.JSONDecodeError:
        # Fallback: basic schema from column names
        schema = {c: {"type": "string", "semantics": c} for c in columns}

    import os
    ext = os.path.splitext(path)[1].lower().lstrip(".")

    state["file_type"] = ext
    state["schema"] = schema
    state["total_chunks"] = total_chunks_est
    state["current_chunk"] = 0
    state["classification_done"] = True
    state.setdefault("output_rows", [])
    state.setdefault("tickets_created", [])
    state.setdefault("errors", [])
    return state
