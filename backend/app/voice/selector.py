"""Voice provider selector enforcing priority: BHASHINI -> Browser Fallback -> Demo Mode."""

from __future__ import annotations

from typing import Optional

from app.config import Settings, get_settings
from app.voice.bhashini import BhashiniProvider
from app.voice.browser_fallback import BrowserFallbackProvider, DemoVoiceProvider
from app.voice.interfaces import SpeechToTextProvider


class VoiceProviderSelector:
    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()
        self.bhashini = BhashiniProvider(self._settings)
        self.browser = BrowserFallbackProvider(self._settings)
        self.demo = DemoVoiceProvider(self._settings)

    def active_provider_name(self) -> str:
        pref = self._settings.voice_provider
        if pref == "bhashini" and self.bhashini.is_available():
            return self.bhashini.name
        if pref == "browser" and self.browser.is_available():
            return self.browser.name
        if pref == "demo" and self.demo.is_available():
            return self.demo.name
        # Auto priority: BHASHINI -> Browser -> Demo
        if self.bhashini.is_available():
            return self.bhashini.name
        if self.browser.is_available():
            return self.browser.name
        if self.demo.is_available():
            return self.demo.name
        return "unavailable"

    def get_stt_provider(self, explicit_demo: bool = False) -> SpeechToTextProvider:
        if explicit_demo and self.demo.is_available():
            return self.demo
        pref = self._settings.voice_provider
        if pref == "bhashini" and self.bhashini.is_available():
            return self.bhashini
        if pref == "demo" and self.demo.is_available():
            return self.demo
        if self.bhashini.is_available():
            return self.bhashini
        if self.browser.is_available():
            return self.browser
        if self.demo.is_available():
            return self.demo
        raise RuntimeError("No voice provider is currently enabled.")

    def capabilities(self) -> dict:
        return {
            "active_provider": self.active_provider_name(),
            "providers": {
                "bhashini": {
                    "available": self.bhashini.is_available(),
                    "requires_credentials": True,
                },
                "browser_fallback": {
                    "available": self.browser.is_available(),
                    "requires_credentials": False,
                },
                "demo_mode": {
                    "available": self.demo.is_available(),
                    "requires_credentials": False,
                },
            },
        }
