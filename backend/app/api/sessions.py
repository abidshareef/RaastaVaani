"""Session and breakdown workflow initiation API routes."""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException

from app.database.session import db_session, new_uuid, utc_now_iso
from app.schemas.api import (
    CreateSessionRequest,
    CreateSessionResponse,
    StartBreakdownRequest,
    StartBreakdownResponse,
)
from app.services.audit import record_audit_event
from app.workflows.orchestrator import start_breakdown_workflow

router = APIRouter(tags=["Sessions"])

SUPPORTED_LANGS = {"en", "hi", "te"}


@router.post("/sessions", response_model=CreateSessionResponse, status_code=201)
def create_session(payload: CreateSessionRequest) -> CreateSessionResponse:
    lang = payload.language.strip().lower()
    if lang not in SUPPORTED_LANGS:
        raise HTTPException(status_code=400, detail="Unsupported language. Choose 'en', 'hi', or 'te'.")

    session_id = new_uuid()
    now = utc_now_iso()
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO driver_sessions (id, driver_name, language, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session_id, payload.driver_name, lang, "ACTIVE", now, now),
        )
        record_audit_event(
            conn,
            action="SESSION_CREATED",
            actor="driver",
            details={"language": lang, "driver_name": payload.driver_name},
            session_id=session_id,
        )

    return CreateSessionResponse(
        session_id=session_id,
        status="ACTIVE",
        language=lang,
        driver_name=payload.driver_name,
        created_at=now,
    )


@router.get("/sessions/{session_id}")
def get_session(session_id: str) -> dict:
    with db_session() as conn:
        s_row = conn.execute("SELECT * FROM driver_sessions WHERE id = ?", (session_id,)).fetchone()
        if not s_row:
            raise HTTPException(status_code=404, detail="Session not found.")

        cases = conn.execute(
            "SELECT * FROM workflow_cases WHERE session_id = ? ORDER BY created_at DESC",
            (session_id,),
        ).fetchall()
        messages = conn.execute(
            "SELECT * FROM conversations WHERE session_id = ? ORDER BY created_at ASC",
            (session_id,),
        ).fetchall()

        active_case = None
        if cases:
            c = dict(cases[0])
            c["field_confidence"] = json.loads(c.pop("field_confidence_json") or "{}")
            c["confirmed_fields"] = json.loads(c.pop("confirmed_fields_json") or "{}")
            active_case = c

        return {
            "session": dict(s_row),
            "active_workflow": active_case,
            "conversation_history": [dict(m) for m in messages],
        }


@router.post("/sessions/{session_id}/workflows/breakdown", response_model=StartBreakdownResponse, status_code=201)
def start_breakdown(session_id: str, payload: StartBreakdownRequest = StartBreakdownRequest()) -> StartBreakdownResponse:
    with db_session() as conn:
        try:
            res = start_breakdown_workflow(conn, session_id=session_id, consignment_reference=payload.consignment_reference)
        except KeyError:
            raise HTTPException(status_code=404, detail="Session not found.")
    return StartBreakdownResponse(**res)
