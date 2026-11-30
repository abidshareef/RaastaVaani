"""Multilingual deterministic entity extraction for Hindi, Telugu, and English.

Extracts:
- ewb_number
- existing_vehicle_number
- replacement_vehicle_number
- location
- breakdown_reason
- remaining_distance_km
- driver_name
- consignment_reference

Supports ASCII, Devanagari, and Telugu numerals and preserves field-level confidence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional

# Normalize Devanagari (०-९) and Telugu (౦-౯) digits to ASCII 0-9
DIGIT_TRANSLATION = str.maketrans("०१२३४५६७८९౦౧౨౩౪౫౬౭౮౯", "01234567890123456789")

# Indian vehicle registration patterns (standard state plates + Bharat series)
VEHICLE_PATTERN = re.compile(
    r"\b([A-Za-z]{2})\s*[- ]?\s*(\d{1,2})\s*[- ]?\s*([A-Za-z]{1,3})?\s*[- ]?\s*(\d{4})\b"
)
BH_VEHICLE_PATTERN = re.compile(
    r"\b(\d{2})\s*[- ]?\s*(BH)\s*[- ]?\s*(\d{4})\s*[- ]?\s*([A-Za-z]{1,2})\b",
    re.IGNORECASE,
)

# 12-digit E-Way Bill pattern (allowing spaces or hyphens)
EWB_PATTERN = re.compile(r"(?<!\d)(\d[\s-]?){12}(?!\d)")

# Remaining distance pattern (km / kms / kilometer / किमी / కిమీ / కిలోమీటర్)
DISTANCE_PATTERN = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:kms?\b|kilometers?\b|kilometres?\b|किमी|किलोमीटर|కిమీ|కిలోమీటర్లు|కిలోమీటర్)",
    re.IGNORECASE,
)

BREAKDOWN_REASON_KEYWORDS: dict[str, list[str]] = {
    "tyre_damage": [
        "tyre", "tire", "puncture", "burst", "flat",
        "टायर", "पंचर", "फट",
        "టైర్", "పంక్చర్", "పేలి",
    ],
    "engine_issue": [
        "engine", "overheat", "radiator", "smoke", "coolant", "battery", "starter",
        "इंजन", "गर्म", "धुआं", "बैटरी",
        "ఇంజిన్", "వేడెక్కింది", "పొగ", "బ్యాటరీ",
    ],
    "mechanical_failure": [
        "gearbox", "gear", "axle", "clutch", "brake", "shaft", "mechanical", "suspension", "chain",
        "गियर", "एक्सल", "क्लच", "ब्रेक", "मैकेनिकल", "खराब", "kharab",
        "గేర్", "యాక్సిల్", "క్లచ్", "బ్రేక్", "పాడై", "చెడిపోయింది",
    ],
    "accident": [
        "accident", "crash", "collision", "hit", "overturn",
        "एक्सीडेंट", "दुर्घटना", "टक्कर",
        "ప్రమాదం", "యాక్సిడెంట్", "ఢీకొంది",
    ],
    "traffic_delay": [
        "traffic", "jam", "blocked", "toll jam", "congestion", "queue",
        "ट्रैफिक", "जाम", "भीड़",
        "ట్రాఫిక్", "జామ్",
    ],
    "natural_calamity": [
        "flood", "rain", "storm", "landslide", "cyclone", "waterlogging",
        "बाढ़", "बारिश", "तूफान", "भूस्खलन",
        "వరద", "వర్షం", "తుఫాను",
    ],
}

REPLACEMENT_HINTS = (
    "replacement", "new truck", "new vehicle", "another truck", "second truck", "shift", "shifting",
    "दूसरी गाड़ी", "नया ट्रक", "नया वाहन", "बदल", "doosri", "dusri", "naya", "replacement",
    "కొత్త వాహనం", "కొత్త లారీ", "మరో లారీ", "రెండో లారీ", "మార్చ",
)

EXISTING_HINTS = (
    "existing", "old truck", "my truck", "my vehicle", "current vehicle", "broken truck",
    "मेरी गाड़ी", "पुरानी गाड़ी", "meri gaadi", "meri gadi",
    "నా వాహనం", "నా లారీ", "పాత లారీ",
)

LOCATION_ANCHORS = re.compile(
    r"(?:near|at|on|in|towards|bypass|toll|plaza|highway|nh-?\d+|ke paas|के पास|में|पर|దగ్గర|వద్ద|లో)\s+([^,.;\n]{3,60})",
    re.IGNORECASE,
)

# Known corridor/city terms for direct detection
KNOWN_PLACES = (
    "hyderabad", "kamareddy", "nizamabad", "nagpur", "adilabad", "medchal", "balanagar",
    "shamshabad", "warangal", "vijayawada", "secunderabad", "suryapet", "jadcherla",
    "kurnool", "anantapur", "pune", "mumbai", "bengaluru", "chennai", "nh-44", "nh44", "nh-65", "nh-48",
    "हैदराबाद", "कामारेड्डी", "निजामाबाद", "नागपुर", "आदिलाबाद", "मेडचल", "टोल", "हाईवे",
    "హైదరాబాద్", "కామారెడ్డి", "నిజామాబాద్", "నాగ్‌పూర్", "నాగపూర్", "ఆదిలాబాద్", "టోల్", "హైవే",
)


@dataclass
class ExtractionOutput:
    entities: dict[str, Any] = field(default_factory=dict)
    field_confidence: dict[str, float] = field(default_factory=dict)


def normalize_text(text: str) -> str:
    cleaned = text.translate(DIGIT_TRANSLATION)
    return " ".join(cleaned.strip().split())


def _normalize_vehicle(raw: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", raw.upper())


def extract_entities(
    text: str,
    expected_field: Optional[str] = None,
    existing_state: Optional[dict[str, Any]] = None,
) -> ExtractionOutput:
    """Extract structured entities and field-level confidence scores from text."""
    norm = normalize_text(text)
    lower = norm.lower()
    existing_state = existing_state or {}
    out = ExtractionOutput()

    # 1. E-Way Bill (12 digits)
    ewb_match = EWB_PATTERN.search(norm)
    if ewb_match:
        digits = re.sub(r"\D", "", ewb_match.group(0))
        if len(digits) == 12:
            out.entities["ewb_number"] = digits
            has_context = any(k in lower for k in ("ewb", "e-way", "eway", "bill", "ई-वे", "बिल", "ఈ-వే", "బిల్"))
            out.field_confidence["ewb_number"] = 0.96 if (has_context or expected_field == "ewb_number") else 0.88

    # 2. Indian Vehicle Registration Numbers (Standard + BH)
    vehicles: list[tuple[int, str]] = []
    for m in BH_VEHICLE_PATTERN.finditer(norm):
        vehicles.append((m.start(), _normalize_vehicle(m.group(0))))
    for m in VEHICLE_PATTERN.finditer(norm):
        plate = _normalize_vehicle(m.group(0))
        # Avoid matching "NH44" etc. (requires 4 trailing digits, already enforced by regex)
        if not any(pos == m.start() for pos, _ in vehicles):
            vehicles.append((m.start(), plate))

    vehicles.sort(key=lambda item: item[0])
    unique_vehicles: list[str] = []
    for _, v in vehicles:
        if v not in unique_vehicles:
            unique_vehicles.append(v)

    if len(unique_vehicles) >= 2:
        out.entities["existing_vehicle_number"] = unique_vehicles[0]
        out.field_confidence["existing_vehicle_number"] = 0.93
        out.entities["replacement_vehicle_number"] = unique_vehicles[1]
        out.field_confidence["replacement_vehicle_number"] = 0.93
    elif len(unique_vehicles) == 1:
        pos, plate = vehicles[0]
        local_prefix = lower[max(0, pos - 35):pos]
        is_replacement_hint = any(h in local_prefix for h in REPLACEMENT_HINTS) or (
            any(h in lower for h in REPLACEMENT_HINTS) and not any(h in local_prefix for h in EXISTING_HINTS)
        )
        is_existing_hint = any(h in local_prefix for h in EXISTING_HINTS)

        if is_replacement_hint and not is_existing_hint:
            out.entities["replacement_vehicle_number"] = plate
            out.field_confidence["replacement_vehicle_number"] = 0.94
        elif is_existing_hint and not is_replacement_hint:
            out.entities["existing_vehicle_number"] = plate
            out.field_confidence["existing_vehicle_number"] = 0.94
        elif expected_field == "replacement_vehicle_number":
            out.entities["replacement_vehicle_number"] = plate
            out.field_confidence["replacement_vehicle_number"] = 0.93
        elif expected_field == "existing_vehicle_number":
            out.entities["existing_vehicle_number"] = plate
            out.field_confidence["existing_vehicle_number"] = 0.93
        elif existing_state.get("existing_vehicle_number") and not existing_state.get("replacement_vehicle_number"):
            if plate != existing_state.get("existing_vehicle_number"):
                out.entities["replacement_vehicle_number"] = plate
                out.field_confidence["replacement_vehicle_number"] = 0.85
            else:
                out.entities["existing_vehicle_number"] = plate
                out.field_confidence["existing_vehicle_number"] = 0.90
        else:
            out.entities["existing_vehicle_number"] = plate
            out.field_confidence["existing_vehicle_number"] = 0.90

    # Check for malformed/partial vehicle number when explicitly asked for a vehicle
    if not unique_vehicles and expected_field in ("existing_vehicle_number", "replacement_vehicle_number"):
        # Capture raw token if it looks like an attempted plate (alphanumeric 4-12 chars)
        raw_attempt = re.search(r"\b[A-Za-z0-9-]{4,12}\b", norm)
        if raw_attempt and any(c.isdigit() for c in raw_attempt.group(0)):
            candidate = _normalize_vehicle(raw_attempt.group(0))
            out.entities[expected_field] = candidate
            out.field_confidence[expected_field] = 0.55

    # 3. Breakdown Reason
    matched_reason = None
    for reason_key, keywords in BREAKDOWN_REASON_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            matched_reason = reason_key
            break
    if matched_reason:
        out.entities["breakdown_reason"] = matched_reason
        out.field_confidence["breakdown_reason"] = 0.93
    elif expected_field == "breakdown_reason" and len(norm) >= 3:
        out.entities["breakdown_reason"] = "other"
        out.field_confidence["breakdown_reason"] = 0.72

    # 4. Remaining Distance (km)
    dist_match = DISTANCE_PATTERN.search(norm)
    if dist_match:
        try:
            dist_val = float(dist_match.group(1))
            out.entities["remaining_distance_km"] = dist_val
            out.field_confidence["remaining_distance_km"] = 0.94
        except ValueError:
            pass
    elif expected_field == "remaining_distance_km":
        num_match = re.search(r"-?\d+(?:\.\d+)?", norm)
        if num_match:
            try:
                dist_val = float(num_match.group(0))
                out.entities["remaining_distance_km"] = dist_val
                out.field_confidence["remaining_distance_km"] = 0.88
            except ValueError:
                pass

    # 5. Location
    loc_val = None
    loc_conf = 0.0
    if expected_field == "location" and len(norm) >= 3 and not unique_vehicles and not ewb_match:
        loc_val = norm[:120]
        loc_conf = 0.91
    else:
        anchor_m = LOCATION_ANCHORS.search(norm)
        if anchor_m:
            candidate = anchor_m.group(1).strip(" ,.-")
            # Strip trailing breakdown words if captured
            candidate = re.split(
                r"\b(?:due to|because|tyre|tire|engine|gearbox|puncture|broke|खराब|टायर|టైర్|పాడై)\b",
                candidate,
                maxsplit=1,
                flags=re.IGNORECASE,
            )[0].strip(" ,.-")
            if len(candidate) >= 3:
                loc_val = candidate
                loc_conf = 0.88
        if not loc_val:
            for place in KNOWN_PLACES:
                if place in lower:
                    # Extract surrounding phrase
                    idx = lower.find(place)
                    end = min(len(norm), idx + len(place) + 18)
                    snippet = norm[idx:end].strip(" ,.-")
                    snippet = re.split(r"(?:खराब|टायर|టైర్|పాడై|due to|because|,)", snippet, maxsplit=1)[0].strip(" ,.-")
                    loc_val = snippet if len(snippet) >= len(place) else place.title()
                    loc_conf = 0.86
                    break

    if loc_val:
        out.entities["location"] = loc_val
        out.field_confidence["location"] = loc_conf

    # 6. Consignment reference (optional)
    consign_m = re.search(r"\b(?:CONS|LR|INV)[-\s]?([A-Z0-9-]{4,20})\b", norm, re.IGNORECASE)
    if consign_m:
        out.entities["consignment_reference"] = consign_m.group(0).upper().replace(" ", "")
        out.field_confidence["consignment_reference"] = 0.90

    # 7. Driver name (optional explicit intro)
    name_m = re.search(r"(?:my name is|i am|mera naam|मेरा नाम|నా పేరు)\s+([A-Za-z\u0900-\u097F\u0C00-\u0C7F ]{2,35})", norm, re.IGNORECASE)
    if name_m:
        out.entities["driver_name"] = name_m.group(1).strip()
        out.field_confidence["driver_name"] = 0.85

    return out
