from pydantic import BaseModel
from typing import Any


class TicketResolve(BaseModel):
    status: str          # "approved" | "rejected"
    comment: str = ""


class TemplateApprove(BaseModel):
    template_id: str


class RuleCreate(BaseModel):
    field_pattern: str
    error_type: str
    strategy: str
    transform_expr: str | None = None
    default_value: str | None = None
    example_raw: str | None = None
    example_fixed: str | None = None


class JobCreate(BaseModel):
    file_path: str
    mode: str = "batch"   # "batch" | "stream"
