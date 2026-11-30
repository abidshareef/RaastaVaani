"""Idempotent GST workflow simulation service."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from app.database.session import new_uuid, utc_now_iso
from app.domain.gst_rules import SIMULATION_BANNER, evaluate_simulated_gst_workflow
from app.domain.validators import validate_case_fields
from app.services.audit import record_audit_event
from app.services.pdf_generator import generate_simulation_pdf
from app.workflows.states import WorkflowState
from app.workflows.transitions import validate_transition


class SimulationError(ValueError):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _record_transition(
    conn: sqlite3.Connection,
    case_id: str,
    prev_state: WorkflowState,
    next_state: WorkflowState,
    event_type: str,
    payload: dict[str, Any],
) -> None:
    validate_transition(prev_state, next_state)
    now = utc_now_iso()
    conn.execute(
        "UPDATE workflow_cases SET current_state = ?, updated_at = ? WHERE id = ?",
        (next_state.value, now, case_id),
    )
    conn.execute(
        """
        INSERT INTO workflow_events (id, case_id, previous_state, next_state, event_type, event_payload_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (new_uuid(), case_id, prev_state.value, next_state.value, event_type, json.dumps(payload, ensure_ascii=False), now),
    )


def execute_simulation(
    conn: sqlite3.Connection,
    case_id: str,
    idempotency_key: str,
    action_type: str,
    user_confirmation: bool,
    confirmation_timestamp: str,
) -> dict[str, Any]:
    """Execute a simulated GST workflow transaction with strict idempotency and confirmation checks."""
    if not idempotency_key or not idempotency_key.strip():
        raise SimulationError("Idempotency-Key header is required.", status_code=400)
    if not user_confirmation:
        raise SimulationError("Explicit driver confirmation is required before executing simulation.", status_code=400)

    # 1. Idempotency check: return existing transaction if key already processed
    existing_tx = conn.execute(
        "SELECT * FROM simulation_transactions WHERE idempotency_key = ?",
        (idempotency_key.strip(),),
    ).fetchone()
    if existing_tx:
        resp_payload = json.loads(existing_tx["response_payload_json"])
        return {
            "transaction_id": existing_tx["id"],
            "status": existing_tx["status"],
            "simulation_reference": resp_payload.get("simulation_reference", f"SIM-{existing_tx['id'][:8].upper()}"),
            "simulated_result": resp_payload.get("simulated_result", {}),
            "report_url": f"/api/v1/reports/{existing_tx['id']}",
            "disclaimer": SIMULATION_BANNER,
            "idempotent_replay": True,
            "created_at": existing_tx["created_at"],
        }

    # 2. Fetch workflow case
    case_row = conn.execute("SELECT * FROM workflow_cases WHERE id = ?", (case_id,)).fetchone()
    if not case_row:
        raise SimulationError("Workflow case not found.", status_code=404)

    case_dict = dict(case_row)
    current_state = WorkflowState(case_dict["current_state"])

    # Prevent duplicate execution on an already completed case even with a different key
    if current_state == WorkflowState.COMPLETED:
        prior = conn.execute(
            "SELECT * FROM simulation_transactions WHERE case_id = ? ORDER BY created_at DESC LIMIT 1",
            (case_id,),
        ).fetchone()
        if prior:
            raise SimulationError(
                f"Simulation already executed for this case (transaction {prior['id']}). Duplicate execution blocked.",
                status_code=409,
            )

    if current_state != WorkflowState.READY_FOR_SIMULATION:
        raise SimulationError(
            f"Workflow case is in state '{current_state.value}'. Explicit confirmation is required (state must be READY_FOR_SIMULATION).",
            status_code=409,
        )

    # 3. Re-validate fields deterministically before execution
    field_conf = json.loads(case_dict["field_confidence_json"] or "{}")
    confirmed_fields = json.loads(case_dict["confirmed_fields_json"] or "{}")
    val_res = validate_case_fields(case_dict, field_conf, confirmed_fields)
    if not val_res.valid:
        raise SimulationError("Case fields failed deterministic validation prior to execution.", status_code=422)

    # 4. Transition READY_FOR_SIMULATION -> SIMULATION_PROCESSING
    _record_transition(
        conn,
        case_id,
        current_state,
        WorkflowState.SIMULATION_PROCESSING,
        "SIMULATION_STARTED",
        {"action_type": action_type, "idempotency_key": idempotency_key},
    )

    # 5. Lookup synthetic demo E-Way Bill record
    ewb_row = conn.execute(
        "SELECT * FROM demo_ewb_records WHERE ewb_number = ?",
        (case_dict["ewb_number"],),
    ).fetchone()
    ewb_record = dict(ewb_row) if ewb_row else None

    simulated_result = evaluate_simulated_gst_workflow(case_dict, ewb_record)
    tx_id = new_uuid()
    sim_ref = f"RV-SIM-{tx_id[:8].upper()}"
    created_at = utc_now_iso()

    record_audit_event(
        conn,
        action="SIMULATION_EXECUTED",
        actor="driver_confirmed",
        details={
            "transaction_id": tx_id,
            "simulation_reference": sim_ref,
            "action_type": action_type,
            "confirmation_timestamp": confirmation_timestamp,
            "disclaimer": SIMULATION_BANNER,
        },
        session_id=case_dict["session_id"],
        case_id=case_id,
    )

    audit_rows = conn.execute(
        "SELECT created_at, action, actor FROM audit_logs WHERE case_id = ? ORDER BY created_at ASC",
        (case_id,),
    ).fetchall()
    audit_events = [dict(r) for r in audit_rows]

    pdf_path = generate_simulation_pdf(
        transaction_id=tx_id,
        simulation_reference=sim_ref,
        case_data=case_dict,
        simulated_result=simulated_result,
        audit_events=audit_events,
        created_at=created_at,
    )

    request_payload = {
        "case_id": case_id,
        "action_type": action_type,
        "user_confirmation": user_confirmation,
        "confirmation_timestamp": confirmation_timestamp,
        "idempotency_key": idempotency_key,
    }
    response_payload = {
        "simulation_reference": sim_ref,
        "simulated_result": simulated_result,
        "disclaimer": SIMULATION_BANNER,
    }

    conn.execute(
        """
        INSERT INTO simulation_transactions (
            id, case_id, idempotency_key, transaction_type, status,
            request_payload_json, response_payload_json, report_path, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            tx_id,
            case_id,
            idempotency_key.strip(),
            action_type,
            "SIMULATED_SUCCESS",
            json.dumps(request_payload, ensure_ascii=False),
            json.dumps(response_payload, ensure_ascii=False),
            str(pdf_path),
            created_at,
        ),
    )

    # 6. Transition SIMULATION_PROCESSING -> COMPLETED
    _record_transition(
        conn,
        case_id,
        WorkflowState.SIMULATION_PROCESSING,
        WorkflowState.COMPLETED,
        "SIMULATION_COMPLETED",
        {"transaction_id": tx_id, "simulation_reference": sim_ref},
    )

    return {
        "transaction_id": tx_id,
        "status": "SIMULATED_SUCCESS",
        "simulation_reference": sim_ref,
        "simulated_result": simulated_result,
        "report_url": f"/api/v1/reports/{tx_id}",
        "disclaimer": SIMULATION_BANNER,
        "idempotent_replay": False,
        "created_at": created_at,
    }
