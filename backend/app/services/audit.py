"""Append-only audit logging service."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Optional

from app.database.session import new_uuid, utc_now_iso


def record_audit_event(
    conn: sqlite3.Connection,
    action: str,
    actor: str,
    details: dict[str, Any],
    session_id: Optional[str] = None,
    case_id: Optional[str] = None,
) -> str:
    audit_id = new_uuid()
    conn.execute(
        """
        INSERT INTO audit_logs (id, session_id, case_id, action, actor, details_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (audit_id, session_id, case_id, action, actor, json.dumps(details, ensure_ascii=False), utc_now_iso()),
    )
    return audit_id
