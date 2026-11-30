"""SQLite database connection management, schema initialization, and helpers.

Uses parameterized SQL queries with UUID primary keys and UTC ISO-8601 timestamps.
"""

from __future__ import annotations

import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app.config import get_settings


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_uuid() -> str:
    return str(uuid.uuid4())


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS driver_sessions (
    id TEXT PRIMARY KEY,
    driver_name TEXT,
    language TEXT NOT NULL DEFAULT 'en',
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    original_text TEXT NOT NULL,
    normalized_text TEXT NOT NULL,
    language TEXT NOT NULL,
    voice_provider TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES driver_sessions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS workflow_cases (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    workflow_type TEXT NOT NULL DEFAULT 'VEHICLE_BREAKDOWN',
    current_state TEXT NOT NULL,
    existing_vehicle_number TEXT,
    replacement_vehicle_number TEXT,
    ewb_number TEXT,
    location TEXT,
    breakdown_reason TEXT,
    remaining_distance_km REAL,
    consignment_reference TEXT,
    field_confidence_json TEXT NOT NULL DEFAULT '{}',
    confirmed_fields_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES driver_sessions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS workflow_events (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    previous_state TEXT NOT NULL,
    next_state TEXT NOT NULL,
    event_type TEXT NOT NULL,
    event_payload_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (case_id) REFERENCES workflow_cases(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS demo_ewb_records (
    id TEXT PRIMARY KEY,
    ewb_number TEXT NOT NULL UNIQUE,
    vehicle_number TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_until TEXT NOT NULL,
    remaining_distance_km REAL NOT NULL,
    demo_status TEXT NOT NULL DEFAULT 'ACTIVE_DEMO',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS simulation_transactions (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL UNIQUE,
    transaction_type TEXT NOT NULL,
    status TEXT NOT NULL,
    request_payload_json TEXT NOT NULL,
    response_payload_json TEXT NOT NULL,
    report_path TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (case_id) REFERENCES workflow_cases(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY,
    session_id TEXT,
    case_id TEXT,
    action TEXT NOT NULL,
    actor TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_conversations_session ON conversations(session_id, created_at);
CREATE INDEX IF NOT EXISTS idx_workflow_cases_session ON workflow_cases(session_id);
CREATE INDEX IF NOT EXISTS idx_workflow_cases_state ON workflow_cases(current_state);
CREATE INDEX IF NOT EXISTS idx_workflow_cases_ewb ON workflow_cases(ewb_number);
CREATE INDEX IF NOT EXISTS idx_workflow_events_case ON workflow_events(case_id, created_at);
CREATE INDEX IF NOT EXISTS idx_demo_ewb_number ON demo_ewb_records(ewb_number);
CREATE INDEX IF NOT EXISTS idx_sim_tx_case ON simulation_transactions(case_id);
CREATE INDEX IF NOT EXISTS idx_sim_tx_idempotency ON simulation_transactions(idempotency_key);
CREATE INDEX IF NOT EXISTS idx_audit_logs_case ON audit_logs(case_id, created_at);
CREATE INDEX IF NOT EXISTS idx_audit_logs_session ON audit_logs(session_id, created_at);
"""


def get_db_path() -> Path:
    settings = get_settings()
    path = settings.sqlite_path
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    return path


def connect_db() -> sqlite3.Connection:
    path = get_db_path()
    conn = sqlite3.connect(str(path), check_same_thread=False, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    conn = connect_db()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with db_session() as conn:
        conn.executescript(SCHEMA_SQL)


def check_db_health() -> bool:
    try:
        with db_session() as conn:
            row = conn.execute("SELECT 1 AS ok").fetchone()
            return bool(row and row["ok"] == 1)
    except Exception:
        return False
