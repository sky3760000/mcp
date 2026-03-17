"""
Extractor Agent
Parses the current chunk from disk and normalises values into a flat list of dicts.
"""
import json
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

from .state import PipelineState
from chunker import get_chunker
from config import OLLAMA_MODEL, OLLAMA_BASE_URL, CHUNK_SIZE

_llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0)

SYSTEM = """You are a data extraction assistant. Given column semantics and raw rows,
return ONLY a JSON array of normalised row objects. Keep all original values;
only fix obvious encoding issues (e.g. â€™ → '). No markdown, no commentary."""


def extractor_agent(state: PipelineState) -> PipelineState:
    path = state["file_path"]
    chunk_idx = state.get("current_chunk", 0)
    schema = state.get("schema", {})

    chunker = get_chunker(path, CHUNK_SIZE)
    chunk_df = None
    for i, df in enumerate(chunker.chunks()):
        if i == chunk_idx:
            chunk_df = df
            break

    if chunk_df is None:
        state["raw_chunk"] = []
        state["extracted_chunk"] = []
        return state

    raw_rows = chunk_df.where(chunk_df.notna(), None).to_dict(orient="records")
    state["raw_chunk"] = raw_rows

    # For large chunks, skip LLM normalisation and return as-is
    # (LLM is only invoked when schema has complex mappings)
    complex = any(
        s.get("semantics", "").lower() in ("nested", "merged", "ambiguous")
        for s in schema.values()
    )

    if complex and len(raw_rows) <= 200:
        prompt = (
            f"Schema: {json.dumps(schema)}\n"
            f"Rows (first 10 shown): {json.dumps(raw_rows[:10], default=str)}"
        )
        resp = _llm.invoke([SystemMessage(content=SYSTEM), HumanMessage(content=prompt)])
        try:
            extracted = json.loads(resp.content.strip())
        except json.JSONDecodeError:
            extracted = raw_rows
    else:
        extracted = raw_rows

    state["extracted_chunk"] = extracted
    return state
