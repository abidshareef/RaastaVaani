"""Provider-independent voice interfaces for STT, TTS, and Translation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class TranscriptionResult:
    transcript: str
    normalized_text: str
    language: str
    provider: str
    confidence: Optional[float]
    is_demo: bool = False
    warning: Optional[str] = None


@dataclass
class SynthesisResult:
    audio_base64: Optional[str]
    mime_type: Optional[str]
    provider: str
    use_browser_tts: bool = False
    text: str = ""
    language: str = "en"


@dataclass
class TranslationResult:
    translated_text: str
    source_language: str
    target_language: str
    provider: str


class SpeechToTextProvider(ABC):
    name: str

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if this provider is configured and usable."""

    @abstractmethod
    def transcribe(
        self,
        audio_bytes: bytes,
        language: str,
        mime_type: str = "audio/webm",
        demo_step: Optional[str] = None,
    ) -> TranscriptionResult:
        """Transcribe audio bytes into text."""


class TextToSpeechProvider(ABC):
    name: str

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if this provider is configured and usable."""

    @abstractmethod
    def synthesize(self, text: str, language: str) -> SynthesisResult:
        """Synthesize text into audio or browser-TTS directive."""


class TranslationProvider(ABC):
    name: str

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if this provider is configured and usable."""

    @abstractmethod
    def translate(self, text: str, source: str, target: str) -> TranslationResult:
        """Translate text between supported languages."""
