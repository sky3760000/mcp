"""
Chat endpoint — lets non-technical users manage rules and templates
using plain English. The LLM parses intent and performs the action.
"""
import json
from fastapi import APIRouter
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

import database.rules as db_rules
import database.templates as db_templates
import rag.rules_collection as rag_rules
from api.schemas import ChatMessage
from config import OLLAMA_MODEL, OLLAMA_BASE_URL

router = APIRouter(prefix="/chat", tags=["chat"])

_llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0)

_SYSTEM = """You are a data quality assistant that helps users manage validation rules and templates.

When the user describes what they want, extract the intent and return a JSON action.

Supported actions:
1. create_rule — user wants to add a new validation rule
2. delete_rule — user wants to delete a rule (they will provide an id or description)
3. list_rules — user wants to see existing rules
4. create_template — user wants to add a new output template
5. delete_template — user wants to delete a template
6. list_templates — user wants to see templates
7. answer — user is asking a question; just answer it conversationally

For create_rule, extract:
- field_pattern: a regex matching the column name (e.g. ".*email.*")
- error_type: one of missing | type_error | format_error | range_error | suspicious
- description: a clear plain English instruction for the LLM on how to validate/fix this field
- example_raw: an example of a bad value (optional)
- example_fixed: what the fixed value should look like (optional)

For create_template, extract:
- name: snake_case template name
- description: what kind of records this template represents
- columns: list of {name, description, required} objects

Always respond with valid JSON in this format:
{
  "action": "create_rule|delete_rule|list_rules|create_template|delete_template|list_templates|answer",
  "params": { ... action-specific fields ... },
  "reply": "A short, friendly message to show the user confirming what you understood."
}"""


ERROR_TYPES = {"missing", "type_error", "format_error", "range_error", "suspicious"}


def _parse_intent(message: str) -> dict:
    resp = _llm.invoke([
        SystemMessage(content=_SYSTEM),
        HumanMessage(content=message),
    ])
    text = resp.content.strip()
    # Strip markdown code fences if present
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())


@router.post("/")
def chat(body: ChatMessage):
    try:
        intent = _parse_intent(body.message)
    except Exception as e:
        return {
            "reply": "Sorry, I couldn't understand that. Try something like: "
                     "'Add a rule that emails must contain @company.com' or "
                     "'Show me all rules'.",
            "action": "error",
            "result": None,
        }

    action = intent.get("action", "answer")
    params = intent.get("params", {})
    reply = intent.get("reply", "")

    result = None

    if action == "create_rule":
        error_type = params.get("error_type", "format_error")
        if error_type not in ERROR_TYPES:
            error_type = "format_error"
        rule_id = db_rules.add_rule(
            field_pattern=params.get("field_pattern", ".*"),
            error_type=error_type,
            description=params.get("description", body.message),
            example_raw=params.get("example_raw"),
            example_fixed=params.get("example_fixed"),
            created_by="chat",
        )
        rag_rules.sync_from_db()
        result = {"rule_id": rule_id}

    elif action == "delete_rule":
        rule_id = params.get("rule_id")
        if rule_id:
            ok = db_rules.delete_rule(int(rule_id))
            rag_rules.sync_from_db()
            result = {"deleted": ok}
        else:
            reply = "Please tell me the rule ID to delete. You can say 'show me all rules' to find it."

    elif action == "list_rules":
        rules = db_rules.get_all_rules()
        result = {"rules": rules, "count": len(rules)}

    elif action == "create_template":
        import uuid, json as _json
        columns = params.get("columns", [])
        schema = {
            col["name"]: {
                "description": col.get("description", col["name"]),
                "required": col.get("required", False),
            }
            for col in columns
        }
        tid = str(uuid.uuid4())
        with __import__("sqlite3").connect(__import__("config").DB_PATH) as conn:
            conn.row_factory = __import__("sqlite3").Row
            conn.execute(
                "INSERT INTO templates (id, name, description, schema_json, status) VALUES (?,?,?,?,?)",
                (tid, params.get("name", "custom_template"),
                 params.get("description", ""),
                 _json.dumps(schema), "approved"),
            )
        result = {"template_id": tid}

    elif action == "delete_template":
        tid = params.get("template_id")
        if tid:
            ok = db_templates.delete_template(tid)
            result = {"deleted": ok}
        else:
            reply = "Please provide the template ID. Say 'show me all templates' to find it."

    elif action == "list_templates":
        templates = db_templates.get_approved_templates()
        result = {"templates": templates, "count": len(templates)}

    return {"reply": reply, "action": action, "result": result}
