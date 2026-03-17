"""
Initialise SQLite schema and seed default validation rules.
Run once: python -m database.setup
"""
import sqlite3
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import DB_PATH

DDL = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS rules (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    field_pattern   TEXT NOT NULL,
    error_type      TEXT NOT NULL,
    strategy        TEXT NOT NULL,
    transform_expr  TEXT,
    default_value   TEXT,
    example_raw     TEXT,
    example_fixed   TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS patterns (
    id                   TEXT PRIMARY KEY,
    pattern_regex        TEXT NOT NULL,
    transformation       TEXT NOT NULL,
    transform_expr       TEXT,
    status               TEXT DEFAULT 'approved',
    confidence_threshold REAL DEFAULT 0.85,
    approved_at          TIMESTAMP,
    approved_by          TEXT DEFAULT 'human'
);

CREATE TABLE IF NOT EXISTS suggestion_tickets (
    id                  TEXT PRIMARY KEY,
    job_id              TEXT,
    raw_value           TEXT NOT NULL,
    suggested_value     TEXT NOT NULL,
    pattern_description TEXT,
    confidence          REAL,
    status              TEXT DEFAULT 'pending',
    human_comment       TEXT,
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at         TIMESTAMP
);

CREATE TABLE IF NOT EXISTS templates (
    id          TEXT PRIMARY KEY,
    name        TEXT UNIQUE NOT NULL,
    schema_json TEXT NOT NULL,
    status      TEXT DEFAULT 'approved',
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS jobs (
    id                TEXT PRIMARY KEY,
    file_path         TEXT NOT NULL,
    mode              TEXT NOT NULL,
    status            TEXT DEFAULT 'queued',
    total_chunks      INTEGER,
    processed_chunks  INTEGER DEFAULT 0,
    total_rows        INTEGER,
    processed_rows    INTEGER DEFAULT 0,
    tickets_created   INTEGER DEFAULT 0,
    output_path       TEXT,
    error_message     TEXT,
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at      TIMESTAMP
);
"""

SEED_RULES = [
    # (field_pattern, error_type, strategy, transform_expr, default_value, example_raw, example_fixed)
    (".*",          "missing",     "flag",         None,                                  None,   "",        "MISSING"),
    (".*email.*",   "format_error","flag",          None,                                  None,   "user@",   "flag for review"),
    (".*phone.*",   "format_error","transform",    "re.sub(r'[^0-9+]', '', v)",            None,   "(123) 456-7890", "1234567890"),
    (".*date.*",    "format_error","transform",    "pd.to_datetime(v, errors='coerce').strftime('%Y-%m-%d') if pd.notnull(pd.to_datetime(v, errors='coerce')) else None", None, "Jan-2024", "2024-01-01"),
    (".*salary.*",  "type_error",  "transform",    "str(float(str(v).replace('$','').replace(',','').strip()))", None, "$1,200.50", "1200.5"),
    (".*age.*",     "range_error", "flag",          None,                                  None,   "200",     "flag for review"),
    (".*id.*",      "missing",     "skip_row",      None,                                  None,   "",        "skip row"),
    (".*name.*",    "missing",     "fill_default",  None,                                  "UNKNOWN", "",     "UNKNOWN"),
    (".*amount.*",  "type_error",  "transform",    "str(float(str(v).replace(',','').strip()))", None, "1,500", "1500.0"),
    (".*percent.*", "type_error",  "transform",    "str(float(str(v).replace('%','').strip())/100)", None, "75%", "0.75"),
]

SEED_TEMPLATES = [
    (
        "employee_standard",
        '{"employee_id": {"type": "string", "required": true}, '
        '"full_name": {"type": "string", "required": true}, '
        '"email": {"type": "string", "required": true}, '
        '"department": {"type": "string", "required": false}, '
        '"salary": {"type": "float", "required": false}, '
        '"hire_date": {"type": "date", "required": false}}',
    ),
    (
        "product_catalog",
        '{"product_id": {"type": "string", "required": true}, '
        '"product_name": {"type": "string", "required": true}, '
        '"category": {"type": "string", "required": false}, '
        '"price": {"type": "float", "required": true}, '
        '"quantity": {"type": "integer", "required": false}}',
    ),
    (
        "sales_transaction",
        '{"transaction_id": {"type": "string", "required": true}, '
        '"date": {"type": "date", "required": true}, '
        '"customer_id": {"type": "string", "required": true}, '
        '"amount": {"type": "float", "required": true}, '
        '"status": {"type": "string", "required": false}}',
    ),
]


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(DDL)

    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM rules")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO rules (field_pattern, error_type, strategy, transform_expr, "
            "default_value, example_raw, example_fixed) VALUES (?,?,?,?,?,?,?)",
            SEED_RULES,
        )
        print(f"  Seeded {len(SEED_RULES)} default rules.")

    cur.execute("SELECT COUNT(*) FROM templates")
    if cur.fetchone()[0] == 0:
        import uuid
        rows = [(str(uuid.uuid4()), name, schema) for name, schema in SEED_TEMPLATES]
        cur.executemany("INSERT INTO templates (id, name, schema_json) VALUES (?,?,?)", rows)
        print(f"  Seeded {len(SEED_TEMPLATES)} default templates.")

    conn.commit()
    conn.close()
    print(f"Database initialised at {DB_PATH}")


if __name__ == "__main__":
    init_db()
