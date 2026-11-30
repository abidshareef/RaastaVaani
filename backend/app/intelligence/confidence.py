"""Field-level confidence classification and confirmation policy.

Engineering thresholds (not claims of measured model accuracy):
- >= 0.90: HIGH
- 0.65 - 0.89: MEDIUM (confirmation required)
- < 0.65: LOW (clarification required)

Critical identifiers (EWB number, existing vehicle, replacement vehicle) ALWAYS
require explicit driver confirmation before workflow execution.
"""

from __future__ import annotations

from app.config import get_settings

CRITICAL_FIELDS = frozenset(
    {
        "ewb_number",
        "existing_vehicle_number",
        "replacement_vehicle_number",
    }
)


def classify_confidence(score: float) -> str:
    settings = get_settings()
    if score >= settings.high_confidence_threshold:
        return "HIGH"
    if score >= settings.medium_confidence_threshold:
        return "MEDIUM"
    return "LOW"


def requires_clarification(field_name: str, score: float) -> bool:
    settings = get_settings()
    return score < settings.medium_confidence_threshold


def requires_confirmation(field_name: str, score: float) -> bool:
    if field_name in CRITICAL_FIELDS:
        return True
    settings = get_settings()
    return score < settings.high_confidence_threshold
