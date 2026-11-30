"""Conversation message ingestion endpoint."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.database.session import db_session
from app.schemas.api import SendMessageRequest, SendMessageResponse
from app.voice.selector import VoiceProviderSelector
from app.workflows.orchestrator import process_driver_message

router = APIRouter(tags=["Messages"])


@router.post("/sessions/{session_id}/messages", response_model=SendMessageResponse)
def send_message(session_id: str, payload: SendMessageRequest) -> SendMessageResponse:
    cleaned = payload.text.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Message text cannot be empty.")

    lang = payload.language.strip().lower()
    if lang not in {"en", "hi", "te"}:
        lang = "en"

    selector = VoiceProviderSelector()
    provider = payload.input_mode if payload.input_mode in {"browser_voice", "demo_voice", "text"} else selector.active_provider_name()

    with db_session() as conn:
        try:
            result = process_driver_message(
                conn=conn,
                session_id=session_id,
                text=cleaned,
                language=lang,
                input_mode=payload.input_mode,
                voice_provider=provider,
                case_id=payload.case_id,
            )
        except KeyError:
            raise HTTPException(status_code=404, detail="Session not found.")
    return SendMessageResponse(**result)
