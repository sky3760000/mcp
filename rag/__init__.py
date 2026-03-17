from .rules_collection import sync_from_db as sync_rules, search as search_rules
from .patterns_collection import sync_from_db as sync_patterns, search as search_patterns, add_pattern


def init_rag():
    r = sync_rules()
    p = sync_patterns()
    print(f"  RAG: synced {r} rules, {p} patterns into ChromaDB.")
