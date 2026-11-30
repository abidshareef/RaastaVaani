"""Domain-specific multilingual intent recognition for Hindi, Telugu, and English."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from app.intelligence.entities import ExtractionOutput, extract_entities, normalize_text

REQUIRED_INTENTS = (
    "REPORT_BREAKDOWN",
    "PROVIDE_VEHICLE_NUMBER",
    "PROVIDE_REPLACEMENT_VEHICLE",
    "PROVIDE_EWB_NUMBER",
    "PROVIDE_LOCATION",
    "PROVIDE_BREAKDOWN_REASON",
    "PROVIDE_REMAINING_DISTANCE",
    "REQUEST_EWB_STATUS",
    "CONFIRM_DETAILS",
    "REJECT_DETAILS",
    "CANCEL_WORKFLOW",
    "UNKNOWN",
)

CANCEL_KEYWORDS = (
    "cancel", "stop", "abort", "quit", "never mind",
    "रद्द", "कैंसल", "रोक", "बंद करो", "radd", "band karo",
    "రద్దు", "ఆపు", "క్యాన్సిల్", "వద్దు",
)

CONFIRM_KEYWORDS = (
    "yes", "confirm", "correct", "approve", "proceed", "looks good", "right", "ok", "okay", "haan", "ha", "ji haan", "sahi hai", "theek hai",
    "हाँ", "हां", "सही है", "पुष्टि", "कन्फर्म", "ठीक है",
    "అవును", "సరిగ్గా", "సరైనవి", "నిర్ధారించు", "ఓకే", "సరే",
)

REJECT_KEYWORDS = (
    "no", "wrong", "edit", "change", "incorrect", "reject", "fix", "galat", "nahi", "nahin", "badalna",
    "नहीं", "गलत", "बदलना", "सुधार",
    "కాదు", "తప్పు", "మార్చు", "సరిచేయి",
)

STATUS_KEYWORDS = (
    "status", "check ewb", "validity", "expiry", "expire", "valid",
    "स्टेटस", "वैधता", "एक्सपायर", "स्थिति",
    "స్టేటస్", "గడువు", "చెల్లుబాటు",
)

BREAKDOWN_KEYWORDS = (
    "breakdown", "broke down", "broken down", "stuck", "stranded", "puncture", "tyre burst", "engine failed", "gearbox", "axle", "failed",
    "खराब", "ब्रेकडाउन", "फंस", "फट गया", "पंचर", "रुक गई", "kharab", "band pad", "gaadi kharab",
    "పాడై", "చెడిపోయింది", "ఆగిపోయింది", "పంక్చర్", "బ్రేక్‌డౌన్", "బ్రేక్డౌన్",
)


@dataclass
class IntentResult:
    intent: str
    intent_confidence: float
    extraction: ExtractionOutput
    source_text: str
    normalized_text: str
    language: str


def recognize_intent(
    text: str,
    language: str = "en",
    expected_field: Optional[str] = None,
    current_state: Optional[str] = None,
    existing_state: Optional[dict[str, Any]] = None,
) -> IntentResult:
    norm = normalize_text(text)
    lower = norm.lower()
    extraction = extract_entities(norm, expected_field=expected_field, existing_state=existing_state)
    entities = extraction.entities

    # 1. Explicit cancellation always takes highest priority
    if any(kw in lower for kw in CANCEL_KEYWORDS):
        return IntentResult("CANCEL_WORKFLOW", 0.96, extraction, text, norm, language)

    # 2. Confirmation / Rejection when awaiting confirmation
    if current_state == "AWAITING_USER_CONFIRMATION":
        if any(kw in lower for kw in REJECT_KEYWORDS):
            return IntentResult("REJECT_DETAILS", 0.94, extraction, text, norm, language)
        if any(kw in lower for kw in CONFIRM_KEYWORDS):
            return IntentResult("CONFIRM_DETAILS", 0.95, extraction, text, norm, language)

    # 3. EWB status inquiry
    if any(kw in lower for kw in STATUS_KEYWORDS) and not any(kw in lower for kw in BREAKDOWN_KEYWORDS):
        return IntentResult("REQUEST_EWB_STATUS", 0.91, extraction, text, norm, language)

    # 4. Breakdown report
    if any(kw in lower for kw in BREAKDOWN_KEYWORDS):
        return IntentResult("REPORT_BREAKDOWN", 0.95, extraction, text, norm, language)

    # 5. Entity-driven intents
    if "ewb_number" in entities:
        return IntentResult("PROVIDE_EWB_NUMBER", 0.94, extraction, text, norm, language)
    if "replacement_vehicle_number" in entities and "existing_vehicle_number" not in entities:
        return IntentResult("PROVIDE_REPLACEMENT_VEHICLE", 0.93, extraction, text, norm, language)
    if "existing_vehicle_number" in entities:
        return IntentResult("PROVIDE_VEHICLE_NUMBER", 0.93, extraction, text, norm, language)
    if "remaining_distance_km" in entities:
        return IntentResult("PROVIDE_REMAINING_DISTANCE", 0.92, extraction, text, norm, language)
    if "breakdown_reason" in entities:
        return IntentResult("PROVIDE_BREAKDOWN_REASON", 0.91, extraction, text, norm, language)
    if "location" in entities:
        return IntentResult("PROVIDE_LOCATION", 0.90, extraction, text, norm, language)

    # 6. General confirm/reject outside confirmation state
    if any(kw == lower or kw in lower.split() for kw in CONFIRM_KEYWORDS):
        return IntentResult("CONFIRM_DETAILS", 0.85, extraction, text, norm, language)
    if any(kw == lower or kw in lower.split() for kw in REJECT_KEYWORDS):
        return IntentResult("REJECT_DETAILS", 0.85, extraction, text, norm, language)

    return IntentResult("UNKNOWN", 0.45, extraction, text, norm, language)
