from abc import ABC, abstractmethod
from typing import Iterator
import pandas as pd


class BaseChunker(ABC):
    def __init__(self, path: str, chunk_size: int):
        self.path = path
        self.chunk_size = chunk_size

    @abstractmethod
    def metadata(self) -> dict:
        """Return {columns, estimated_rows, encoding} without loading full file."""

    @abstractmethod
    def chunks(self) -> Iterator[pd.DataFrame]:
        """Yield DataFrames of at most chunk_size rows."""

    def total_chunks(self) -> int | None:
        """Best-effort estimate. Returns None if unknown (streaming)."""
        return None
