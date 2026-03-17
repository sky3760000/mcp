import pandas as pd
from typing import Iterator
from .base import BaseChunker


class CSVChunker(BaseChunker):
    def __init__(self, path: str, chunk_size: int, delimiter: str | None = None):
        super().__init__(path, chunk_size)
        self._delimiter = delimiter  # None = auto-detect

    def _detect_sep(self) -> str:
        if self._delimiter:
            return self._delimiter
        with open(self.path, "r", encoding="utf-8", errors="replace") as f:
            sample = f.read(4096)
        for sep in [",", "\t", ";", "|"]:
            if sample.count(sep) > sample.count(",") * 0.5 if sep != "," else True:
                return sep
        return ","

    def metadata(self) -> dict:
        sep = self._detect_sep()
        df = pd.read_csv(self.path, sep=sep, nrows=5, encoding="utf-8", errors="replace")
        # Row count estimate via line count
        with open(self.path, "rb") as f:
            row_count = sum(1 for _ in f) - 1  # subtract header
        return {
            "columns": list(df.columns),
            "dtypes": {c: str(t) for c, t in df.dtypes.items()},
            "estimated_rows": max(0, row_count),
            "sample": df.head(3).to_dict(orient="records"),
            "delimiter": sep,
        }

    def chunks(self) -> Iterator[pd.DataFrame]:
        sep = self._detect_sep()
        for chunk in pd.read_csv(
            self.path, sep=sep, chunksize=self.chunk_size,
            encoding="utf-8", errors="replace", low_memory=False
        ):
            yield chunk

    def total_chunks(self) -> int | None:
        meta = self.metadata()
        rows = meta.get("estimated_rows", 0)
        return max(1, -(-rows // self.chunk_size))  # ceiling division
