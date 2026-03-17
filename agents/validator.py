"""
Validator Agent
Checks each cell for missing values, type errors, and format issues.
Uses SQLite rules first, then ChromaDB RAG fallback.
"""
import re
import json
import pandas as pd
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

from .state import PipelineState
import database.rules as db_rules
import rag.rules_collection as rag_rules
from config import OLLAMA_MODEL, OLLAMA_BASE_URL, RAG_SIMILARITY_THRESHOLD

_llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0)

SYSTEM = """You are a data validation expert. Given a cell value, column name, and its semantic type,
classify the issue as one of: missing | type_error | format_error | range_error | suspicious | ok.
Respond ONLY with JSON: {"issue_type": "...", "reason": "one line"}"""


def _apply_strategy(raw_value, rule: dict, col_values: list) -> tuple[any, str]:
    """Apply the rule strategy. Returns (fixed_value, applied_strategy)."""
    strategy = rule.get("strategy", "flag")

    if strategy == "fill_default":
        return rule.get("default_value"), "fill_default"

    elif strategy == "fill_mean":
        nums = [float(v) for v in col_values if v is not None and str(v).strip() != ""]
        return (sum(nums) / len(nums) if nums else None), "fill_mean"

    elif strategy == "fill_mode":
        if col_values:
            from collections import Counter
            mode = Counter(v for v in col_values if v is not None).most_common(1)
            return (mode[0][0] if mode else None), "fill_mode"
        return None, "fill_mode"

    elif strategy == "transform" and rule.get("transform_expr"):
        try:
            result = eval(rule["transform_expr"], {"v": str(raw_value), "re": re, "pd": pd})
            return result, "transform"
        except Exception:
            return raw_value, "transform_failed"

    elif strategy == "skip_row":
        return "__SKIP__", "skip_row"

    return raw_value, "flag"


def _classify_cell(value, col: str, col_type: str) -> dict | None:
    """Quick rule-based classification. Returns issue dict or None if ok."""
    if value is None or str(value).strip() == "" or str(value).lower() in ("nan", "none", "null", "n/a"):
        return {"issue_type": "missing", "reason": "empty or null value"}

    if col_type in ("integer", "float"):
        try:
            float(str(value).replace(",", "").replace("$", "").strip())
        except ValueError:
            return {"issue_type": "type_error", "reason": f"expected numeric, got '{value}'"}

    if col_type == "date":
        try:
            pd.to_datetime(str(value))
        except Exception:
            return {"issue_type": "format_error", "reason": f"unrecognised date format '{value}'"}

    if col_type == "email" and "@" not in str(value):
        return {"issue_type": "format_error", "reason": "missing @ in email"}

    return None


def validator_agent(state: PipelineState) -> PipelineState:
    rows: list[dict] = state.get("extracted_chunk", [])
    schema: dict = state.get("schema", {})
    issues: list[dict] = []
    validated_rows: list[dict] = []

    # Build column value lists for fill_mean/fill_mode
    col_values: dict[str, list] = {col: [] for col in schema}
    for row in rows:
        for col in schema:
            v = row.get(col)
            if v is not None and str(v).strip() not in ("", "nan", "none", "null"):
                col_values.setdefault(col, []).append(v)

    for row_idx, row in enumerate(rows):
        new_row = dict(row)
        skip = False

        for col, col_meta in schema.items():
            if col not in row:
                continue
            raw_val = row[col]
            col_type = col_meta.get("type", "string")

            # Step 1: quick heuristic classification
            issue = _classify_cell(raw_val, col, col_type)
            if issue is None:
                continue

            # Step 2: exact SQLite rule lookup
            rule = db_rules.find_rule(col, issue["issue_type"])

            # Step 3: RAG fallback
            if rule is None:
                desc = f"{col} {issue['issue_type']} value={raw_val}"
                hits = rag_rules.search(desc, top_k=1)
                if hits and hits[0]["similarity"] >= RAG_SIMILARITY_THRESHOLD:
                    rule = hits[0]

            if rule:
                fixed, applied = _apply_strategy(raw_val, rule, col_values.get(col, []))
                if fixed == "__SKIP__":
                    skip = True
                    break
                new_row[col] = fixed
                issues.append({
                    "row_idx": row_idx, "col": col,
                    "issue_type": issue["issue_type"],
                    "raw_value": str(raw_val),
                    "fixed_value": str(fixed),
                    "strategy": applied,
                    "rule_matched": True,
                })
            else:
                # No rule — flag and let Pattern Agent handle it
                issues.append({
                    "row_idx": row_idx, "col": col,
                    "issue_type": issue["issue_type"],
                    "raw_value": str(raw_val),
                    "fixed_value": None,
                    "strategy": "flag",
                    "rule_matched": False,
                })

        if not skip:
            validated_rows.append(new_row)

    state["validated_chunk"] = validated_rows
    state["issues"] = issues
    return state
