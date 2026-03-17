import os
from .base import BaseChunker
from .csv_chunker import CSVChunker
from .xlsx_chunker import XLSXChunker
from .json_chunker import JSONChunker
from .xml_chunker import XMLChunker


def get_chunker(path: str, chunk_size: int) -> BaseChunker:
    ext = os.path.splitext(path)[1].lower()
    if ext in (".csv", ".tsv", ".txt"):
        return CSVChunker(path, chunk_size)
    elif ext in (".xlsx", ".xls", ".ods"):
        return XLSXChunker(path, chunk_size)
    elif ext == ".json":
        return JSONChunker(path, chunk_size)
    elif ext == ".xml":
        return XMLChunker(path, chunk_size)
    else:
        return CSVChunker(path, chunk_size)
