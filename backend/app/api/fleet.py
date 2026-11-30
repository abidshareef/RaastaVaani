"""Fleet operator dashboard and cases listing API routes."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Query

from app.database.session import db_session

router = APIRouter(tags=["Fleet Dashboard"])


@router.get("/fleet/dashboard")
def get_fleet_dashboard() -> dict:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT wc.*, ds.language AS session_language, ds.driver_name,
                   (SELECT id FROM simulation_transactions st WHERE st.case_id = wc.id ORDER BY st.created_at DESC LIMIT 1) AS latest_transaction_id
            FROM workflow_cases wc
            LEFT JOIN driver_sessions ds ON ds.id = wc.session_id
            ORDER BY wc.updated_at DESC
            """
        ).fetchall()

        status_dist: dict[str, int] = {}
        active_count = 0
        pending_confirmation = 0
        completed_simulations = 0
        recent = []

        for r in rows:
            d = dict(r)
            st = d["current_state"]
            status_dist[st] = status_dist.get(st, 0) + 1
            if st not in {"COMPLETED", "CANCELLED", "FAILED"}:
                active_count += 1
            if st == "AWAITING_USER_CONFIRMATION":
                pending_confirmation += 1
            if st == "COMPLETED":
                completed_simulations += 1

            recent.append(
                {
                    "case_id": d["id"],
                    "session_id": d["session_id"],
                    "driver_name": d.get("driver_name") or "Driver",
                    "language": d.get("session_language") or "en",
                    "state": st,
                    "existing_vehicle_number": d.get("existing_vehicle_number"),
                    "replacement_vehicle_number": d.get("replacement_vehicle_number"),
                    "ewb_number": d.get("ewb_number"),
                    "location": d.get("location"),
                    "breakdown_reason": d.get("breakdown_reason"),
                    "remaining_distance_km": d.get("remaining_distance_km"),
                    "report_url": f"/api/v1/reports/{d['latest_transaction_id']}" if d.get("latest_transaction_id") else None,
                    "updated_at": d["updated_at"],
                    "is_demo_data": True,
                }
            )

        return {
            "data_source_label": "SQLite Prototype & Synthetic Demo Records (Not Live GSTN)",
            "total_cases": len(rows),
            "total_active_cases": active_count,
            "pending_confirmation_cases": pending_confirmation,
            "completed_simulations": completed_simulations,
            "status_distribution": status_dist,
            "recent_breakdowns": recent[:20],
        }


@router.get("/fleet/cases")
def list_fleet_cases(
    status: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict:
    with db_session() as conn:
        if status:
            total = conn.execute("SELECT COUNT(*) AS c FROM workflow_cases WHERE current_state = ?", (status,)).fetchone()["c"]
            rows = conn.execute(
                """
                SELECT wc.*,
                       (SELECT id FROM simulation_transactions st WHERE st.case_id = wc.id ORDER BY st.created_at DESC LIMIT 1) AS latest_transaction_id
                FROM workflow_cases wc
                WHERE wc.current_state = ?
                ORDER BY wc.updated_at DESC
                LIMIT ? OFFSET ?
                """,
                (status, limit, offset),
            ).fetchall()
        else:
            total = conn.execute("SELECT COUNT(*) AS c FROM workflow_cases").fetchone()["c"]
            rows = conn.execute(
                """
                SELECT wc.*,
                       (SELECT id FROM simulation_transactions st WHERE st.case_id = wc.id ORDER BY st.created_at DESC LIMIT 1) AS latest_transaction_id
                FROM workflow_cases wc
                ORDER BY wc.updated_at DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()

        items = []
        for r in rows:
            d = dict(r)
            d["field_confidence"] = json.loads(d.pop("field_confidence_json") or "{}")
            d["confirmed_fields"] = json.loads(d.pop("confirmed_fields_json") or "{}")
            d["report_url"] = f"/api/v1/reports/{d['latest_transaction_id']}" if d.get("latest_transaction_id") else None
            items.append(d)

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "items": items,
        }
