"""
ChromaDB collection for semantic rule search.
Synced from SQLite rules table on startup and on rule update.
"""
import chromadb
from config import CHROMA_PATH
from database.rules import get_all_rules

COLLECTION_NAME = "rules_collection"


def _client():
    return chromadb.PersistentClient(path=CHROMA_PATH)


def get_collection():
    return _client().get_or_create_collection(
        COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def sync_from_db() -> int:
    """Rebuild the rules collection from SQLite. Returns count synced."""
    rules = get_all_rules()
    if not rules:
        return 0

    col = get_collection()
    col.delete(where={"source": "rules"})   # clear and rebuild

    docs, ids, metas = [], [], []
    for r in rules:
        text = f"{r['field_pattern']} {r['error_type']} {r['strategy']} {r.get('example_raw','')} {r.get('example_fixed','')}"
        docs.append(text)
        ids.append(f"rule_{r['id']}")
        metas.append({
            "source": "rules",
            "rule_id": str(r["id"]),
            "error_type": r["error_type"],
            "strategy": r["strategy"],
            "transform_expr": r.get("transform_expr") or "",
            "default_value": r.get("default_value") or "",
        })

    col.add(documents=docs, ids=ids, metadatas=metas)
    return len(docs)


def search(query: str, top_k: int = 3) -> list[dict]:
    """Return top_k most similar rules with distance score."""
    col = get_collection()
    if col.count() == 0:
        return []
    results = col.query(query_texts=[query], n_results=min(top_k, col.count()))
    out = []
    for i, meta in enumerate(results["metadatas"][0]):
        out.append({
            **meta,
            "document": results["documents"][0][i],
            "distance": results["distances"][0][i],
            "similarity": 1.0 - results["distances"][0][i],
        })
    return out
