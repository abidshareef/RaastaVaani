"""Deterministic domain validation engine for RaastaVaani.

AI interprets speech; deterministic application logic validates every critical
identifier and operational rule before human confirmation and simulation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional

from app.intelligence.confidence import CRITICAL_FIELDS, requires_clarification

# Extensible Indian registration format validators:
# 1. Standard state format: e.g. TS09AB1234, DL1CAB1234, AP28C1234, MH121234
# 2. Bharat (BH) series: e.g. 22BH1234AA
INDIAN_STATE_PLATE_RE = re.compile(r"^[A-Z]{2}\d{1,2}[A-Z]{0,3}\d{4}$")
BHARAT_SERIES_PLATE_RE = re.compile(r"^\d{2}BH\d{4}[A-Z]{1,2}$")
EWB_RE = re.compile(r"^\d{12}$")

VALID_BREAKDOWN_REASONS = frozenset(
    {
        "mechanical_failure",
        "accident",
        "tyre_damage",
        "engine_issue",
        "traffic_delay",
        "natural_calamity",
        "other",
    }
)

REQUIRED_WORKFLOW_FIELDS = (
    "existing_vehicle_number",
    "replacement_vehicle_number",
    "ewb_number",
    "location",
    "breakdown_reason",
    "remaining_distance_km",
)


@dataclass
class ValidationErrorItem:
    field: str
    code: str
    message: str


@dataclass
class ValidationResult:
    valid: bool
    errors: list[ValidationErrorItem] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    missing_fields: list[str] = field(default_factory=list)
    uncertain_fields: list[str] = field(default_factory=list)
    requires_confirmation: bool = True


def normalize_vehicle_number(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", value.upper().strip())


def is_valid_indian_vehicle_number(value: Optional[str]) -> bool:
    if not value:
        return False
    norm = normalize_vehicle_number(value)
    return bool(INDIAN_STATE_PLATE_RE.match(norm) or BHARAT_SERIES_PLATE_RE.match(norm))


def is_valid_ewb_number(value: Optional[str]) -> bool:
    if not value:
        return False
    digits = re.sub(r"\D", "", value.strip())
    return bool(EWB_RE.match(digits))


def validate_case_fields(
    case_data: dict[str, Any],
    field_confidence: dict[str, float],
    confirmed_fields: dict[str, bool],
) -> ValidationResult:
    errors: list[ValidationErrorItem] = []
    warnings: list[str] = []
    missing: list[str] = []
    uncertain: list[str] = []

    for f in REQUIRED_WORKFLOW_FIELDS:
        val = case_data.get(f)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(f)

    ev = case_data.get("existing_vehicle_number")
    if ev:
        if not is_valid_indian_vehicle_number(ev):
            errors.append(
                ValidationErrorItem(
                    field="existing_vehicle_number",
                    code="INVALID_VEHICLE_FORMAT",
                    message=f"Existing vehicle number '{ev}' does not match Indian registration format (e.g., TS09AB1234).",
                )
            )
        elif requires_clarification("existing_vehicle_number", float(field_confidence.get("existing_vehicle_number", 1.0))):
            uncertain.append("existing_vehicle_number")

    rv = case_data.get("replacement_vehicle_number")
    if rv:
        if not is_valid_indian_vehicle_number(rv):
            errors.append(
                ValidationErrorItem(
                    field="replacement_vehicle_number",
                    code="INVALID_VEHICLE_FORMAT",
                    message=f"Replacement vehicle number '{rv}' does not match Indian registration format (e.g., TS08CD5678).",
                )
            )
        elif requires_clarification("replacement_vehicle_number", float(field_confidence.get("replacement_vehicle_number", 1.0))):
            uncertain.append("replacement_vehicle_number")

    if ev and rv and normalize_vehicle_number(ev) == normalize_vehicle_number(rv):
        warnings.append(
            "Replacement vehicle number matches existing vehicle number; Part-B vehicle update may not be needed if cargo is not shifted."
        )

    ewb = case_data.get("ewb_number")
    if ewb:
        if not is_valid_ewb_number(ewb):
            errors.append(
                ValidationErrorItem(
                    field="ewb_number",
                    code="INVALID_EWB_FORMAT",
                    message="E-Way Bill number must be exactly 12 digits.",
                )
            )
        elif requires_clarification("ewb_number", float(field_confidence.get("ewb_number", 1.0))):
            uncertain.append("ewb_number")

    reason = case_data.get("breakdown_reason")
    if reason and reason not in VALID_BREAKDOWN_REASONS:
        errors.append(
            ValidationErrorItem(
                field="breakdown_reason",
                code="INVALID_BREAKDOWN_REASON",
                message=f"Breakdown reason '{reason}' is not a supported category.",
            )
        )

    dist = case_data.get("remaining_distance_km")
    if dist is not None:
        try:
            d_float = float(dist)
            if d_float < 0 or d_float > 5000:
                errors.append(
                    ValidationErrorItem(
                        field="remaining_distance_km",
                        code="INVALID_DISTANCE",
                        message="Remaining distance must be between 0 and 5000 km.",
                    )
                )
        except (TypeError, ValueError):
            errors.append(
                ValidationErrorItem(
                    field="remaining_distance_km",
                    code="INVALID_DISTANCE",
                    message="Remaining distance must be a valid number.",
                )
            )

    # Check if critical fields still need human confirmation
    needs_confirm = any(not confirmed_fields.get(cf, False) for cf in CRITICAL_FIELDS)
    valid = (len(missing) == 0) and (len(errors) == 0) and (len(uncertain) == 0)

    return ValidationResult(
        valid=valid,
        errors=errors,
        warnings=warnings,
        missing_fields=missing,
        uncertain_fields=uncertain,
        requires_confirmation=needs_confirm or True,
    )
