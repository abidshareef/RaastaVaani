"""Browser-native speech fallback provider and deterministic demo voice provider."""

from __future__ import annotations

from typing import Optional

from app.config import Settings, get_settings
from app.voice.interfaces import (
    SpeechToTextProvider,
    SynthesisResult,
    TextToSpeechProvider,
    TranscriptionResult,
    TranslationProvider,
    TranslationResult,
)


class BrowserFallbackProvider(SpeechToTextProvider, TextToSpeechProvider, TranslationProvider):
    """Coordinates browser Web Speech API (SpeechRecognition & SpeechSynthesis).

    When audio is uploaded to the backend while BHASHINI is unavailable, this
    provider does not fabricate live microphone transcripts; instead it signals
    the frontend to use browser SpeechRecognition or explicit Demo Mode.
    """

    name = "browser_fallback"

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()

    def is_available(self) -> bool:
        return bool(self._settings.enable_browser_fallback)

    def transcribe(
        self,
        audio_bytes: bytes,
        language: str,
        mime_type: str = "audio/webm",
        demo_step: Optional[str] = None,
    ) -> TranscriptionResult:
        raise RuntimeError(
            "Server-side ASR (BHASHINI) is not configured. Use browser live voice recognition, manual text input, or explicit Demo Mode."
        )

    def synthesize(self, text: str, language: str) -> SynthesisResult:
        return SynthesisResult(
            audio_base64=None,
            mime_type=None,
            provider=self.name,
            use_browser_tts=True,
            text=text,
            language=language,
        )

    def translate(self, text: str, source: str, target: str) -> TranslationResult:
        return TranslationResult(
            translated_text=text,
            source_language=source,
            target_language=target,
            provider=self.name,
        )


DEMO_UTTERANCES: dict[str, dict[str, str]] = {
    "en": {
        "report_breakdown": "My truck broke down near Kamareddy toll plaza due to tyre puncture",
        "existing_vehicle_number": "My vehicle number is TS09 AB 1234",
        "replacement_vehicle_number": "Shifting cargo to replacement truck TS08 CD 5678",
        "ewb_number": "E-Way Bill number is 123456789012",
        "location": "Near Kamareddy toll plaza on NH-44",
        "breakdown_reason": "Tyre puncture",
        "remaining_distance_km": "Remaining distance is 180 km",
        "confirm": "Yes, confirm all details",
    },
    "hi": {
        "report_breakdown": "मेरी गाड़ी कामारेड्डी टोल के पास खराब हो गई है, टायर फट गया है",
        "existing_vehicle_number": "मेरी गाड़ी का नंबर TS09 AB 1234 है",
        "replacement_vehicle_number": "दूसरी गाड़ी का नंबर TS08 CD 5678 है",
        "ewb_number": "ई-वे बिल नंबर 123456789012 है",
        "location": "कामारेड्डी टोल प्लाजा, NH-44 के पास",
        "breakdown_reason": "टायर पंचर हो गया है",
        "remaining_distance_km": "बाकी दूरी 180 किमी है",
        "confirm": "हाँ, सब सही है",
    },
    "te": {
        "report_breakdown": "నా లారీ కామారెడ్డి టోల్ ప్లాజా దగ్గర పాడైపోయింది, టైర్ పంక్చర్ అయింది",
        "existing_vehicle_number": "నా వాహనం నంబర్ TS09 AB 1234",
        "replacement_vehicle_number": "కొత్త వాహనం నంబర్ TS08 CD 5678",
        "ewb_number": "ఈ-వే బిల్ నంబర్ 123456789012",
        "location": "కామారెడ్డి టోల్ ప్లాజా దగ్గర, NH-44",
        "breakdown_reason": "టైర్ పంక్చర్",
        "remaining_distance_km": "మిగిలిన దూరం 180 కిమీ",
        "confirm": "అవును, వివరాలు సరైనవి",
    },
}


class DemoVoiceProvider(SpeechToTextProvider, TextToSpeechProvider, TranslationProvider):
    """Deterministic demo voice provider.

    Clearly marks output with is_demo=True so the UI never pretends demo text
    is live microphone recognition.
    """

    name = "demo_mode"

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()

    def is_available(self) -> bool:
        return bool(self._settings.enable_demo_mode)

    def transcribe(
        self,
        audio_bytes: bytes,
        language: str,
        mime_type: str = "audio/webm",
        demo_step: Optional[str] = None,
    ) -> TranscriptionResult:
        lang = language if language in DEMO_UTTERANCES else "en"
        step = demo_step if demo_step in DEMO_UTTERANCES[lang] else "report_breakdown"
        text = DEMO_UTTERANCES[lang][step]
        return TranscriptionResult(
            transcript=text,
            normalized_text=" ".join(text.split()),
            language=lang,
            provider=self.name,
            confidence=0.95,
            is_demo=True,
            warning="DEMO MODE: Deterministic sample transcript used because live server ASR is unconfigured.",
        )

    def synthesize(self, text: str, language: str) -> SynthesisResult:
        return SynthesisResult(
            audio_base64=None,
            mime_type=None,
            provider=self.name,
            use_browser_tts=True,
            text=text,
            language=language,
        )

    def translate(self, text: str, source: str, target: str) -> TranslationResult:
        return TranslationResult(
            translated_text=text,
            source_language=source,
            target_language=target,
            provider=self.name,
        )
