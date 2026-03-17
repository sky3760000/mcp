from fastapi import APIRouter
import database.rules as db_rules
import rag.rules_collection as rag_rules
from api.schemas import RuleCreate

router = APIRouter(prefix="/rules", tags=["rules"])


@router.get("/")
def list_rules():
    return db_rules.get_all_rules()


@router.post("/")
def create_rule(body: RuleCreate):
    rule_id = db_rules.add_rule(
        field_pattern=body.field_pattern,
        error_type=body.error_type,
        strategy=body.strategy,
        transform_expr=body.transform_expr,
        default_value=body.default_value,
        example_raw=body.example_raw,
        example_fixed=body.example_fixed,
    )
    # Sync ChromaDB
    rag_rules.sync_from_db()
    return {"rule_id": rule_id}
