from fastapi import APIRouter, HTTPException
import database.rules as db_rules
import rag.rules_collection as rag_rules
from api.schemas import RuleCreate, RuleUpdate

router = APIRouter(prefix="/rules", tags=["rules"])


@router.get("/")
def list_rules():
    return db_rules.get_all_rules()


@router.post("/", status_code=201)
def create_rule(body: RuleCreate):
    rule_id = db_rules.add_rule(
        field_pattern=body.field_pattern,
        error_type=body.error_type,
        description=body.description,
        example_raw=body.example_raw,
        example_fixed=body.example_fixed,
        created_by="human",
    )
    rag_rules.sync_from_db()
    return {"rule_id": rule_id}


@router.patch("/{rule_id}")
def update_rule(rule_id: int, body: RuleUpdate):
    ok = db_rules.update_rule(rule_id, body.description, body.example_raw, body.example_fixed)
    if not ok:
        raise HTTPException(404, "Rule not found")
    rag_rules.sync_from_db()
    return {"success": True}


@router.delete("/{rule_id}", status_code=204)
def delete_rule(rule_id: int):
    ok = db_rules.delete_rule(rule_id)
    if not ok:
        raise HTTPException(404, "Rule not found")
    rag_rules.sync_from_db()
