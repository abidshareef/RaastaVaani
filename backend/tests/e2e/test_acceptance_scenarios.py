"""End-to-end acceptance tests (Scenarios A–H) verifying safety, multilingual flows, and clean startup."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient


class TestAcceptanceScenarios(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        os.environ["DATABASE_URL"] = f"sqlite:///{Path(self._tmpdir.name) / 'e2e.db'}"
        os.environ["REPORTS_DIR"] = str(Path(self._tmpdir.name) / "reports")
        for key in ("BHASHINI_API_KEY", "BHASHINI_USER_ID", "BHASHINI_BASE_URL"):
            os.environ.pop(key, None)

        from app.database.seed import seed_demo_data
        from app.database.session import init_db
        from app.main import app

        init_db()
        seed_demo_data()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_scenario_a_complete_voice_confirmed_workflow_and_pdf(self) -> None:
        sid = self.client.post("/api/v1/sessions", json={"language": "hi", "driver_name": "Ramesh"}).json()["session_id"]
        cid = self.client.post(f"/api/v1/sessions/{sid}/workflows/breakdown", json={}).json()["case_id"]

        turns = [
            "मेरी गाड़ी TS09 AB 1234 कामारेड्डी टोल पर खराब हो गई है, गियरबॉक्स फेल है",
            "दूसरी गाड़ी का नंबर TS08 CD 5678 है",
            "ई-वे बिल 123456789012 है और दूरी 180 किमी बाकी है",
            "हाँ, सब सही है",
        ]
        res = None
        for t in turns:
            r = self.client.post(f"/api/v1/sessions/{sid}/messages", json={"text": t, "language": "hi", "case_id": cid})
            self.assertEqual(r.status_code, 200)
            res = r.json()

        self.assertEqual(res["workflow_state"], "READY_FOR_SIMULATION")

        exec_r = self.client.post(
            f"/api/v1/workflows/{cid}/execute-simulation",
            headers={"Idempotency-Key": "e2e-sc-a-1"},
            json={
                "action_type": "PART_B_AND_EXTENSION_SIMULATION",
                "user_confirmation": True,
                "confirmation_timestamp": "2026-11-30T12:00:00Z",
            },
        )
        self.assertEqual(exec_r.status_code, 200)
        tx_id = exec_r.json()["transaction_id"]

        tx_get = self.client.get(f"/api/v1/transactions/{tx_id}")
        self.assertEqual(tx_get.status_code, 200)
        self.assertEqual(tx_get.json()["status"], "SIMULATED_SUCCESS")

        pdf_r = self.client.get(f"/api/v1/reports/{tx_id}")
        self.assertEqual(pdf_r.status_code, 200)
        self.assertTrue(pdf_r.content.startswith(b"%PDF-"))

    def test_scenario_b_missing_ewb_prompts_driver(self) -> None:
        sid = self.client.post("/api/v1/sessions", json={"language": "en"}).json()["session_id"]
        cid = self.client.post(f"/api/v1/sessions/{sid}/workflows/breakdown", json={}).json()["case_id"]

        r = self.client.post(
            f"/api/v1/sessions/{sid}/messages",
            json={
                "text": "My truck TS09AB1234 broke down near Kamareddy due to tyre puncture, replacement TS08CD5678, 150 km remaining",
                "language": "en",
                "case_id": cid,
            },
        ).json()
        self.assertEqual(r["workflow_state"], "AWAITING_CLARIFICATION")
        self.assertIn("ewb_number", r["missing_fields"])
        self.assertIn("E-Way Bill", r["assistant_response"])

    def test_scenario_c_invalid_vehicle_rejected(self) -> None:
        sid = self.client.post("/api/v1/sessions", json={"language": "en"}).json()["session_id"]
        cid = self.client.post(f"/api/v1/sessions/{sid}/workflows/breakdown", json={}).json()["case_id"]
        r = self.client.post(
            f"/api/v1/sessions/{sid}/messages",
            json={"text": "AB12", "language": "en", "case_id": cid},
        ).json()
        self.assertEqual(r["workflow_state"], "AWAITING_CLARIFICATION")

    def test_scenario_d_ambiguous_speech_clarified(self) -> None:
        sid = self.client.post("/api/v1/sessions", json={"language": "te"}).json()["session_id"]
        cid = self.client.post(f"/api/v1/sessions/{sid}/workflows/breakdown", json={}).json()["case_id"]
        r = self.client.post(
            f"/api/v1/sessions/{sid}/messages",
            json={"text": "హలో", "language": "te", "case_id": cid},
        ).json()
        self.assertEqual(r["recognized_intent"], "UNKNOWN")
        self.assertEqual(r["workflow_state"], "AWAITING_CLARIFICATION")

    def test_scenario_e_f_g_h_resume_duplicate_block_and_clean_startup(self) -> None:
        # Clean startup with zero API keys
        caps = self.client.get("/api/v1/capabilities").json()
        self.assertFalse(caps["voice"]["providers"]["bhashini"]["available"])
        self.assertTrue(caps["voice"]["providers"]["demo_mode"]["available"])

        # Create session and partially fill -> resume session via GET /sessions/{id}
        sid = self.client.post("/api/v1/sessions", json={"language": "en"}).json()["session_id"]
        cid = self.client.post(f"/api/v1/sessions/{sid}/workflows/breakdown", json={}).json()["case_id"]
        self.client.post(
            f"/api/v1/sessions/{sid}/messages",
            json={"text": "Truck TS09AB1234 broke down near Nizamabad, tyre burst", "language": "en", "case_id": cid},
        )
        resumed = self.client.get(f"/api/v1/sessions/{sid}").json()
        self.assertEqual(resumed["active_workflow"]["existing_vehicle_number"], "TS09AB1234")
        self.assertGreaterEqual(len(resumed["conversation_history"]), 2)

        # Complete remaining fields, confirm, execute once, then verify second execution with NEW key is blocked (409)
        self.client.post(
            f"/api/v1/sessions/{sid}/messages",
            json={"text": "Replacement TS08CD5678, EWB 789012345678, 145 km", "language": "en", "case_id": cid},
        )
        self.client.post(
            f"/api/v1/workflows/{cid}/confirm",
            json={"confirmed": True, "confirmed_fields": {}},
        )
        first = self.client.post(
            f"/api/v1/workflows/{cid}/execute-simulation",
            headers={"Idempotency-Key": "e2e-dup-1"},
            json={"action_type": "PART_B_AND_EXTENSION_SIMULATION", "user_confirmation": True, "confirmation_timestamp": "2026-11-30T12:05:00Z"},
        )
        self.assertEqual(first.status_code, 200)

        second_diff_key = self.client.post(
            f"/api/v1/workflows/{cid}/execute-simulation",
            headers={"Idempotency-Key": "e2e-dup-2"},
            json={"action_type": "PART_B_AND_EXTENSION_SIMULATION", "user_confirmation": True, "confirmation_timestamp": "2026-11-30T12:06:00Z"},
        )
        self.assertEqual(second_diff_key.status_code, 409)


if __name__ == "__main__":
    unittest.main()
