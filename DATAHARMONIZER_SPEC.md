# DataHarmonizer — Spec-Driven Design Document
> Version: 2.0 | Model: llama3.1 (Ollama) | Status: Pre-implementation

---

## 1. Problem Statement

Users need to ingest structured tabular data (CSV, JSON, XLSX, XML, etc.) with varying schemas, clean and validate it against known rules, discover new data quality patterns, map the result to output templates, and review/approve all decisions — with everything working on files up to 100,000+ rows.

---

## 2. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| LLM | Ollama `llama3.1` | Agent reasoning |
| Embeddings | Ollama `nomic-embed-text` | RAG vector generation |
| Agent Orchestration | LangGraph `StateGraph` | Multi-agent pipeline with supervisor |
| Tool Server | FastMCP | MCP tools exposed to all agents |
| Vector Store | ChromaDB (local) | Semantic search over rules + patterns |
| Relational DB | SQLite | Rules, patterns, tickets, templates, jobs |
| REST API | FastAPI | Serves React frontend |
| Frontend | React + Vite + TypeScript | Human review dashboard |
| Data Processing | Pandas (chunked read) | Handles 100k+ row files |
| File Parsing | openpyxl, pandas, json, lxml | Multi-format support |

---

## 3. Architecture Overview

```
INPUT (CSV/JSON/XLSX/XML)
        │
        ▼
  [Batch | Stream mode selector]
        │
        ▼
  File Chunker (5k rows/chunk)  ──►  Job Manager (SQLite jobs table)
        │
        ▼
  LangGraph Supervisor (per chunk)
        │
        ▼
  Classifier Agent ──► Extractor Agent ──► [Validator Agent ║ Pattern Agent] ──► Template Agent
                                                  └─────── semi-parallel ──────┘
        │
        ▼
  FastMCP Server (tool bus — all agents route through here)
   ├── SQLite DB
   ├── ChromaDB (RAG — rules_collection, patterns_collection)
   ├── Job Queue
   └── FastAPI REST API ◄──► React UI (Vite + TypeScript)
                               ├── Ticket Board (approve/reject)
                               ├── Template Manager
                               └── Job Progress Dashboard
```

---

## 4. Agent Specifications

### 4.1 Classifier Agent
- **Input**: raw file path + chunk index
- **Output**: `{file_type, delimiter, encoding, column_names, inferred_types, sample_rows}`
- **Tools used**: `read_file_metadata(path)`
- **LLM task**: Given sample rows, infer column semantics (e.g. `"emp_id"` → employee identifier, `"7 x 5"` → likely a product of two numbers)
- **Runs**: Once per file (not per chunk), result cached in job state

### 4.2 Extractor Agent
- **Input**: raw chunk (DataFrame) + schema from Classifier
- **Output**: list of normalized dicts `[{col: value, ...}, ...]`
- **Tools used**: `read_file(path, chunk_index, chunk_size)`
- **LLM task**: Resolve ambiguous column mappings, handle merged cells (XLSX), nested JSON, irregular delimiters

### 4.3 Validator Agent *(semi-parallel with Pattern Agent)*
- **Input**: normalized chunk + schema
- **Output**: `{valid_rows, invalid_rows, issues: [{row, col, issue_type, raw_value, strategy}]}`
- **Tools used**: `query_rules(field, error_type)` → returns handling strategy from SQLite
  - If no exact rule found: `semantic_search_rules(issue_description)` → ChromaDB RAG lookup
- **LLM task**: For each invalid cell, classify issue type and apply the returned strategy (fill_default, flag, skip_row, transform)

### 4.4 Pattern Agent *(semi-parallel with Validator)*
- **Input**: normalized chunk + Validator issues list
- **Output**: list of new tickets `[{raw_value, suggested_value, pattern_description, confidence}]`
- **Tools used**:
  - `semantic_search_patterns(raw_value)` → ChromaDB to check if similar pattern already handled
  - `create_ticket(raw, suggested, pattern, confidence)` → SQLite suggestion_tickets
- **LLM task**: Find issues NOT covered by existing rules/patterns. Examples:
  - `"7 x 5"` → suggest `35`
  - `"N/A"` vs `""` vs `"null"` → suggest unified null handling
  - `"Jan-2024"` vs `"01/2024"` → suggest date normalization
- **Key behavior**: If semantic search returns match with confidence > 0.85, apply silently. Below threshold → create ticket.

### 4.5 Template Agent
- **Input**: cleaned chunk (after Validator + Pattern Agent applied fixes)
- **Output**: `{template_name, mapped_data, unmapped_columns, confidence}`
- **Tools used**:
  - `list_templates()` → get all approved output schemas
  - `apply_template(data, template_name)` → attempt column mapping
  - `suggest_template(schema)` → if no match, propose new template
- **LLM task**: Match input column semantics to template columns. If match confidence < 0.7, create a template suggestion ticket.

---

## 5. LangGraph State Schema

```python
class PipelineState(TypedDict):
    # Job info
    job_id: str
    file_path: str
    mode: Literal["batch", "stream"]

    # File info (set by Classifier, reused for all chunks)
    file_type: str
    schema: dict
    total_chunks: int
    current_chunk: int

    # Per-chunk data
    raw_chunk: list[dict]
    extracted_chunk: list[dict]
    validated_chunk: list[dict]
    issues: list[dict]
    tickets_created: list[str]       # ticket IDs

    # Output
    output_template: str
    mapped_output: list[dict]
    output_file_path: str

    # Control
    next_agent: str
    errors: list[str]
```

**Graph edges:**
```
START → classifier (once) → extractor → [validator, pattern_agent] → template_agent → END
                                         └─── parallel (Send API) ───┘
```

---

## 6. FastMCP Tool Definitions

```python
# File tools
read_file(path: str, chunk_index: int = 0, chunk_size: int = 5000) -> list[dict]
read_file_metadata(path: str) -> dict   # columns, dtypes, row_count, encoding

# Rules + RAG
query_rules(field: str, error_type: str) -> dict | None
semantic_search_rules(description: str, top_k: int = 3) -> list[dict]

# Patterns + RAG
get_patterns(status: str = "approved") -> list[dict]
semantic_search_patterns(raw_value: str, top_k: int = 3) -> list[dict]

# Tickets
create_ticket(raw_value: str, suggested_value: str, pattern: str, confidence: float) -> str
get_pending_tickets(limit: int = 50) -> list[dict]
approve_ticket(ticket_id: str) -> bool
reject_ticket(ticket_id: str, reason: str) -> bool

# Templates
list_templates() -> list[dict]
apply_template(data: list[dict], template_name: str) -> dict
suggest_template(inferred_schema: dict) -> str   # creates pending template ticket

# Jobs
create_job(file_path: str, mode: str) -> str
update_job_progress(job_id: str, chunk: int, total: int, status: str) -> None
get_job_status(job_id: str) -> dict

# Streaming
emit_stream_event(job_id: str, event_type: str, payload: dict) -> None
```

---

## 7. SQLite Schema

```sql
-- Predefined error handling rules (seeded on startup)
CREATE TABLE rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    field_pattern TEXT NOT NULL,         -- regex or exact field name
    error_type TEXT NOT NULL,            -- missing | type_error | format_error | range_error
    strategy TEXT NOT NULL,              -- fill_default | fill_mean | fill_mode | skip_row | flag | transform
    transform_expr TEXT,                 -- optional: python expr string e.g. "str(int(v.replace(' x ', '*')))"
    default_value TEXT,
    example_raw TEXT,
    example_fixed TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Approved transformation patterns (promoted from suggestion_tickets)
CREATE TABLE patterns (
    id TEXT PRIMARY KEY,                 -- uuid
    pattern_regex TEXT NOT NULL,         -- regex to match raw_value
    transformation TEXT NOT NULL,        -- description + transform_expr
    transform_expr TEXT,                 -- eval()-able python expression
    status TEXT DEFAULT 'approved',      -- approved | deprecated
    confidence_threshold REAL DEFAULT 0.85,
    approved_at TIMESTAMP,
    approved_by TEXT DEFAULT 'human'
);

-- Human review queue
CREATE TABLE suggestion_tickets (
    id TEXT PRIMARY KEY,                 -- uuid
    job_id TEXT,
    raw_value TEXT NOT NULL,
    suggested_value TEXT NOT NULL,
    pattern_description TEXT,
    confidence REAL,
    status TEXT DEFAULT 'pending',       -- pending | approved | rejected
    human_comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP
);

-- Output templates
CREATE TABLE templates (
    id TEXT PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    schema_json TEXT NOT NULL,           -- JSON: {col_name: {type, required, description}}
    status TEXT DEFAULT 'approved',      -- approved | pending | deprecated
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Job tracking
CREATE TABLE jobs (
    id TEXT PRIMARY KEY,
    file_path TEXT NOT NULL,
    mode TEXT NOT NULL,                  -- batch | stream
    status TEXT DEFAULT 'queued',        -- queued | running | paused | done | failed
    total_chunks INTEGER,
    processed_chunks INTEGER DEFAULT 0,
    total_rows INTEGER,
    processed_rows INTEGER DEFAULT 0,
    tickets_created INTEGER DEFAULT 0,
    output_path TEXT,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);
```

---

## 8. ChromaDB Collections (RAG)

### `rules_collection`
- **Documents**: concatenation of `field_pattern + error_type + strategy + example_raw`
- **Metadata**: `{rule_id, error_type, strategy}`
- **Query**: Validator Agent queries with `"{field} {issue_description}"` to find semantically similar rules
- **Populated**: On startup from SQLite rules table + re-synced on rule update

### `patterns_collection`
- **Documents**: `pattern_description + raw_value examples`
- **Metadata**: `{pattern_id, transform_expr, confidence_threshold}`
- **Query**: Pattern Agent queries with raw cell value to find if an approved pattern already handles it
- **Populated**: When a ticket is approved and promoted to `patterns` table

---

## 9. RAG Decision Flow (Validator Agent)

```
For each invalid cell:
    1. query_rules(field, error_type)         → exact SQLite lookup
    2. If no result:
         semantic_search_rules(description)   → ChromaDB top-3 matches
         If similarity > 0.75:               → apply the matched rule strategy
         Else:                               → flag the cell, hand off to Pattern Agent
    3. Apply strategy:
         fill_default     → replace with default_value from rule
         fill_mean/mode   → compute from chunk, replace
         transform        → eval(transform_expr, {"v": raw_value})
         skip_row         → mark row for removal
         flag             → mark for human review
```

---

## 10. Large File Handling (100k+ rows)

```python
# File Chunker strategy
CHUNK_SIZE = 5000   # rows per chunk (configurable in config.py)

# CSV: pandas read_csv with chunksize
# XLSX: openpyxl streaming read_only mode + manual batching
# JSON: ijson streaming parser for top-level array
# XML: lxml iterparse with element clearing

# Each chunk is processed independently by the full agent pipeline.
# Classifier runs ONCE and result is stored in job state.
# Aggregation: results from all chunks merged into final output file.

# Memory budget: ~50MB per 5k-row chunk (safe for most machines)
# Progress: updated in jobs table after each chunk completes
```

---

## 11. React UI Specification (Vite + TypeScript)

### Pages / Routes

| Route | Component | Description |
|---|---|---|
| `/` | `Dashboard` | Active jobs, recent completions, pending ticket count |
| `/jobs` | `JobList` | All jobs with status, progress bar, file info |
| `/jobs/:id` | `JobDetail` | Per-chunk progress, issues summary, output download |
| `/tickets` | `TicketBoard` | Pending suggestion tickets with filter/sort |
| `/tickets/:id` | `TicketDetail` | Full review: raw vs suggested, pattern, approve/reject/comment |
| `/templates` | `TemplateManager` | View/edit/approve output templates |
| `/rules` | `RuleEditor` | View/add/edit validation rules |

### Ticket Board (Key Interaction)
```
┌─────────────────────────────────────────────────────────┐
│  Pending Tickets (23)        [Filter: all ▾] [Sort ▾]   │
├───────────────────────────────────────┬─────────────────┤
│  Raw Value        Suggested    Pattern  Confidence       │
├───────────────────────────────────────┼─────────────────┤
│  "7 x 5"          35          product  92%   [✓][✗][💬] │
│  "N/A"            null        null_val  88%   [✓][✗][💬] │
│  "Jan-24"         2024-01-01  date_fmt  78%   [✓][✗][💬] │
└───────────────────────────────────────┴─────────────────┘

[✓] Approve → promotes pattern to patterns table + ChromaDB
[✗] Reject  → marks rejected, agent learns to not suggest again
[💬] Comment → human writes guidance for future agent behavior
```

### WebSocket / SSE for Streaming Jobs
- FastAPI SSE endpoint: `GET /api/jobs/{id}/stream`
- React: `EventSource` hook updates progress bar + live row counter in real time

---

## 12. Project Directory Structure

```
dataharmonizer/
├── config.py                    # OLLAMA_MODEL, CHUNK_SIZE, DB_PATH, CHROMA_PATH
├── main.py                      # CLI entry: python main.py --file data.xlsx --mode batch
│
├── agents/
│   ├── __init__.py
│   ├── state.py                 # PipelineState TypedDict
│   ├── orchestrator.py          # LangGraph StateGraph definition + supervisor node
│   ├── classifier.py            # ClassifierAgent
│   ├── extractor.py             # ExtractorAgent
│   ├── validator.py             # ValidatorAgent (uses RAG)
│   ├── pattern_agent.py         # PatternAgent (uses RAG + creates tickets)
│   └── template_agent.py        # TemplateAgent
│
├── mcp_server.py                # FastMCP server with all tool definitions
│
├── chunker/
│   ├── __init__.py
│   ├── base.py                  # BaseChunker abstract class
│   ├── csv_chunker.py
│   ├── xlsx_chunker.py          # openpyxl streaming
│   ├── json_chunker.py          # ijson streaming
│   └── xml_chunker.py           # lxml iterparse
│
├── database/
│   ├── __init__.py
│   ├── setup.py                 # CREATE TABLE + seed default rules
│   ├── rules.py                 # Rules CRUD
│   ├── patterns.py              # Patterns CRUD
│   ├── tickets.py               # Suggestion tickets CRUD
│   ├── templates.py             # Templates CRUD
│   └── jobs.py                  # Jobs CRUD
│
├── rag/
│   ├── __init__.py
│   ├── embeddings.py            # Ollama nomic-embed-text wrapper
│   ├── rules_collection.py      # ChromaDB rules_collection ops
│   └── patterns_collection.py   # ChromaDB patterns_collection ops
│
├── api/
│   ├── __init__.py
│   ├── app.py                   # FastAPI app (REST + SSE)
│   ├── routes/
│   │   ├── jobs.py
│   │   ├── tickets.py
│   │   ├── templates.py
│   │   └── rules.py
│   └── schemas.py               # Pydantic models
│
├── ui/                          # React (Vite + TypeScript) — separate build
│   ├── package.json
│   ├── vite.config.ts
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── JobList.tsx
│   │   │   ├── JobDetail.tsx
│   │   │   ├── TicketBoard.tsx
│   │   │   ├── TicketDetail.tsx
│   │   │   ├── TemplateManager.tsx
│   │   │   └── RuleEditor.tsx
│   │   ├── components/
│   │   │   ├── TicketCard.tsx
│   │   │   ├── ProgressBar.tsx
│   │   │   ├── ApproveRejectActions.tsx
│   │   │   └── StreamingJobMonitor.tsx
│   │   ├── hooks/
│   │   │   ├── useSSE.ts        # EventSource hook for streaming jobs
│   │   │   └── useApi.ts        # axios/fetch wrapper
│   │   └── api/
│   │       └── client.ts        # typed API client
│
├── data/
│   ├── dataharmonizer.db        # SQLite DB file
│   └── chroma/                  # ChromaDB persistent storage
│
├── outputs/                     # Generated output files (Excel/JSON)
│
└── requirements.txt
```

---

## 13. Dependencies (requirements.txt)

```
# Core
langgraph>=0.2.0
langchain-community>=0.3.0
langchain-ollama>=0.2.0
fastmcp>=0.4.0
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
websockets>=12.0

# Data
pandas>=2.2.0
openpyxl>=3.1.0
ijson>=3.3.0
lxml>=5.3.0

# RAG / Vector
chromadb>=0.5.0
ollama>=0.3.0              # Python SDK for Ollama

# Utilities
pydantic>=2.8.0
python-multipart>=0.0.9   # file upload
aiofiles>=23.2.0
uuid6>=2024.1.1
python-dotenv>=1.0.0
```

---

## 14. Configuration (config.py)

```python
OLLAMA_MODEL = "llama3.1"
OLLAMA_EMBED_MODEL = "nomic-embed-text"
OLLAMA_BASE_URL = "http://localhost:11434"

CHUNK_SIZE = 5000             # rows per chunk
RAG_SIMILARITY_THRESHOLD = 0.75
PATTERN_AUTO_APPLY_THRESHOLD = 0.85

DB_PATH = "data/dataharmonizer.db"
CHROMA_PATH = "data/chroma"
OUTPUT_DIR = "outputs"

MCP_SERVER_PORT = 8001
API_SERVER_PORT = 8000
```

---

## 15. Run Instructions

```bash
# 1. Start Ollama with required models
ollama pull llama3.1
ollama pull nomic-embed-text
ollama serve

# 2. Install dependencies
pip install -r requirements.txt

# 3. Initialize DB + seed default rules + build ChromaDB index
python -m database.setup

# 4. Start MCP server (background)
python mcp_server.py &

# 5. Start REST API (background)
uvicorn api.app:app --port 8000 --reload &

# 6. Start React UI (dev)
cd ui && npm install && npm run dev

# 7. Run pipeline
python main.py --file path/to/data.xlsx --mode batch
python main.py --file path/to/data.csv --mode stream
```

---

## 16. Key Design Decisions

| Decision | Choice | Reason |
|---|---|---|
| RAG for rules lookup | ChromaDB + nomic-embed-text | Rules DB grows over time; semantic search finds relevant rules even with novel field names |
| Semi-parallel agents | LangGraph `Send` API | Validator and Pattern Agent operate on independent dimensions of the data (quality vs novelty); parallelism cuts latency |
| Per-chunk orchestration | LangGraph per chunk | Prevents OOM on 100k+ row files; enables streaming progress updates; allows partial failure recovery |
| Output format | Excel (xlsxwriter) + JSON | Excel for business users; JSON for downstream systems |
| Approved pattern → ChromaDB | Sync on approval | Instant RAG availability; no restart needed |
| Human feedback loop | React approve/reject → SQLite + ChromaDB | Closed loop: human decisions directly improve future agent accuracy |
| SQLite over PostgreSQL | SQLite | Zero-infrastructure local deployment; sufficient for < 10M rows of metadata |

---

## 17. Implementation Phases

### Phase 1 — Core Pipeline (implement first)
1. `database/setup.py` — schema + seed rules
2. `chunker/` — all 4 file type chunkers
3. `agents/state.py` + `agents/orchestrator.py`
4. `agents/classifier.py` + `agents/extractor.py`
5. `mcp_server.py` — `read_file`, `read_file_metadata`
6. `main.py` — batch mode end-to-end test with a CSV

### Phase 2 — Validation + RAG
1. `rag/embeddings.py` + `rag/rules_collection.py`
2. `agents/validator.py`
3. `mcp_server.py` — `query_rules`, `semantic_search_rules`
4. Test: known rule lookup + semantic fallback

### Phase 3 — Pattern Discovery + Tickets
1. `rag/patterns_collection.py`
2. `agents/pattern_agent.py`
3. `mcp_server.py` — `create_ticket`, `get_pending_tickets`, `approve_ticket`
4. `database/tickets.py`

### Phase 4 — Template Agent + Output
1. `agents/template_agent.py`
2. `mcp_server.py` — `list_templates`, `apply_template`, `suggest_template`
3. Output writers (Excel + JSON)

### Phase 5 — REST API + React UI
1. `api/app.py` + routes
2. React: TicketBoard, JobList, TemplateManager
3. SSE streaming for live job progress

### Phase 6 — Streaming Mode + Polish
1. Stream mode in `main.py` (SSE events per chunk)
2. `React StreamingJobMonitor.tsx`
3. Rule editor UI
4. Error handling + retry logic
