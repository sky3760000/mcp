"""
ChromaDB collection for semantic pattern search.
Updated when a suggestion ticket is approved and promoted to patterns table.
"""
import chromadb
from config import CHROMA_PATH
from database.patterns import get_approved_patterns

COLLECTION_NAME = "patterns_collection"


def _client():
    return chromadb.PersistentClient(path=CHROMA_PATH)


def get_collection():
    return _client().get_or_create_collection(
        COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def sync_from_db() -> int:
    patterns = get_approved_patterns()
    if not patterns:
        return 0

    col = get_collection()
    col.delete(where={"source": "patterns"})

    docs, ids, metas = [], [], []
    for p in patterns:
        text = f"{p['pattern_regex']} {p['transformation']}"
        docs.append(text)
        ids.append(f"pat_{p['id']}")
        metas.append({
            "source": "patterns",
            "pattern_id": p["id"],
            "transform_expr": p.get("transform_expr") or "",
            "confidence_threshold": str(p.get("confidence_threshold", 0.85)),
        })

    col.add(documents=docs, ids=ids, metadatas=metas)
    return len(docs)


def add_pattern(pattern_id: str, pattern_regex: str, transformation: str,
                transform_expr: str, confidence_threshold: float) -> None:
    col = get_collection()
    text = f"{pattern_regex} {transformation}"
    col.add(
        documents=[text],
        ids=[f"pat_{pattern_id}"],
        metadatas=[{
            "source": "patterns",
            "pattern_id": pattern_id,
            "transform_expr": transform_expr or "",
            "confidence_threshold": str(confidence_threshold),
        }],
    )


def search(raw_value: str, top_k: int = 3) -> list[dict]:
    col = get_collection()
    if col.count() == 0:
        return []
    results = col.query(query_texts=[raw_value], n_results=min(top_k, col.count()))
    out = []
    for i, meta in enumerate(results["metadatas"][0]):
        out.append({
            **meta,
            "document": results["documents"][0][i],
            "distance": results["distances"][0][i],
            "similarity": 1.0 - results["distances"][0][i],
        })
    return out
