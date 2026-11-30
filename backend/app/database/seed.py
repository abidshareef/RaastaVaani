"""Synthetic demo E-Way Bill fixtures and initial fleet dashboard seed data.

All seeded records are explicitly labeled as synthetic demo fixtures.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from app.database.session import db_session, new_uuid, utc_now_iso


def seed_demo_data() -> None:
    now = datetime.now(timezone.utc)
    now_iso = utc_now_iso()

    demo_ewbs = [
        {
            "ewb_number": "123456789012",
            "vehicle_number": "TS09AB1234",
            "valid_from": (now - timedelta(hours=20)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "valid_until": (now + timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "remaining_distance_km": 180.0,
            "demo_status": "ACTIVE_DEMO_EXPIRING_SOON",
        },
        {
            "ewb_number": "341256789012",
            "vehicle_number": "TS08UB4321",
            "valid_from": (now - timedelta(hours=18)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "valid_until": (now + timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "remaining_distance_km": 240.0,
            "demo_status": "ACTIVE_DEMO",
        },
        {
            "ewb_number": "789012345678",
            "vehicle_number": "AP28CD5678",
            "valid_from": (now - timedelta(hours=26)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "valid_until": (now - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "remaining_distance_km": 145.0,
            "demo_status": "EXPIRED_WITHIN_8H_DEMO_WINDOW",
        },
        {
            "ewb_number": "567890123456",
            "vehicle_number": "MH12DE9012",
            "valid_from": (now - timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "valid_until": (now + timedelta(hours=18)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "remaining_distance_km": 320.0,
            "demo_status": "ACTIVE_DEMO",
        },
    ]

    with db_session() as conn:
        for rec in demo_ewbs:
            conn.execute(
                """
                INSERT OR IGNORE INTO demo_ewb_records
                (id, ewb_number, vehicle_number, valid_from, valid_until, remaining_distance_km, demo_status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_uuid(),
                    rec["ewb_number"],
                    rec["vehicle_number"],
                    rec["valid_from"],
                    rec["valid_until"],
                    rec["remaining_distance_km"],
                    rec["demo_status"],
                    now_iso,
                ),
            )

        existing_cases = conn.execute("SELECT COUNT(*) AS c FROM workflow_cases").fetchone()["c"]
        if existing_cases == 0:
            # Seed one synthetic demo case awaiting confirmation so Fleet Dashboard has real DB data on boot
            session_id = new_uuid()
            case_id = new_uuid()
            conn.execute(
                """
                INSERT INTO driver_sessions (id, driver_name, language, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (session_id, "Demo Driver (NH-44)", "hi", "ACTIVE", now_iso, now_iso),
            )
            conn.execute(
                """
                INSERT INTO workflow_cases (
                    id, session_id, workflow_type, current_state,
                    existing_vehicle_number, replacement_vehicle_number, ewb_number,
                    location, breakdown_reason, remaining_distance_km, consignment_reference,
                    field_confidence_json, confirmed_fields_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    session_id,
                    "VEHICLE_BREAKDOWN",
                    "AWAITING_USER_CONFIRMATION",
                    "TS08UB4321",
                    "TS09EF9988",
                    "341256789012",
                    "Kamareddy Toll Plaza, NH-44",
                    "mechanical_failure",
                    240.0,
                    "DEMO-CONSIGNMENT-NH44-01",
                    json.dumps(
                        {
                            "existing_vehicle_number": 0.94,
                            "replacement_vehicle_number": 0.92,
                            "ewb_number": 0.96,
                            "location": 0.88,
                            "breakdown_reason": 0.93,
                            "remaining_distance_km": 0.91,
                        }
                    ),
                    json.dumps({}),
                    now_iso,
                    now_iso,
                ),
            )
            conn.execute(
                """
                INSERT INTO workflow_events (id, case_id, previous_state, next_state, event_type, event_payload_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_uuid(),
                    case_id,
                    "IDLE",
                    "AWAITING_USER_CONFIRMATION",
                    "DEMO_SEED_RECORD",
                    json.dumps({"synthetic_demo": True}),
                    now_iso,
                ),
            )
            conn.execute(
                """
                INSERT INTO audit_logs (id, session_id, case_id, action, actor, details_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_uuid(),
                    session_id,
                    case_id,
                    "DEMO_FIXTURE_SEEDED",
                    "system",
                    json.dumps({"synthetic_demo": True, "note": "Synthetic demo case for Fleet Dashboard"}),
                    now_iso,
                ),
            )
