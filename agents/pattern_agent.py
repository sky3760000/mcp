"""
Pattern Agent
Finds issues NOT covered by existing rules, creates suggestion tickets.
If an approved pattern already covers the value (similarity > threshold), applies silently.
"""
import re
import json
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

from .state import PipelineState
import database.tickets as db_tickets
import rag.patterns_collection as rag_patterns
from config import OLLAMA_MODEL, OLLAMA_BASE_URL, PATTERN_AUTO_APPLY_THRESHOLD

_llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0)

SYSTEM = """You are a data quality analyst. Given a raw cell value and its column context,
suggest a clean transformed value and describe the pattern concisely.
Respond ONLY with JSON:
{"suggested_value": "...", "pattern_description": "...", "confidence": 0.0-1.0}
confidence = how certain you are this is the right fix."""


def _try_eval_transform(expr: str, raw: str) -> str | None:
    try:
        return str(eval(expr, {"v": raw, "re": re}))
    except Exception:
        return None


def pattern_agent(state: PipelineState) -> PipelineState:
    issues: list[dict] = state.get("issues", [])
    validated_rows: list[dict] = state.get("validated_chunk", [])
    job_id: str = state.get("job_id", "")
    schema: dict = state.get("schema", {})
    new_tickets: list[str] = []

    # Only process flagged issues with no rule match
    flagged = [i for i in issues if not i.get("rule_matched") and i.get("strategy") == "flag"]

    # Deduplicate by raw_value to avoid creating duplicate tickets
    seen_raw: set[str] = set()

    for issue in flagged:
        raw_val = issue.get("raw_value", "")
        col = issue.get("col", "")
        row_idx = issue.get("row_idx", 0)

        if raw_val in seen_raw:
            continue
        seen_raw.add(raw_val)

        # Step 1: check if approved pattern already covers this value
        hits = rag_patterns.search(raw_val, top_k=1)
        if hits and hits[0]["similarity"] >= PATTERN_AUTO_APPLY_THRESHOLD:
            hit = hits[0]
            expr = hit.get("transform_expr", "")
            if expr:
                fixed = _try_eval_transform(expr, raw_val)
                if fixed and row_idx < len(validated_rows):
                    validated_rows[row_idx][col] = fixed
            continue  # applied silently, no ticket

        # Step 2: ask LLM to suggest a fix
        col_meta = schema.get(col, {})
        prompt = (
            f"Column: {col} (type: {col_meta.get('type','string')}, "
            f"semantics: {col_meta.get('semantics','')})\n"
            f"Raw value: {json.dumps(raw_val)}\n"
            f"Issue: {issue.get('issue_type','')}"
        )
        resp = _llm.invoke([SystemMessage(content=SYSTEM), HumanMessage(content=prompt)])

        try:
            suggestion = json.loads(resp.content.strip())
        except json.JSONDecodeError:
            continue

        suggested = suggestion.get("suggested_value", "")
        pattern_desc = suggestion.get("pattern_description", "")
        confidence = float(suggestion.get("confidence", 0.5))

        if not suggested:
            continue

        # If LLM is very confident, apply directly and still create a ticket
        if confidence >= PATTERN_AUTO_APPLY_THRESHOLD and row_idx < len(validated_rows):
            validated_rows[row_idx][col] = suggested

        # Always create ticket for human review
        tid = db_tickets.create_ticket(
            job_id=job_id,
            raw_value=raw_val,
            suggested_value=suggested,
            pattern_description=pattern_desc,
            confidence=confidence,
        )
        new_tickets.append(tid)

    state["validated_chunk"] = validated_rows
    state["tickets_created"] = state.get("tickets_created", []) + new_tickets
    return state
