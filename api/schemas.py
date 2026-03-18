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
    description: str                  # plain English — LLM applies this
    example_raw: str | None = None
    example_fixed: str | None = None


class RuleUpdate(BaseModel):
    description: str
    example_raw: str | None = None
    example_fixed: str | None = None


class ChatMessage(BaseModel):
    message: str


# JobCreate is no longer used — job creation uses Form fields + file upload.
# Kept for CLI / programmatic use.
class JobCreate(BaseModel):
    file_path: str
    mode: str = "batch"   # "batch" | "stream"
