import os

# ── Ollama ─────────────────────────────────────────────
OLLAMA_MODEL = "llama3.1"
OLLAMA_EMBED_MODEL = "nomic-embed-text"
OLLAMA_BASE_URL = "http://localhost:11434"

# ── Processing ─────────────────────────────────────────
CHUNK_SIZE = 5000                    # rows per chunk
RAG_SIMILARITY_THRESHOLD = 0.75      # min score to apply rule via RAG
PATTERN_AUTO_APPLY_THRESHOLD = 0.85  # min score to silently apply a pattern

# ── Storage ────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "dataharmonizer.db")
CHROMA_PATH = os.path.join(BASE_DIR, "data", "chroma")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")

# ── Servers ────────────────────────────────────────────
MCP_SERVER_HOST = "127.0.0.1"
MCP_SERVER_PORT = 8001
API_SERVER_HOST = "127.0.0.1"
API_SERVER_PORT = 8000
