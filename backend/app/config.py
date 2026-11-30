"""Application configuration loaded from environment variables with safe defaults.

The application must start cleanly with no .env file and no external API keys.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    app_name: str = "RaastaVaani"
    app_version: str = "2.0.0"
    api_prefix: str = "/api/v1"
    voice_provider: str = os.getenv("VOICE_PROVIDER", "auto").strip().lower()
    bhashini_api_key: str = os.getenv("BHASHINI_API_KEY", "").strip()
    bhashini_user_id: str = os.getenv("BHASHINI_USER_ID", "").strip()
    bhashini_base_url: str = os.getenv("BHASHINI_BASE_URL", "").strip()
    bhashini_pipeline_id: str = os.getenv("BHASHINI_PIPELINE_ID", "").strip()
    enable_browser_fallback: bool = _env_bool("ENABLE_BROWSER_FALLBACK", True)
    enable_demo_mode: bool = _env_bool("ENABLE_DEMO_MODE", True)
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./data/raastavaani.db").strip()
    reports_dir: str = os.getenv("REPORTS_DIR", "./data/reports").strip()
    high_confidence_threshold: float = _env_float("HIGH_CONFIDENCE_THRESHOLD", 0.90)
    medium_confidence_threshold: float = _env_float("MEDIUM_CONFIDENCE_THRESHOLD", 0.65)
    max_audio_bytes: int = _env_int("MAX_AUDIO_BYTES", 10 * 1024 * 1024)
    request_timeout_seconds: float = _env_float("REQUEST_TIMEOUT_SECONDS", 12.0)
    cors_origins: str = os.getenv("CORS_ORIGINS", "*").strip()

    @property
    def sqlite_path(self) -> Path:
        raw = self.database_url
        if raw.startswith("sqlite:///"):
            path_str = raw[len("sqlite:///") :]
        elif raw.startswith("sqlite://"):
            path_str = raw[len("sqlite://") :]
        else:
            path_str = raw
        if path_str == ":memory:":
            return Path(":memory:")
        return Path(path_str)

    @property
    def reports_path(self) -> Path:
        return Path(self.reports_dir)


def get_settings() -> Settings:
    """Return fresh settings reflecting current environment variables."""
    return Settings(
        voice_provider=os.getenv("VOICE_PROVIDER", "auto").strip().lower(),
        bhashini_api_key=os.getenv("BHASHINI_API_KEY", "").strip(),
        bhashini_user_id=os.getenv("BHASHINI_USER_ID", "").strip(),
        bhashini_base_url=os.getenv("BHASHINI_BASE_URL", "").strip(),
        bhashini_pipeline_id=os.getenv("BHASHINI_PIPELINE_ID", "").strip(),
        enable_browser_fallback=_env_bool("ENABLE_BROWSER_FALLBACK", True),
        enable_demo_mode=_env_bool("ENABLE_DEMO_MODE", True),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./data/raastavaani.db").strip(),
        reports_dir=os.getenv("REPORTS_DIR", "./data/reports").strip(),
        high_confidence_threshold=_env_float("HIGH_CONFIDENCE_THRESHOLD", 0.90),
        medium_confidence_threshold=_env_float("MEDIUM_CONFIDENCE_THRESHOLD", 0.65),
        max_audio_bytes=_env_int("MAX_AUDIO_BYTES", 10 * 1024 * 1024),
        request_timeout_seconds=_env_float("REQUEST_TIMEOUT_SECONDS", 12.0),
        cors_origins=os.getenv("CORS_ORIGINS", "*").strip(),
    )
