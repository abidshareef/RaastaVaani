"""RaastaVaani FastAPI application entrypoint."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import audio, fleet, messages, reports, sessions, workflows
from app.config import get_settings
from app.database.seed import seed_demo_data
from app.database.session import check_db_health, init_db
from app.schemas.api import HealthResponse
from app.voice.selector import VoiceProviderSelector

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("raastavaani")

settings = get_settings()

app = FastAPI(
    title="RaastaVaani API",
    description=(
        "Multilingual voice-first logistics workflow assistant (Round 2 Prototype). "
        "All GST / E-Way Bill actions are strictly SIMULATED and NOT submitted to GSTN."
    ),
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()] or ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    seed_demo_data()
    logger.info("RaastaVaani backend initialized (voice_provider=%s)", VoiceProviderSelector().active_provider_name())


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred. Please try again."},
    )


def _health_payload() -> HealthResponse:
    db_ok = check_db_health()
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        version=settings.app_version,
        database="connected" if db_ok else "error",
        voice_provider=VoiceProviderSelector().active_provider_name(),
    )


@app.get("/health", response_model=HealthResponse, tags=["System"])
def root_health() -> HealthResponse:
    return _health_payload()


@app.get(f"{settings.api_prefix}/health", response_model=HealthResponse, tags=["System"])
def api_health() -> HealthResponse:
    return _health_payload()


@app.get(f"{settings.api_prefix}/capabilities", tags=["System"])
def get_capabilities() -> dict:
    selector = VoiceProviderSelector()
    voice_caps = selector.capabilities()
    return {
        "supported_languages": [
            {"code": "en", "name": "English", "native_name": "English"},
            {"code": "hi", "name": "Hindi", "native_name": "हिन्दी"},
            {"code": "te", "name": "Telugu", "native_name": "తెలుగు"},
        ],
        "voice": voice_caps,
        "demo_mode_enabled": get_settings().enable_demo_mode,
        "available_workflows": ["VEHICLE_BREAKDOWN"],
        "supported_output_formats": ["json", "pdf"],
        "gst_mode": "SIMULATED_ONLY",
    }


app.include_router(sessions.router, prefix=settings.api_prefix)
app.include_router(messages.router, prefix=settings.api_prefix)
app.include_router(audio.router, prefix=settings.api_prefix)
app.include_router(workflows.router, prefix=settings.api_prefix)
app.include_router(fleet.router, prefix=settings.api_prefix)
app.include_router(reports.router, prefix=settings.api_prefix)
