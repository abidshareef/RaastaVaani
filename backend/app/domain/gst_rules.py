"""Configurable, versioned GST E-Way Bill simulation rules.

IMPORTANT:
- Implements CGST Rule 138(10) distance/window logic strictly as a SIMULATION.
- Never claims live GSTN submission or legal approval.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

RULE_VERSION = "CGST_RULE_138_10_SIM_V1.0"
SIMULATION_BANNER = "SIMULATED — NOT SUBMITTED TO GSTN"


@dataclass(frozen=True)
class GstRuleConfig:
    version: str = RULE_VERSION
    km_per_day_normal: float = 200.0
    extension_window_hours_before_expiry: float = 8.0
    extension_window_hours_after_expiry: float = 8.0


def _parse_iso(ts: str) -> datetime:
    cleaned = ts.replace("Z", "+00:00")
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def evaluate_simulated_gst_workflow(
    case_data: dict[str, Any],
    ewb_record: Optional[dict[str, Any]],
    config: GstRuleConfig = GstRuleConfig(),
) -> dict[str, Any]:
    """Evaluate simulated Part-B vehicle update and validity extension eligibility."""
    now = datetime.now(timezone.utc)
    remaining_km = float(case_data.get("remaining_distance_km") or 0.0)
    part_b_required = (
        bool(case_data.get("replacement_vehicle_number"))
        and case_data.get("replacement_vehicle_number") != case_data.get("existing_vehicle_number")
    )

    extension_eligible = False
    extension_reason = "No matching synthetic E-Way Bill validity record found; simulated Part-B update only."
    simulated_new_valid_until: Optional[str] = None
    ewb_lookup_status = "SYNTHETIC_NOT_FOUND_USING_INPUT"

    if ewb_record:
        ewb_lookup_status = str(ewb_record.get("demo_status", "ACTIVE_DEMO"))
        valid_until = _parse_iso(ewb_record["valid_until"])
        hours_to_expiry = (valid_until - now).total_seconds() / 3600.0

        if -config.extension_window_hours_after_expiry <= hours_to_expiry <= config.extension_window_hours_before_expiry:
            extension_eligible = True
            additional_days = max(1, math.ceil(max(remaining_km, 1.0) / config.km_per_day_normal))
            new_dt = (now + timedelta(days=additional_days)).replace(hour=23, minute=59, second=59, microsecond=0)
            simulated_new_valid_until = new_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            extension_reason = (
                f"Within simulated {int(config.extension_window_hours_before_expiry)}-hour pre/post-expiry window "
                f"(CGST Rule 138(10) reference). Simulated extension +{additional_days} day(s) for {remaining_km:g} km."
            )
        elif hours_to_expiry > config.extension_window_hours_before_expiry:
            extension_eligible = False
            extension_reason = (
                f"Demo E-Way Bill has {hours_to_expiry:.1f} hours remaining; outside the simulated 8-hour extension window. "
                "Part-B vehicle update simulated."
            )
        else:
            extension_eligible = False
            extension_reason = (
                "Demo E-Way Bill expired more than 8 hours ago; simulated extension not eligible under reference rule."
            )

    return {
        "disclaimer": SIMULATION_BANNER,
        "is_simulated": True,
        "submitted_to_gstn": False,
        "rule_version": config.version,
        "ewb_lookup_status": ewb_lookup_status,
        "part_b_vehicle_update": {
            "simulated_status": "SIMULATED_PART_B_UPDATED" if part_b_required else "NO_VEHICLE_CHANGE_NEEDED",
            "previous_vehicle": case_data.get("existing_vehicle_number"),
            "replacement_vehicle": case_data.get("replacement_vehicle_number"),
            "reason": case_data.get("breakdown_reason"),
            "location": case_data.get("location"),
        },
        "validity_extension": {
            "eligible_in_simulation": extension_eligible,
            "explanation": extension_reason,
            "simulated_new_valid_until": simulated_new_valid_until,
            "remaining_distance_km": remaining_km,
            "legal_approval_claim": False,
        },
    }
