"""
Initialise SQLite schema and seed default validation rules.
Run once: python -m database.setup
Migration-safe: adds columns if DB already exists.
"""
import sqlite3
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import DB_PATH

DDL = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS rules (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    field_pattern   TEXT NOT NULL,
    error_type      TEXT NOT NULL,
    description     TEXT NOT NULL,
    example_raw     TEXT,
    example_fixed   TEXT,
    created_by      TEXT DEFAULT 'system',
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
    description TEXT,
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

# Migration: add new columns to existing tables without losing data
MIGRATIONS = [
    "ALTER TABLE rules ADD COLUMN description TEXT",
    "ALTER TABLE rules ADD COLUMN created_by TEXT DEFAULT 'system'",
    "ALTER TABLE templates ADD COLUMN description TEXT",
]

# ── Intelligence-driven seed rules ─────────────────────────────────────────
# (field_pattern, error_type, description, example_raw, example_fixed)
SEED_RULES = [
    (
        ".*",
        "missing",
        "The value is empty, null, or a placeholder like 'N/A', 'none', 'null', '-'. "
        "Flag this cell so a human can review it, unless the field is optional.",
        "",
        "MISSING",
    ),
    (
        ".*email.*",
        "format_error",
        "An email address must contain exactly one '@' symbol followed by a domain with at least one dot. "
        "Common typos include missing '@', spaces, double dots, or missing TLD. "
        "Try to correct obvious typos (e.g. 'user@gmial.com' → 'user@gmail.com'). "
        "If uncorrectable, flag for human review.",
        "john.doe @company.com",
        "john.doe@company.com",
    ),
    (
        ".*phone.*|.*mobile.*|.*contact.*",
        "format_error",
        "A phone number should contain only digits, spaces, hyphens, parentheses, and a leading '+' for country codes. "
        "Remove all formatting characters (spaces, dashes, dots, parentheses) and keep only digits and the leading '+'. "
        "Handle international formats, extensions, and country codes intelligently.",
        "(123) 456-7890 ext. 22",
        "+11234567890",
    ),
    (
        ".*date.*|.*dob.*|.*birth.*|.*hired.*|.*joined.*|.*created.*",
        "format_error",
        "Dates must be normalised to ISO 8601 format: YYYY-MM-DD. "
        "Handle any input format including: month abbreviations (Jan, Feb), full month names even with typos "
        "(Januray, Febrary, Marck), slash/hyphen/dot/space separators, two-digit years, "
        "ordinal dates (1st Jan 2024), Excel date serial numbers, and mixed locale formats. "
        "Example transformations: 'Jan-2024' → '2024-01-01', 'janury 2026' → '2026-01-01', "
        "'01/15/24' → '2024-01-15', '15.01.2024' → '2024-01-15'.",
        "janury-2026",
        "2026-01-01",
    ),
    (
        ".*salary.*|.*wage.*|.*pay.*|.*income.*|.*revenue.*|.*price.*|.*amount.*|.*cost.*|.*fee.*",
        "type_error",
        "Monetary and numeric values must be plain numbers (float). "
        "Remove any currency symbols ($, €, £, ¥, ₹), thousand separators (commas), whitespace, "
        "and trailing letters (e.g. '1.5M' → 1500000). Handle shorthand like K (thousands) and M (millions). "
        "Negative values in parentheses like (500) should become -500.",
        "$1,200.50",
        "1200.5",
    ),
    (
        ".*percent.*|.*rate.*|.*ratio.*",
        "type_error",
        "Percentage values must be converted to a decimal fraction between 0 and 1. "
        "Remove the '%' symbol and divide by 100. Handle values already expressed as decimals (0.75 stays 0.75). "
        "Handle strings like '75%', '75.5 %', or '0.75'.",
        "75%",
        "0.75",
    ),
    (
        ".*age.*|.*years.*",
        "range_error",
        "Age must be a positive integer between 0 and 120. "
        "If the value is outside this range, flag it for human review. "
        "Remove any non-numeric characters and round floats to integers.",
        "200",
        "__FLAG__",
    ),
    (
        ".*id.*|.*code.*|.*ref.*|.*number.*",
        "missing",
        "Identifier fields are mandatory. If this value is missing or empty, "
        "skip the entire row as it cannot be processed without a unique identifier.",
        "",
        "__SKIP_ROW__",
    ),
    (
        ".*name.*|.*title.*|.*label.*",
        "missing",
        "Name fields are important but not always available. "
        "If the value is missing, replace with 'UNKNOWN' as a placeholder. "
        "Remove excessive whitespace and normalise capitalisation to Title Case.",
        "",
        "UNKNOWN",
    ),
    (
        ".*zip.*|.*postal.*|.*pincode.*",
        "format_error",
        "Postal codes vary by country. Normalise by removing extra spaces. "
        "For US ZIP codes ensure 5 digits (pad with leading zeros if needed). "
        "For UK postcodes ensure uppercase with a space before the last 3 characters. "
        "Preserve the original format if the country cannot be determined.",
        "10001-0001",
        "10001",
    ),
]

# ── Intelligence-driven seed templates ─────────────────────────────────────
# (name, description, schema_json)
SEED_TEMPLATES = [
    (
        "employee_standard",
        "Standard employee record used by HR systems. Contains personal and employment details for each staff member.",
        '{"employee_id": {"description": "Unique identifier for the employee, such as an employee number or HR system ID", "required": true}, '
        '"full_name": {"description": "Full legal name of the employee in First Last format", "required": true}, '
        '"email": {"description": "Corporate email address of the employee", "required": true}, '
        '"department": {"description": "Department or business unit the employee belongs to", "required": false}, '
        '"salary": {"description": "Annual gross salary as a numeric value in the local currency", "required": false}, '
        '"hire_date": {"description": "The date the employee joined the company in YYYY-MM-DD format", "required": false}}',
    ),
    (
        "product_catalog",
        "Product listing record for e-commerce or inventory systems. Describes each product sold or stocked.",
        '{"product_id": {"description": "Unique SKU or product code that identifies this item", "required": true}, '
        '"product_name": {"description": "Human-readable name of the product as it appears in the store", "required": true}, '
        '"category": {"description": "Product category or department (e.g. Electronics, Clothing, Food)", "required": false}, '
        '"price": {"description": "Retail price of the product as a numeric value", "required": true}, '
        '"quantity": {"description": "Number of units available in stock", "required": false}}',
    ),
    (
        "sales_transaction",
        "Record of a single sales transaction. Used for revenue reporting and customer analytics.",
        '{"transaction_id": {"description": "Unique identifier for this sale or order", "required": true}, '
        '"date": {"description": "Date the transaction occurred in YYYY-MM-DD format", "required": true}, '
        '"customer_id": {"description": "Identifier linking this sale to a customer record", "required": true}, '
        '"amount": {"description": "Total monetary value of the transaction", "required": true}, '
        '"status": {"description": "Current state of the transaction: completed, pending, refunded, or cancelled", "required": false}}',
    ),
]


def _run_migrations(conn: sqlite3.Connection) -> None:
    for sql in MIGRATIONS:
        try:
            conn.execute(sql)
        except sqlite3.OperationalError:
            pass  # column already exists


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(DDL)
    _run_migrations(conn)

    cur = conn.cursor()

    # Seed rules — only if table is empty or all rows lack descriptions
    cur.execute("SELECT COUNT(*) FROM rules WHERE description IS NOT NULL AND description != ''")
    if cur.fetchone()[0] == 0:
        # Clear old formula-based rules before seeding intelligent ones
        cur.execute("DELETE FROM rules")
        cur.executemany(
            "INSERT INTO rules (field_pattern, error_type, description, example_raw, example_fixed) "
            "VALUES (?,?,?,?,?)",
            SEED_RULES,
        )
        print(f"  Seeded {len(SEED_RULES)} intelligence-driven rules.")

    # Seed templates
    cur.execute("SELECT COUNT(*) FROM templates")
    if cur.fetchone()[0] == 0:
        rows = [(str(uuid.uuid4()), name, desc, schema) for name, desc, schema in SEED_TEMPLATES]
        cur.executemany(
            "INSERT INTO templates (id, name, description, schema_json) VALUES (?,?,?,?)", rows
        )
        print(f"  Seeded {len(SEED_TEMPLATES)} default templates.")

    conn.commit()
    conn.close()
    print(f"Database initialised at {DB_PATH}")


if __name__ == "__main__":
    init_db()
