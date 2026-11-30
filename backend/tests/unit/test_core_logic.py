"""Unit tests for intent recognition, entity extraction, validation, confidence, and state transitions."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app.domain.gst_rules import SIMULATION_BANNER, evaluate_simulated_gst_workflow
from app.domain.validators import (
    is_valid_ewb_number,
    is_valid_indian_vehicle_number,
    validate_case_fields,
)
from app.intelligence.confidence import classify_confidence, requires_clarification, requires_confirmation
from app.intelligence.entities import extract_entities
from app.intelligence.intent import recognize_intent
from app.services.pdf_generator import generate_simulation_pdf
from app.workflows.states import WorkflowState
from app.workflows.transitions import InvalidStateTransitionError, validate_transition


class TestCoreLogic(unittest.TestCase):
    def test_indian_vehicle_validation(self) -> None:
        self.assertTrue(is_valid_indian_vehicle_number("TS09 AB 1234"))
        self.assertTrue(is_valid_indian_vehicle_number("AP28CD5678"))
        self.assertTrue(is_valid_indian_vehicle_number("22BH1234AA"))
        self.assertFalse(is_valid_indian_vehicle_number("INVALID12"))
        self.assertFalse(is_valid_indian_vehicle_number("12345"))

    def test_ewb_validation(self) -> None:
        self.assertTrue(is_valid_ewb_number("123456789012"))
        self.assertTrue(is_valid_ewb_number("1234-5678-9012"))
        self.assertFalse(is_valid_ewb_number("12345"))
        self.assertFalse(is_valid_ewb_number("ABC456789012"))

    def test_confidence_thresholds(self) -> None:
        self.assertEqual(classify_confidence(0.95), "HIGH")
        self.assertEqual(classify_confidence(0.75), "MEDIUM")
        self.assertEqual(classify_confidence(0.50), "LOW")
        self.assertTrue(requires_clarification("ewb_number", 0.55))
        self.assertFalse(requires_clarification("ewb_number", 0.70))
        # Critical identifiers always require human confirmation even at HIGH confidence
        self.assertTrue(requires_confirmation("ewb_number", 0.99))
        self.assertTrue(requires_confirmation("existing_vehicle_number", 0.98))
        self.assertTrue(requires_confirmation("replacement_vehicle_number", 0.98))

    def test_multilingual_intent_and_entity_extraction(self) -> None:
        en_res = recognize_intent("My truck TS09 AB 1234 broke down near Kamareddy due to tyre puncture", "en")
        self.assertEqual(en_res.intent, "REPORT_BREAKDOWN")
        self.assertEqual(en_res.extraction.entities["existing_vehicle_number"], "TS09AB1234")
        self.assertEqual(en_res.extraction.entities["breakdown_reason"], "tyre_damage")

        hi_res = recognize_intent("मेरी गाड़ी कामारेड्डी टोल के पास खराब हो गई है, ई-वे बिल 123456789012", "hi")
        self.assertEqual(hi_res.intent, "REPORT_BREAKDOWN")
        self.assertEqual(hi_res.extraction.entities["ewb_number"], "123456789012")

        te_res = recognize_intent("నా లారీ కామారెడ్డి టోల్ దగ్గర పాడైపోయింది, కొత్త వాహనం TS08 CD 5678", "te")
        self.assertEqual(te_res.intent, "REPORT_BREAKDOWN")
        self.assertEqual(te_res.extraction.entities["replacement_vehicle_number"], "TS08CD5678")

        cancel_res = recognize_intent("वर्कफ़्लो रद्द करें", "hi")
        self.assertEqual(cancel_res.intent, "CANCEL_WORKFLOW")

    def test_devanagari_and_telugu_numerals_extraction(self) -> None:
        hi_nums = extract_entities("ई-वे बिल नंबर १२३४५६७८९०१२ है", expected_field="ewb_number")
        self.assertEqual(hi_nums.entities.get("ewb_number"), "123456789012")

        te_nums = extract_entities("మిగిలిన దూరం ౧౮౦ కిమీ", expected_field="remaining_distance_km")
        self.assertEqual(te_nums.entities.get("remaining_distance_km"), 180.0)

    def test_workflow_state_transitions(self) -> None:
        validate_transition(WorkflowState.IDLE, WorkflowState.SESSION_STARTED)
        validate_transition(WorkflowState.AWAITING_USER_CONFIRMATION, WorkflowState.READY_FOR_SIMULATION)
        with self.assertRaises(InvalidStateTransitionError):
            validate_transition(WorkflowState.COLLECTING_DETAILS, WorkflowState.SIMULATION_PROCESSING)
        with self.assertRaises(InvalidStateTransitionError):
            validate_transition(WorkflowState.COMPLETED, WorkflowState.COLLECTING_DETAILS)

    def test_validation_engine_catches_missing_and_invalid(self) -> None:
        res = validate_case_fields(
            {
                "existing_vehicle_number": "BADPLATE",
                "replacement_vehicle_number": None,
                "ewb_number": "12345",
                "location": "Hyderabad",
                "breakdown_reason": "tyre_damage",
                "remaining_distance_km": -10,
            },
            field_confidence={"existing_vehicle_number": 0.9, "ewb_number": 0.9},
            confirmed_fields={},
        )
        self.assertFalse(res.valid)
        self.assertIn("replacement_vehicle_number", res.missing_fields)
        error_fields = {e.field for e in res.errors}
        self.assertIn("existing_vehicle_number", error_fields)
        self.assertIn("ewb_number", error_fields)
        self.assertIn("remaining_distance_km", error_fields)

    def test_gst_simulation_disclaimer_and_pdf_generation(self) -> None:
        case_data = {
            "id": "case-test-001",
            "existing_vehicle_number": "TS09AB1234",
            "replacement_vehicle_number": "TS08CD5678",
            "ewb_number": "123456789012",
            "location": "कामारेड्डी टोल / కామారెడ్డి టోల్, NH-44",
            "breakdown_reason": "tyre_damage",
            "remaining_distance_km": 180.0,
        }
        sim_res = evaluate_simulated_gst_workflow(case_data, None)
        self.assertEqual(sim_res["disclaimer"], SIMULATION_BANNER)
        self.assertFalse(sim_res["submitted_to_gstn"])

        with tempfile.TemporaryDirectory() as tmpdir:
            os.environ["REPORTS_DIR"] = tmpdir
            pdf_path = generate_simulation_pdf(
                transaction_id="tx-unit-test",
                simulation_reference="RV-SIM-UNIT0001",
                case_data=case_data,
                simulated_result=sim_res,
                audit_events=[{"created_at": "2026-11-30T10:00:00Z", "action": "SIMULATION_EXECUTED", "actor": "driver"}],
                created_at="2026-11-30T10:00:00Z",
            )
            self.assertTrue(Path(pdf_path).is_file())
            self.assertGreater(Path(pdf_path).stat().st_size, 1500)


if __name__ == "__main__":
    unittest.main()
