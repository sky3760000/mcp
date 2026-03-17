import ijson
import pandas as pd
from typing import Iterator
from .base import BaseChunker


class JSONChunker(BaseChunker):
    """Streams a top-level JSON array without loading the entire file."""

    def metadata(self) -> dict:
        columns: list[str] = []
        sample: list[dict] = []
        with open(self.path, "rb") as f:
            for obj in ijson.items(f, "item"):
                if not columns and isinstance(obj, dict):
                    columns = list(obj.keys())
                sample.append(obj)
                if len(sample) >= 3:
                    break
        return {"columns": columns, "estimated_rows": None, "sample": sample}

    def chunks(self) -> Iterator[pd.DataFrame]:
        batch: list[dict] = []
        with open(self.path, "rb") as f:
            for obj in ijson.items(f, "item"):
                batch.append(obj)
                if len(batch) >= self.chunk_size:
                    yield pd.DataFrame(batch)
                    batch = []
        if batch:
            yield pd.DataFrame(batch)
