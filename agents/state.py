from typing import Literal, Any
from typing_extensions import TypedDict


class PipelineState(TypedDict, total=False):
    # ── Job ──────────────────────────────────────────────
    job_id: str
    file_path: str
    mode: Literal["batch", "stream"]

    # ── File metadata (set once by Classifier) ───────────
    file_type: str
    schema: dict           # {col: {type, inferred_semantics}}
    total_chunks: int
    current_chunk: int
    delimiter: str

    # ── Per-chunk data ────────────────────────────────────
    raw_chunk: list[dict]
    extracted_chunk: list[dict]
    validated_chunk: list[dict]
    issues: list[dict]        # [{row_idx, col, issue_type, raw_value, strategy}]
    tickets_created: list[str]

    # ── Output ────────────────────────────────────────────
    output_template: str
    mapped_output: list[dict]
    output_rows: list[dict]   # accumulates across all chunks
    output_file_path: str

    # ── Control ───────────────────────────────────────────
    next_agent: str
    errors: list[str]
    classification_done: bool  # True after first chunk classification
