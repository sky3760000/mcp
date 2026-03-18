"""
Validator Agent — Intelligence-driven.
Checks each cell for missing values, type errors, and format issues.
Applies rules using plain-English descriptions via LLM — no eval/formulas.
"""
import json
import pandas as pd
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

from .state import PipelineState
import database.rules as db_rules
import rag.rules_collection as rag_rules
from config import OLLAMA_MODEL, OLLAMA_BASE_URL, RAG_SIMILARITY_THRESHOLD

_llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0)

_APPLY_SYSTEM = """You are a data cleaning expert. You will be given:
- A column name
- A raw cell value that has an issue
- A rule description explaining how to fix this type of issue

Apply the rule intelligently and return the corrected value.
Handle typos, format variations, and edge cases as described.

Respond ONLY with a JSON object in this exact format:
{"fixed_value": "<corrected value>", "action": "fixed|skip_row|flag"}

Use action "fixed" when you can correct the value.
Use action "skip_row" when the rule says to skip rows missing mandatory identifiers.
Use action "flag" when the value cannot be corrected and needs human review.
Do NOT include any explanation outside the JSON."""


def _apply_rule_with_llm(raw_value: any, rule: dict, col: str) -> tuple[any, str]:
    """Ask the LLM to apply a plain-English rule. Returns (fixed_value, action)."""
    description = rule.get("description", "")
    example_raw = rule.get("example_raw", "")
    example_fixed = rule.get("example_fixed", "")

    example_hint = ""
    if example_raw and example_fixed:
        example_hint = f"\nExample: '{example_raw}' → '{example_fixed}'"

    prompt = (
        f"Column: {col}\n"
        f"Raw value: {repr(str(raw_value))}\n"
        f"Rule: {description}{example_hint}"
    )

    try:
        resp = _llm.invoke([
            SystemMessage(content=_APPLY_SYSTEM),
            HumanMessage(content=prompt),
        ])
        result = json.loads(resp.content.strip())
        action = result.get("action", "fixed")
        fixed = result.get("fixed_value", raw_value)

        if action == "skip_row":
            return "__SKIP__", "skip_row"
        if action == "flag":
            return "__FLAG__", "flag"
        return fixed, "llm_applied"
    except Exception:
        # If LLM fails, fall back to returning the raw value flagged
        return raw_value, "llm_error"


def _quick_classify(value, col: str) -> dict | None:
    """Fast heuristic to detect obvious issues without LLM. Returns issue dict or None."""
    if value is None or str(value).strip() == "" or str(value).lower() in ("nan", "none", "null", "n/a", "-", ""):
        return {"issue_type": "missing", "reason": "empty or null value"}
    return None


def validator_agent(state: PipelineState) -> PipelineState:
    rows: list[dict] = state.get("extracted_chunk", [])
    schema: dict = state.get("schema", {})
    issues: list[dict] = []
    validated_rows: list[dict] = []

    for row_idx, row in enumerate(rows):
        new_row = dict(row)
        skip = False

        for col in schema:
            if col not in row:
                continue
            raw_val = row[col]

            # Step 1: quick heuristic check (missing / null)
            issue = _quick_classify(raw_val, col)

            # Step 2: if no quick issue, check type from schema
            if issue is None:
                col_meta = schema.get(col, {})
                col_type = col_meta.get("type", "string")

                if col_type in ("integer", "float"):
                    try:
                        float(str(raw_val).replace(",", "").replace("$", "").strip())
                    except ValueError:
                        issue = {"issue_type": "type_error", "reason": f"expected numeric, got '{raw_val}'"}

                elif col_type == "date":
                    try:
                        pd.to_datetime(str(raw_val))
                    except Exception:
                        issue = {"issue_type": "format_error", "reason": f"unrecognised date '{raw_val}'"}

                elif col_type == "email" and "@" not in str(raw_val):
                    issue = {"issue_type": "format_error", "reason": "missing @ in email"}

            if issue is None:
                continue

            # Step 3: find matching rule in SQLite
            rule = db_rules.find_rule(col, issue["issue_type"])

            # Step 4: RAG fallback if no exact rule
            if rule is None:
                query = f"column={col} issue={issue['issue_type']} value={raw_val}"
                hits = rag_rules.search(query, top_k=1)
                if hits and hits[0]["similarity"] >= RAG_SIMILARITY_THRESHOLD:
                    rule = hits[0]

            if rule:
                # Step 5: LLM applies the rule using its plain-English description
                fixed, action = _apply_rule_with_llm(raw_val, rule, col)

                if action == "skip_row":
                    skip = True
                    break

                if action == "flag" or fixed == "__FLAG__":
                    issues.append({
                        "row_idx": row_idx, "col": col,
                        "issue_type": issue["issue_type"],
                        "raw_value": str(raw_val),
                        "fixed_value": None,
                        "action": "flagged_for_review",
                        "rule_matched": True,
                    })
                else:
                    new_row[col] = fixed
                    issues.append({
                        "row_idx": row_idx, "col": col,
                        "issue_type": issue["issue_type"],
                        "raw_value": str(raw_val),
                        "fixed_value": str(fixed),
                        "action": action,
                        "rule_matched": True,
                    })
            else:
                # No rule — let Pattern Agent handle it
                issues.append({
                    "row_idx": row_idx, "col": col,
                    "issue_type": issue["issue_type"],
                    "raw_value": str(raw_val),
                    "fixed_value": None,
                    "action": "no_rule",
                    "rule_matched": False,
                })

        if not skip:
            validated_rows.append(new_row)

    state["validated_chunk"] = validated_rows
    state["issues"] = issues
    return state
