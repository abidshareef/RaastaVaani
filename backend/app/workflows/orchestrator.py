"""Stateful conversation and breakdown workflow orchestrator.

Implements:
Speech/Text -> Intent & Entity Extraction -> Confidence Assessment ->
Deterministic Validation -> Clarification -> Human Confirmation -> Simulation
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Optional

from app.database.session import new_uuid, utc_now_iso
from app.domain.validators import REQUIRED_WORKFLOW_FIELDS, validate_case_fields
from app.intelligence.conversation import (
    cancelled_message,
    clarification_message,
    confirmation_prompt,
    confirmed_ready_message,
    question_for_field,
    rejected_message,
    unknown_message,
)
from app.intelligence.intent import recognize_intent
from app.services.audit import record_audit_event
from app.workflows.states import TERMINAL_STATES, WorkflowState
from app.workflows.transitions import validate_transition


def _transition(
    conn: sqlite3.Connection,
    case_id: str,
    current: WorkflowState,
    target: WorkflowState,
    event_type: str,
    payload: Optional[dict[str, Any]] = None,
) -> WorkflowState:
    if current == target and target == WorkflowState.COLLECTING_DETAILS:
        return current
    validate_transition(current, target)
    now = utc_now_iso()
    conn.execute(
        "UPDATE workflow_cases SET current_state = ?, updated_at = ? WHERE id = ?",
        (target.value, now, case_id),
    )
    conn.execute(
        """
        INSERT INTO workflow_events (id, case_id, previous_state, next_state, event_type, event_payload_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (new_uuid(), case_id, current.value, target.value, event_type, json.dumps(payload or {}, ensure_ascii=False), now),
    )
    return target


def _next_missing_field(case_dict: dict[str, Any]) -> Optional[str]:
    for f in REQUIRED_WORKFLOW_FIELDS:
        val = case_dict.get(f)
        if val is None or (isinstance(val, str) and not val.strip()):
            return f
    return None


def start_breakdown_workflow(
    conn: sqlite3.Connection,
    session_id: str,
    consignment_reference: Optional[str] = None,
) -> dict[str, Any]:
    session_row = conn.execute("SELECT * FROM driver_sessions WHERE id = ?", (session_id,)).fetchone()
    if not session_row:
        raise KeyError("Session not found")

    language = session_row["language"]
    now = utc_now_iso()
    case_id = new_uuid()

    conn.execute(
        """
        INSERT INTO workflow_cases (
            id, session_id, workflow_type, current_state, consignment_reference,
            field_confidence_json, confirmed_fields_json, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (case_id, session_id, "VEHICLE_BREAKDOWN", WorkflowState.SESSION_STARTED.value, consignment_reference, "{}", "{}", now, now),
    )
    # Transition SESSION_STARTED -> BREAKDOWN_IDENTIFIED -> COLLECTING_DETAILS
    state = _transition(conn, case_id, WorkflowState.SESSION_STARTED, WorkflowState.BREAKDOWN_IDENTIFIED, "BREAKDOWN_WORKFLOW_STARTED")
    state = _transition(conn, case_id, state, WorkflowState.COLLECTING_DETAILS, "COLLECTION_INITIALIZED")

    record_audit_event(
        conn,
        action="BREAKDOWN_WORKFLOW_CREATED",
        actor="driver",
        details={"consignment_reference": consignment_reference, "language": language},
        session_id=session_id,
        case_id=case_id,
    )

    first_q = question_for_field("existing_vehicle_number", language)
    return {
        "case_id": case_id,
        "state": state.value,
        "next_question": first_q,
        "missing_fields": list(REQUIRED_WORKFLOW_FIELDS),
    }


def process_driver_message(
    conn: sqlite3.Connection,
    session_id: str,
    text: str,
    language: str,
    input_mode: str = "text",
    voice_provider: str = "text_fallback",
    case_id: Optional[str] = None,
) -> dict[str, Any]:
    session_row = conn.execute("SELECT * FROM driver_sessions WHERE id = ?", (session_id,)).fetchone()
    if not session_row:
        raise KeyError("Session not found")

    effective_lang = language or session_row["language"] or "en"
    if effective_lang != session_row["language"]:
        conn.execute(
            "UPDATE driver_sessions SET language = ?, updated_at = ? WHERE id = ?",
            (effective_lang, utc_now_iso(), session_id),
        )

    # Locate active case or create one automatically
    if case_id:
        case_row = conn.execute("SELECT * FROM workflow_cases WHERE id = ? AND session_id = ?", (case_id, session_id)).fetchone()
    else:
        case_row = conn.execute(
            "SELECT * FROM workflow_cases WHERE session_id = ? ORDER BY created_at DESC LIMIT 1",
            (session_id,),
        ).fetchone()

    if not case_row:
        started = start_breakdown_workflow(conn, session_id)
        case_id = started["case_id"]
        case_row = conn.execute("SELECT * FROM workflow_cases WHERE id = ?", (case_id,)).fetchone()

    case_dict = dict(case_row)
    case_id = case_dict["id"]
    current_state = WorkflowState(case_dict["current_state"])
    field_conf: dict[str, float] = json.loads(case_dict["field_confidence_json"] or "{}")
    confirmed_fields: dict[str, bool] = json.loads(case_dict["confirmed_fields_json"] or "{}")

    expected_field = _next_missing_field(case_dict)
    intent_res = recognize_intent(
        text=text,
        language=effective_lang,
        expected_field=expected_field,
        current_state=current_state.value,
        existing_state=case_dict,
    )

    # Persist driver message
    msg_id = new_uuid()
    conn.execute(
        """
        INSERT INTO conversations (id, session_id, role, original_text, normalized_text, language, voice_provider, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (msg_id, session_id, "driver", text, intent_res.normalized_text, effective_lang, voice_provider, utc_now_iso()),
    )

    # Handle terminal states gracefully
    if current_state in TERMINAL_STATES:
        reply = "This workflow case is already finalized. Please start a new breakdown workflow."
        _save_assistant_message(conn, session_id, reply, effective_lang, voice_provider)
        return {
            "message_id": msg_id,
            "case_id": case_id,
            "recognized_intent": intent_res.intent,
            "intent_confidence": intent_res.intent_confidence,
            "extracted_entities": {},
            "field_confidence": field_conf,
            "workflow_state": current_state.value,
            "assistant_response": reply,
            "next_question": None,
            "missing_fields": [],
            "requires_confirmation": False,
        }

    # Handle Cancellation
    if intent_res.intent == "CANCEL_WORKFLOW":
        current_state = _transition(conn, case_id, current_state, WorkflowState.CANCELLED, "USER_CANCELLED")
        record_audit_event(conn, "WORKFLOW_CANCELLED", "driver", {"text": text}, session_id=session_id, case_id=case_id)
        reply = cancelled_message(effective_lang)
        _save_assistant_message(conn, session_id, reply, effective_lang, voice_provider)
        return {
            "message_id": msg_id,
            "case_id": case_id,
            "recognized_intent": intent_res.intent,
            "intent_confidence": intent_res.intent_confidence,
            "extracted_entities": {},
            "field_confidence": field_conf,
            "workflow_state": current_state.value,
            "assistant_response": reply,
            "next_question": None,
            "missing_fields": [],
            "requires_confirmation": False,
        }

    # Handle Confirmation / Rejection when in AWAITING_USER_CONFIRMATION
    if current_state == WorkflowState.AWAITING_USER_CONFIRMATION:
        if intent_res.intent == "CONFIRM_DETAILS":
            confirmed_fields = {f: True for f in REQUIRED_WORKFLOW_FIELDS}
            conn.execute(
                "UPDATE workflow_cases SET confirmed_fields_json = ?, updated_at = ? WHERE id = ?",
                (json.dumps(confirmed_fields), utc_now_iso(), case_id),
            )
            current_state = _transition(conn, case_id, current_state, WorkflowState.READY_FOR_SIMULATION, "USER_CONFIRMED_VOICE")
            record_audit_event(conn, "DETAILS_CONFIRMED", "driver", {"via": input_mode}, session_id=session_id, case_id=case_id)
            reply = confirmed_ready_message(effective_lang)
            _save_assistant_message(conn, session_id, reply, effective_lang, voice_provider)
            return {
                "message_id": msg_id,
                "case_id": case_id,
                "recognized_intent": intent_res.intent,
                "intent_confidence": intent_res.intent_confidence,
                "extracted_entities": {},
                "field_confidence": field_conf,
                "workflow_state": current_state.value,
                "assistant_response": reply,
                "next_question": None,
                "missing_fields": [],
                "requires_confirmation": False,
            }
        if intent_res.intent == "REJECT_DETAILS":
            current_state = _transition(conn, case_id, current_state, WorkflowState.COLLECTING_DETAILS, "USER_REJECTED_FOR_EDIT")
            record_audit_event(conn, "DETAILS_REJECTED", "driver", {"text": text}, session_id=session_id, case_id=case_id)
            reply = rejected_message(effective_lang)
            _save_assistant_message(conn, session_id, reply, effective_lang, voice_provider)
            return {
                "message_id": msg_id,
                "case_id": case_id,
                "recognized_intent": intent_res.intent,
                "intent_confidence": intent_res.intent_confidence,
                "extracted_entities": {},
                "field_confidence": field_conf,
                "workflow_state": current_state.value,
                "assistant_response": reply,
                "next_question": reply,
                "missing_fields": [],
                "requires_confirmation": False,
            }

    # Merge extracted entities into case
    extracted = intent_res.extraction.entities
    extracted_conf = intent_res.extraction.field_confidence

    if current_state == WorkflowState.AWAITING_CLARIFICATION:
        current_state = _transition(conn, case_id, current_state, WorkflowState.COLLECTING_DETAILS, "CLARIFICATION_RECEIVED")

    updatable = (
        "existing_vehicle_number",
        "replacement_vehicle_number",
        "ewb_number",
        "location",
        "breakdown_reason",
        "remaining_distance_km",
        "consignment_reference",
    )
    for key in updatable:
        if key in extracted:
            case_dict[key] = extracted[key]
            field_conf[key] = float(extracted_conf.get(key, 0.85))
            # Reset confirmation whenever a field changes
            confirmed_fields[key] = False

    if "driver_name" in extracted:
        conn.execute(
            "UPDATE driver_sessions SET driver_name = ?, updated_at = ? WHERE id = ?",
            (extracted["driver_name"], utc_now_iso(), session_id),
        )

    conn.execute(
        """
        UPDATE workflow_cases SET
            existing_vehicle_number = ?,
            replacement_vehicle_number = ?,
            ewb_number = ?,
            location = ?,
            breakdown_reason = ?,
            remaining_distance_km = ?,
            consignment_reference = ?,
            field_confidence_json = ?,
            confirmed_fields_json = ?,
            updated_at = ?
        WHERE id = ?
        """,
        (
            case_dict.get("existing_vehicle_number"),
            case_dict.get("replacement_vehicle_number"),
            case_dict.get("ewb_number"),
            case_dict.get("location"),
            case_dict.get("breakdown_reason"),
            case_dict.get("remaining_distance_km"),
            case_dict.get("consignment_reference"),
            json.dumps(field_conf),
            json.dumps(confirmed_fields),
            utc_now_iso(),
            case_id,
        ),
    )

    # Validate current case state deterministically
    val_res = validate_case_fields(case_dict, field_conf, confirmed_fields)

    if val_res.errors:
        err = val_res.errors[0]
        if current_state == WorkflowState.COLLECTING_DETAILS:
            current_state = _transition(conn, case_id, current_state, WorkflowState.VALIDATING_DETAILS, "VALIDATION_CHECK")
        if current_state == WorkflowState.VALIDATING_DETAILS:
            current_state = _transition(
                conn, case_id, current_state, WorkflowState.AWAITING_CLARIFICATION, "VALIDATION_FAILED", {"error": err.message}
            )
        reply = clarification_message(err.field, err.message, effective_lang)
        next_q = question_for_field(err.field, effective_lang)
    elif val_res.uncertain_fields:
        uf = val_res.uncertain_fields[0]
        if current_state == WorkflowState.COLLECTING_DETAILS:
            current_state = _transition(
                conn, case_id, current_state, WorkflowState.AWAITING_CLARIFICATION, "LOW_CONFIDENCE_CLARIFICATION", {"field": uf}
            )
        reply = clarification_message(uf, "low confidence", effective_lang)
        next_q = question_for_field(uf, effective_lang)
    elif val_res.missing_fields:
        next_field = val_res.missing_fields[0]
        if current_state == WorkflowState.COLLECTING_DETAILS:
            current_state = _transition(
                conn, case_id, current_state, WorkflowState.AWAITING_CLARIFICATION, "MISSING_FIELD_PROMPT", {"missing": val_res.missing_fields}
            )
        if intent_res.intent == "UNKNOWN" and not extracted:
            reply = unknown_message(next_field, effective_lang)
        else:
            reply = question_for_field(next_field, effective_lang)
        next_q = question_for_field(next_field, effective_lang)
    else:
        # All required fields present, valid, and above clarification threshold -> VALIDATING -> AWAITING_USER_CONFIRMATION
        if current_state in (WorkflowState.COLLECTING_DETAILS, WorkflowState.AWAITING_CLARIFICATION):
            current_state = _transition(conn, case_id, current_state, WorkflowState.VALIDATING_DETAILS, "ALL_FIELDS_COLLECTED")
        if current_state == WorkflowState.VALIDATING_DETAILS:
            current_state = _transition(conn, case_id, current_state, WorkflowState.AWAITING_USER_CONFIRMATION, "VALIDATION_PASSED")
        reply = confirmation_prompt(case_dict, effective_lang)
        next_q = reply

    _save_assistant_message(conn, session_id, reply, effective_lang, voice_provider)

    return {
        "message_id": msg_id,
        "case_id": case_id,
        "recognized_intent": intent_res.intent,
        "intent_confidence": intent_res.intent_confidence,
        "extracted_entities": extracted,
        "field_confidence": field_conf,
        "workflow_state": current_state.value,
        "assistant_response": reply,
        "next_question": next_q,
        "missing_fields": val_res.missing_fields,
        "requires_confirmation": current_state == WorkflowState.AWAITING_USER_CONFIRMATION,
    }


def _save_assistant_message(
    conn: sqlite3.Connection,
    session_id: str,
    text: str,
    language: str,
    voice_provider: str,
) -> None:
    conn.execute(
        """
        INSERT INTO conversations (id, session_id, role, original_text, normalized_text, language, voice_provider, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (new_uuid(), session_id, "assistant", text, text, language, voice_provider, utc_now_iso()),
    )


def confirm_workflow_case(
    conn: sqlite3.Connection,
    case_id: str,
    confirmed: bool,
    confirmed_fields: dict[str, bool],
    corrections: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    case_row = conn.execute("SELECT * FROM workflow_cases WHERE id = ?", (case_id,)).fetchone()
    if not case_row:
        raise KeyError("Workflow case not found")

    case_dict = dict(case_row)
    current_state = WorkflowState(case_dict["current_state"])
    field_conf: dict[str, float] = json.loads(case_dict["field_confidence_json"] or "{}")
    stored_confirmed: dict[str, bool] = json.loads(case_dict["confirmed_fields_json"] or "{}")

    if corrections:
        for k, v in corrections.items():
            if k in REQUIRED_WORKFLOW_FIELDS or k == "consignment_reference":
                case_dict[k] = v
                field_conf[k] = 1.0
        conn.execute(
            """
            UPDATE workflow_cases SET
                existing_vehicle_number = ?, replacement_vehicle_number = ?, ewb_number = ?,
                location = ?, breakdown_reason = ?, remaining_distance_km = ?,
                field_confidence_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                case_dict.get("existing_vehicle_number"),
                case_dict.get("replacement_vehicle_number"),
                case_dict.get("ewb_number"),
                case_dict.get("location"),
                case_dict.get("breakdown_reason"),
                case_dict.get("remaining_distance_km"),
                json.dumps(field_conf),
                utc_now_iso(),
                case_id,
            ),
        )

    if not confirmed:
        if current_state == WorkflowState.AWAITING_USER_CONFIRMATION:
            current_state = _transition(conn, case_id, current_state, WorkflowState.COLLECTING_DETAILS, "USER_REJECTED_CONFIRMATION")
        record_audit_event(conn, "CONFIRMATION_REJECTED", "driver", {"corrections": corrections or {}}, session_id=case_dict["session_id"], case_id=case_id)
        return {
            "state": current_state.value,
            "confirmed": False,
            "next_action": "COLLECT_OR_EDIT_DETAILS",
        }

    # Validate before allowing confirmation
    stored_confirmed.update(confirmed_fields or {f: True for f in REQUIRED_WORKFLOW_FIELDS})
    val_res = validate_case_fields(case_dict, field_conf, stored_confirmed)
    if not val_res.valid:
        raise ValueError(
            "Cannot confirm incomplete or invalid fields: "
            + ", ".join([e.message for e in val_res.errors] + [f"missing {m}" for m in val_res.missing_fields])
        )

    conn.execute(
        "UPDATE workflow_cases SET confirmed_fields_json = ?, updated_at = ? WHERE id = ?",
        (json.dumps(stored_confirmed), utc_now_iso(), case_id),
    )

    if current_state in (WorkflowState.COLLECTING_DETAILS, WorkflowState.AWAITING_CLARIFICATION):
        current_state = _transition(conn, case_id, current_state, WorkflowState.VALIDATING_DETAILS, "DIRECT_VALIDATION")
    if current_state == WorkflowState.VALIDATING_DETAILS:
        current_state = _transition(conn, case_id, current_state, WorkflowState.AWAITING_USER_CONFIRMATION, "DIRECT_VALIDATION_PASSED")
    if current_state == WorkflowState.AWAITING_USER_CONFIRMATION:
        current_state = _transition(conn, case_id, current_state, WorkflowState.READY_FOR_SIMULATION, "USER_EXPLICIT_CONFIRMATION")

    record_audit_event(
        conn,
        action="USER_EXPLICIT_CONFIRMATION",
        actor="driver",
        details={"confirmed_fields": stored_confirmed},
        session_id=case_dict["session_id"],
        case_id=case_id,
    )
    return {
        "state": current_state.value,
        "confirmed": True,
        "next_action": "EXECUTE_SIMULATION",
    }
