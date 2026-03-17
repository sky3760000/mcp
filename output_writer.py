"""Writes final pipeline output to Excel or JSON."""
import os
import json
from datetime import datetime
import pandas as pd

from agents.state import PipelineState


def write_output(state: PipelineState, output_dir: str) -> str:
    os.makedirs(output_dir, exist_ok=True)
    rows = state.get("output_rows", [])
    job_id = state.get("job_id", "unknown")
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    if not rows:
        out_path = os.path.join(output_dir, f"{job_id[:8]}_{ts}_empty.json")
        with open(out_path, "w") as f:
            json.dump([], f)
        return out_path

    df = pd.DataFrame(rows)

    # Write Excel
    xlsx_path = os.path.join(output_dir, f"{job_id[:8]}_{ts}_output.xlsx")
    with pd.ExcelWriter(xlsx_path, engine="xlsxwriter") as writer:
        df.to_excel(writer, index=False, sheet_name="Data")
        workbook = writer.book
        worksheet = writer.sheets["Data"]

        # Auto-fit columns
        for i, col in enumerate(df.columns):
            max_len = max(df[col].astype(str).map(len).max(), len(str(col))) + 2
            worksheet.set_column(i, i, min(max_len, 50))

    # Also write JSON
    json_path = os.path.join(output_dir, f"{job_id[:8]}_{ts}_output.json")
    with open(json_path, "w") as f:
        json.dump(rows, f, default=str, indent=2)

    return xlsx_path
