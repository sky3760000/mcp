from fastapi import APIRouter, HTTPException
import database.templates as db_templates
from api.schemas import TemplateApprove

router = APIRouter(prefix="/templates", tags=["templates"])


@router.get("/")
def list_templates(status: str = "approved"):
    if status == "pending":
        return db_templates.get_pending_templates()
    return db_templates.get_approved_templates()


@router.get("/{name}")
def get_template(name: str):
    t = db_templates.get_template(name)
    if not t:
        raise HTTPException(404, "Template not found")
    return t


@router.post("/{template_id}/approve")
def approve_template(template_id: str):
    ok = db_templates.approve_template(template_id)
    if not ok:
        raise HTTPException(404, "Template not found")
    return {"success": True}


@router.delete("/{template_id}", status_code=204)
def delete_template(template_id: str):
    ok = db_templates.delete_template(template_id)
    if not ok:
        raise HTTPException(404, "Template not found")
