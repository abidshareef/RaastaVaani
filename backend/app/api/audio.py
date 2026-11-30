"""Audio upload and voice transcription API route.

Validates upload size and binary audio headers without trusting filename alone.
Never stores raw microphone audio permanently.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import get_settings
from app.database.session import db_session
from app.schemas.api import AudioUploadResponse
from app.voice.selector import VoiceProviderSelector

router = APIRouter(tags=["Audio"])

# Magic byte signatures for common audio containers (WAV, WebM/EBML, OGG, MP3/ID3, MP4/M4A, FLAC)
AUDIO_MAGIC_PREFIXES = (
    b"RIFF",          # WAV
    b"\x1a\x45\xdf\xa3",  # WebM / Matroska
    b"OggS",          # OGG
    b"ID3",           # MP3 with ID3 tag
    b"\xff\xfb",      # MP3 frame
    b"\xff\xf3",      # MP3 frame
    b"fLaC",          # FLAC
)


def _is_valid_audio_bytes(data: bytes) -> bool:
    if len(data) < 8:
        return False
    if any(data.startswith(sig) for sig in AUDIO_MAGIC_PREFIXES):
        return True
    # MP4 / M4A ftyp box at offset 4
    if len(data) >= 12 and data[4:8] == b"ftyp":
        return True
    return False


@router.post("/sessions/{session_id}/audio", response_model=AudioUploadResponse)
async def upload_audio(
    session_id: str,
    audio: UploadFile = File(...),
    language: str = Form(default="en"),
    case_id: Optional[str] = Form(default=None),
    demo_mode: bool = Form(default=False),
    demo_step: Optional[str] = Form(default=None),
) -> AudioUploadResponse:
    settings = get_settings()

    with db_session() as conn:
        exists = conn.execute("SELECT 1 FROM driver_sessions WHERE id = ?", (session_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Session not found.")

    raw_bytes = await audio.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded audio file is empty.")
    if len(raw_bytes) > settings.max_audio_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Audio file exceeds maximum size limit ({settings.max_audio_bytes // (1024 * 1024)} MB).",
        )
    if not _is_valid_audio_bytes(raw_bytes):
        raise HTTPException(
            status_code=400,
            detail="Invalid audio payload. Upload a valid WAV, WebM, OGG, MP3, M4A, or FLAC audio recording.",
        )

    lang = language.strip().lower()
    if lang not in {"en", "hi", "te"}:
        lang = "en"

    selector = VoiceProviderSelector(settings)
    provider = selector.get_stt_provider(explicit_demo=demo_mode)

    try:
        res = provider.transcribe(
            audio_bytes=raw_bytes,
            language=lang,
            mime_type=audio.content_type or "audio/webm",
            demo_step=demo_step,
        )
    except RuntimeError as exc:
        # Graceful fallback response — never pretend demo text is live recognition unless explicitly requested
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        )

    return AudioUploadResponse(
        transcript=res.transcript,
        language=res.language,
        provider=res.provider,
        confidence=res.confidence,
        processing_status="COMPLETED_DEMO" if res.is_demo else "COMPLETED",
        is_demo=res.is_demo,
        warning=res.warning,
    )
