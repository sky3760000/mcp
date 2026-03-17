"""
Template Agent
Maps cleaned chunk data to the best matching output template.
If confidence < 0.7, suggests a new template for human approval.
"""
import json
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

from .state import PipelineState
import database.templates as db_templates
from config import OLLAMA_MODEL, OLLAMA_BASE_URL

_llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0)

SYSTEM = """You are a data mapping expert. Given a list of available output templates (with schemas)
and the input columns with their semantics, choose the best template.
Respond ONLY with JSON:
{"template_name": "...", "confidence": 0.0-1.0, "column_mapping": {"input_col": "template_col", ...}}
If no template fits, set template_name to null."""


def _map_row(row: dict, col_map: dict) -> dict:
    return {dst: row.get(src) for src, dst in col_map.items()}


def template_agent(state: PipelineState) -> PipelineState:
    rows: list[dict] = state.get("validated_chunk", [])
    schema: dict = state.get("schema", {})
    job_id: str = state.get("job_id", "")

    templates = db_templates.get_approved_templates()
    if not templates or not rows:
        state["output_rows"] = state.get("output_rows", []) + rows
        return state

    # Already picked a template in a previous chunk
    chosen_template = state.get("output_template")
    if chosen_template:
        tmpl = db_templates.get_template(chosen_template)
        if tmpl:
            col_map = _build_col_map(list(rows[0].keys()), tmpl["schema"])
            state["output_rows"] = state.get("output_rows", []) + [
                _map_row(r, col_map) for r in rows
            ]
            return state

    # Ask LLM to pick best template
    tmpl_summary = [{"name": t["name"], "columns": list(t["schema"].keys())} for t in templates]
    input_cols = {c: m.get("semantics", c) for c, m in schema.items()}
    prompt = (
        f"Available templates: {json.dumps(tmpl_summary)}\n"
        f"Input columns: {json.dumps(input_cols)}"
    )
    resp = _llm.invoke([SystemMessage(content=SYSTEM), HumanMessage(content=prompt)])

    try:
        decision = json.loads(resp.content.strip())
    except json.JSONDecodeError:
        decision = {"template_name": None, "confidence": 0.0, "column_mapping": {}}

    tmpl_name = decision.get("template_name")
    confidence = float(decision.get("confidence", 0.0))
    col_map: dict = decision.get("column_mapping", {})

    if tmpl_name and confidence >= 0.7:
        state["output_template"] = tmpl_name
        mapped = [_map_row(r, col_map) for r in rows]
        state["output_rows"] = state.get("output_rows", []) + mapped
    else:
        # Suggest a new template
        inferred = {col: {"type": meta.get("type", "string"), "required": False}
                    for col, meta in schema.items()}
        db_templates.suggest_template(f"auto_{job_id[:8]}", inferred)
        # Pass through data unmapped
        state["output_rows"] = state.get("output_rows", []) + rows

    return state


def _build_col_map(input_cols: list[str], tmpl_schema: dict) -> dict:
    col_map: dict[str, str] = {}
    for ic in input_cols:
        for tc in tmpl_schema:
            if ic.lower().replace(" ", "_") == tc.lower().replace(" ", "_"):
                col_map[ic] = tc
                break
    return col_map
