"""Thin wrapper around Ollama's embedding endpoint."""
import ollama
from config import OLLAMA_EMBED_MODEL, OLLAMA_BASE_URL


def embed(text: str) -> list[float]:
    client = ollama.Client(host=OLLAMA_BASE_URL)
    resp = client.embeddings(model=OLLAMA_EMBED_MODEL, prompt=text)
    return resp["embedding"]


def embed_batch(texts: list[str]) -> list[list[float]]:
    return [embed(t) for t in texts]
