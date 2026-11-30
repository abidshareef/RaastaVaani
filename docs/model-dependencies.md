# RaastaVaani — Voice, Model Dependencies & Fallback Strategy

| Dependency | Primary | Fallback 1 | Final Fallback | Credentials Required? |
| --- | --- | --- | --- | --- |
| Speech-to-Text (ASR) | BHASHINI ULCA API (`hi`, `te`, `en`) | Browser Web Speech API (`SpeechRecognition`) | Deterministic Demo Mode (`DemoVoiceProvider`) | Only for BHASHINI |
| Text-to-Speech (TTS) | BHASHINI ULCA TTS | Browser `window.speechSynthesis` | Text display in UI | Only for BHASHINI |
| Translation (NMT) | BHASHINI ULCA NMT | Local multilingual EN/HI/TE templates | Passthrough | Only for BHASHINI |
| Intent & Entity Extraction | Local deterministic multilingual rules | — | Explicit driver clarification | None (zero external LLM) |
| Persistence | Local SQLite (`raastavaani.db`) | — | Docker named volume | None |
| PDF Generation | Local ReportLab + Noto Indic fonts | — | Built-in Helvetica fallback | None |

## Key Principle
The prototype launches and runs end-to-end with **zero external API keys**. Demo Mode is always explicitly labeled in the UI and API responses and never disguised as live microphone recognition.
