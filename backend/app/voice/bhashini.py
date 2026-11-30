"""BHASHINI ULCA voice provider adapter.

Uses documented BHASHINI ULCA Pipeline Config & Compute APIs when credentials
are explicitly supplied via environment variables. Never hardcodes secrets or
invents undocumented endpoints. Gracefully reports unavailable when unconfigured.
"""

from __future__ import annotations

import base64
import logging
from typing import Optional

import httpx

from app.config import Settings, get_settings
from app.voice.interfaces import (
    SpeechToTextProvider,
    SynthesisResult,
    TextToSpeechProvider,
    TranscriptionResult,
    TranslationProvider,
    TranslationResult,
)

logger = logging.getLogger(__name__)

SUPPORTED_BHASHINI_LANGS = {"en": "en", "hi": "hi", "te": "te"}


class BhashiniProvider(SpeechToTextProvider, TextToSpeechProvider, TranslationProvider):
    name = "bhashini"

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()

    def is_available(self) -> bool:
        return bool(
            self._settings.bhashini_api_key
            and self._settings.bhashini_user_id
            and self._settings.bhashini_base_url
        )

    def _headers(self) -> dict[str, str]:
        return {
            "userID": self._settings.bhashini_user_id,
            "ulcaApiKey": self._settings.bhashini_api_key,
            "Content-Type": "application/json",
        }

    def transcribe(
        self,
        audio_bytes: bytes,
        language: str,
        mime_type: str = "audio/webm",
        demo_step: Optional[str] = None,
    ) -> TranscriptionResult:
        if not self.is_available():
            raise RuntimeError("BHASHINI provider is not configured.")

        lang_code = SUPPORTED_BHASHINI_LANGS.get(language, "en")
        encoded_audio = base64.b64encode(audio_bytes).decode("ascii")
        audio_format = "wav" if "wav" in mime_type else "webm"

        payload = {
            "pipelineTasks": [
                {
                    "taskType": "asr",
                    "config": {
                        "language": {"sourceLanguage": lang_code},
                        "audioFormat": audio_format,
                        "samplingRate": 16000,
                    },
                }
            ],
            "inputData": {"audio": [{"audioContent": encoded_audio}]},
        }

        try:
            with httpx.Client(timeout=self._settings.request_timeout_seconds) as client:
                response = client.post(
                    self._settings.bhashini_base_url,
                    headers=self._headers(),
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            logger.warning("BHASHINI ASR call failed: %s", exc)
            raise RuntimeError(f"BHASHINI ASR request failed: {exc}") from exc

        transcript = ""
        pipeline_resp = data.get("pipelineResponse", [])
        if pipeline_resp and isinstance(pipeline_resp, list):
            outputs = pipeline_resp[0].get("output", [])
            if outputs and isinstance(outputs, list):
                transcript = str(outputs[0].get("source", "")).strip()

        if not transcript:
            raise RuntimeError("BHASHINI ASR returned an empty transcript.")

        return TranscriptionResult(
            transcript=transcript,
            normalized_text=" ".join(transcript.split()),
            language=lang_code,
            provider=self.name,
            confidence=None,
            is_demo=False,
        )

    def synthesize(self, text: str, language: str) -> SynthesisResult:
        if not self.is_available():
            raise RuntimeError("BHASHINI provider is not configured.")

        lang_code = SUPPORTED_BHASHINI_LANGS.get(language, "en")
        payload = {
            "pipelineTasks": [
                {
                    "taskType": "tts",
                    "config": {
                        "language": {"sourceLanguage": lang_code},
                        "gender": "female",
                    },
                }
            ],
            "inputData": {"input": [{"source": text}]},
        }
        try:
            with httpx.Client(timeout=self._settings.request_timeout_seconds) as client:
                response = client.post(
                    self._settings.bhashini_base_url,
                    headers=self._headers(),
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            logger.warning("BHASHINI TTS call failed: %s", exc)
            raise RuntimeError(f"BHASHINI TTS request failed: {exc}") from exc

        audio_b64 = None
        pipeline_resp = data.get("pipelineResponse", [])
        if pipeline_resp and isinstance(pipeline_resp, list):
            audio_list = pipeline_resp[0].get("audio", [])
            if audio_list and isinstance(audio_list, list):
                audio_b64 = audio_list[0].get("audioContent")

        return SynthesisResult(
            audio_base64=audio_b64,
            mime_type="audio/wav" if audio_b64 else None,
            provider=self.name,
            use_browser_tts=audio_b64 is None,
            text=text,
            language=lang_code,
        )

    def translate(self, text: str, source: str, target: str) -> TranslationResult:
        if source == target or not self.is_available():
            return TranslationResult(
                translated_text=text,
                source_language=source,
                target_language=target,
                provider=self.name if self.is_available() else "passthrough",
            )
        payload = {
            "pipelineTasks": [
                {
                    "taskType": "translation",
                    "config": {
                        "language": {
                            "sourceLanguage": SUPPORTED_BHASHINI_LANGS.get(source, "en"),
                            "targetLanguage": SUPPORTED_BHASHINI_LANGS.get(target, "en"),
                        }
                    },
                }
            ],
            "inputData": {"input": [{"source": text}]},
        }
        try:
            with httpx.Client(timeout=self._settings.request_timeout_seconds) as client:
                response = client.post(
                    self._settings.bhashini_base_url,
                    headers=self._headers(),
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
            translated = data["pipelineResponse"][0]["output"][0]["target"]
        except Exception as exc:
            logger.warning("BHASHINI translation fallback triggered: %s", exc)
            translated = text

        return TranslationResult(
            translated_text=translated,
            source_language=source,
            target_language=target,
            provider=self.name,
        )
