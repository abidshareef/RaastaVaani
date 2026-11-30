"""Workflow validation, confirmation, simulation execution, and inspection endpoints."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Header, HTTPException

from app.database.session import db_session
from app.domain.validators import validate_case_fields
from app.schemas.api import (
    ConfirmWorkflowRequest,
    ConfirmWorkflowResponse,
    ExecuteSimulationRequest,
    ExecuteSimulationResponse,
    ValidateWorkflowResponse,
    ValidationErrorSchema,
)
from app.services.simulation import SimulationError, execute_simulation
from app.workflows.orchestrator import confirm_workflow_case
from app.workflows.transitions import InvalidStateTransitionError

router = APIRouter(tags=["Workflows"])


@router.post("/workflows/{case_id}/validate", response_model=ValidateWorkflowResponse)
def validate_workflow(case_id: str) -> ValidateWorkflowResponse:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM workflow_cases WHERE id = ?", (case_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Workflow case not found.")
        case_dict = dict(row)
        field_conf = json.loads(case_dict["field_confidence_json"] or "{}")
        confirmed = json.loads(case_dict["confirmed_fields_json"] or "{}")

    res = validate_case_fields(case_dict, field_conf, confirmed)
    return ValidateWorkflowResponse(
        valid=res.valid,
        errors=[ValidationErrorSchema(field=e.field, code=e.code, message=e.message) for e in res.errors],
        warnings=res.warnings,
        missing_fields=res.missing_fields,
        uncertain_fields=res.uncertain_fields,
        requires_confirmation=res.requires_confirmation,
    )


@router.post("/workflows/{case_id}/confirm", response_model=ConfirmWorkflowResponse)
def confirm_workflow(case_id: str, payload: ConfirmWorkflowRequest) -> ConfirmWorkflowResponse:
    with db_session() as conn:
        try:
            res = confirm_workflow_case(
                conn=conn,
                case_id=case_id,
                confirmed=payload.confirmed,
                confirmed_fields=payload.confirmed_fields,
                corrections=payload.corrections,
            )
        except KeyError:
            raise HTTPException(status_code=404, detail="Workflow case not found.")
        except InvalidStateTransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc))

    return ConfirmWorkflowResponse(**res)


@router.post("/workflows/{case_id}/execute-simulation", response_model=ExecuteSimulationResponse)
def run_simulation(
    case_id: str,
    payload: ExecuteSimulationRequest,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
) -> ExecuteSimulationResponse:
    if not idempotency_key:
        raise HTTPException(status_code=400, detail="Missing required Idempotency-Key header.")

    with db_session() as conn:
        try:
            res = execute_simulation(
                conn=conn,
                case_id=case_id,
                idempotency_key=idempotency_key,
                action_type=payload.action_type,
                user_confirmation=payload.user_confirmation,
                confirmation_timestamp=payload.confirmation_timestamp,
            )
        except SimulationError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc))
        except InvalidStateTransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc))

    return ExecuteSimulationResponse(**res)


@router.get("/workflows/{case_id}")
def get_workflow(case_id: str) -> dict:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM workflow_cases WHERE id = ?", (case_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Workflow case not found.")

        case_dict = dict(row)
        field_conf = json.loads(case_dict.pop("field_confidence_json") or "{}")
        confirmed = json.loads(case_dict.pop("confirmed_fields_json") or "{}")
        val_res = validate_case_fields(case_dict, field_conf, confirmed)

        events = conn.execute(
            "SELECT * FROM workflow_events WHERE case_id = ? ORDER BY created_at ASC",
            (case_id,),
        ).fetchall()
        txs = conn.execute(
            "SELECT id, idempotency_key, transaction_type, status, response_payload_json, created_at FROM simulation_transactions WHERE case_id = ? ORDER BY created_at DESC",
            (case_id,),
        ).fetchall()

        formatted_txs = []
        for t in txs:
            td = dict(t)
            resp_p = json.loads(td.pop("response_payload_json") or "{}")
            td["simulation_reference"] = resp_p.get("simulation_reference")
            td["report_url"] = f"/api/v1/reports/{td['id']}"
            formatted_txs.append(td)

        return {
            "case": case_dict,
            "field_confidence": field_conf,
            "confirmed_fields": confirmed,
            "validation": {
                "valid": val_res.valid,
                "errors": [e.__dict__ for e in val_res.errors],
                "warnings": val_res.warnings,
                "missing_fields": val_res.missing_fields,
                "uncertain_fields": val_res.uncertain_fields,
                "requires_confirmation": val_res.requires_confirmation,
            },
            "transitions": [
                {
                    "id": e["id"],
                    "previous_state": e["previous_state"],
                    "next_state": e["next_state"],
                    "event_type": e["event_type"],
                    "payload": json.loads(e["event_payload_json"] or "{}"),
                    "created_at": e["created_at"],
                }
                for e in events
            ],
            "transactions": formatted_txs,
        }
