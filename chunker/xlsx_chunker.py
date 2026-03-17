import pandas as pd
from typing import Iterator
from openpyxl import load_workbook
from .base import BaseChunker


class XLSXChunker(BaseChunker):
    def __init__(self, path: str, chunk_size: int, sheet_name: str | int = 0):
        super().__init__(path, chunk_size)
        self.sheet_name = sheet_name

    def metadata(self) -> dict:
        # read_only=True for large files — avoids loading all cells into memory
        wb = load_workbook(self.path, read_only=True, data_only=True)
        ws = wb.worksheets[self.sheet_name] if isinstance(self.sheet_name, int) else wb[self.sheet_name]
        rows_iter = ws.iter_rows(values_only=True)
        header = next(rows_iter, None)
        if header is None:
            wb.close()
            return {"columns": [], "estimated_rows": 0, "sample": []}
        columns = [str(c) if c is not None else f"col_{i}" for i, c in enumerate(header)]
        sample = []
        for _ in range(3):
            row = next(rows_iter, None)
            if row is None:
                break
            sample.append(dict(zip(columns, row)))
        # ws.max_row may be unreliable in read_only; use as estimate
        estimated = (ws.max_row or 0) - 1
        wb.close()
        return {
            "columns": columns,
            "estimated_rows": max(0, estimated),
            "sample": sample,
            "sheets": wb.sheetnames if hasattr(wb, "sheetnames") else [],
        }

    def chunks(self) -> Iterator[pd.DataFrame]:
        wb = load_workbook(self.path, read_only=True, data_only=True)
        ws = wb.worksheets[self.sheet_name] if isinstance(self.sheet_name, int) else wb[self.sheet_name]
        rows_iter = ws.iter_rows(values_only=True)
        header = [str(c) if c is not None else f"col_{i}" for i, c in enumerate(next(rows_iter, []))]

        batch: list[dict] = []
        for row in rows_iter:
            batch.append(dict(zip(header, row)))
            if len(batch) >= self.chunk_size:
                yield pd.DataFrame(batch)
                batch = []
        if batch:
            yield pd.DataFrame(batch)
        wb.close()

    def total_chunks(self) -> int | None:
        meta = self.metadata()
        rows = meta.get("estimated_rows", 0)
        return max(1, -(-rows // self.chunk_size))
