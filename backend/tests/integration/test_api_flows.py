"""API integration tests covering English, Hindi, Telugu full flows and negative safety cases."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient


class TestApiIntegrationFlows(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        os.environ["DATABASE_URL"] = f"sqlite:///{Path(self._tmpdir.name) / 'test.db'}"
        os.environ["REPORTS_DIR"] = str(Path(self._tmpdir.name) / "reports")
        os.environ["VOICE_PROVIDER"] = "auto"
        os.environ["BHASHINI_API_KEY"] = ""
        os.environ["BHASHINI_USER_ID"] = ""
        os.environ["BHASHINI_BASE_URL"] = ""

        from app.database.seed import seed_demo_data
        from app.database.session import init_db
        from app.main import app

        init_db()
        seed_demo_data()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def _run_full_flow(self, lang: str, messages: list[str], idem_key: str) -> dict:
        s_resp = self.client.post("/api/v1/sessions", json={"language": lang, "driver_name": f"Driver-{lang}"})
        self.assertEqual(s_resp.status_code, 201)
        session_id = s_resp.json()["session_id"]

        b_resp = self.client.post(f"/api/v1/sessions/{session_id}/workflows/breakdown", json={})
        self.assertEqual(b_resp.status_code, 201)
        case_id = b_resp.json()["case_id"]

        last_msg = None
        for text in messages:
            m_resp = self.client.post(
                f"/api/v1/sessions/{session_id}/messages",
                json={"text": text, "language": lang, "input_mode": "text", "case_id": case_id},
            )
            self.assertEqual(m_resp.status_code, 200)
            last_msg = m_resp.json()

        self.assertEqual(last_msg["workflow_state"], "AWAITING_USER_CONFIRMATION")
        self.assertTrue(last_msg["requires_confirmation"])

        # Validate endpoint
        v_resp = self.client.post(f"/api/v1/workflows/{case_id}/validate")
        self.assertEqual(v_resp.status_code, 200)
        self.assertTrue(v_resp.json()["valid"])

        # Reject unconfirmed execution
        unconfirmed_exec = self.client.post(
            f"/api/v1/workflows/{case_id}/execute-simulation",
            headers={"Idempotency-Key": f"{idem_key}-unconfirmed"},
            json={
                "action_type": "PART_B_AND_EXTENSION_SIMULATION",
                "user_confirmation": True,
                "confirmation_timestamp": "2026-11-30T10:00:00Z",
            },
        )
        self.assertEqual(unconfirmed_exec.status_code, 409)

        # Explicitly confirm
        c_resp = self.client.post(
            f"/api/v1/workflows/{case_id}/confirm",
            json={
                "confirmed": True,
                "confirmed_fields": {
                    "existing_vehicle_number": True,
                    "replacement_vehicle_number": True,
                    "ewb_number": True,
                    "location": True,
                    "breakdown_reason": True,
                    "remaining_distance_km": True,
                },
            },
        )
        self.assertEqual(c_resp.status_code, 200)
        self.assertEqual(c_resp.json()["state"], "READY_FOR_SIMULATION")

        # Execute simulation
        e_resp = self.client.post(
            f"/api/v1/workflows/{case_id}/execute-simulation",
            headers={"Idempotency-Key": idem_key},
            json={
                "action_type": "PART_B_AND_EXTENSION_SIMULATION",
                "user_confirmation": True,
                "confirmation_timestamp": "2026-11-30T10:00:00Z",
            },
        )
        self.assertEqual(e_resp.status_code, 200)
        tx = e_resp.json()
        self.assertEqual(tx["status"], "SIMULATED_SUCCESS")
        self.assertIn("SIMULATED", tx["disclaimer"])

        # Idempotent replay returns exact same transaction
        replay = self.client.post(
            f"/api/v1/workflows/{case_id}/execute-simulation",
            headers={"Idempotency-Key": idem_key},
            json={
                "action_type": "PART_B_AND_EXTENSION_SIMULATION",
                "user_confirmation": True,
                "confirmation_timestamp": "2026-11-30T10:00:00Z",
            },
        )
        self.assertEqual(replay.status_code, 200)
        self.assertEqual(replay.json()["transaction_id"], tx["transaction_id"])
        self.assertTrue(replay.json()["idempotent_replay"])

        # Download generated PDF
        pdf_resp = self.client.get(tx["report_url"])
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp.headers["content-type"], "application/pdf")
        self.assertTrue(pdf_resp.content.startswith(b"%PDF-"))

        return {"session_id": session_id, "case_id": case_id, "transaction": tx}

    def test_health_and_capabilities(self) -> None:
        h = self.client.get("/health")
        self.assertEqual(h.status_code, 200)
        self.assertEqual(h.json()["status"], "ok")
        self.assertEqual(h.json()["database"], "connected")

        c = self.client.get("/api/v1/capabilities")
        self.assertEqual(c.status_code, 200)
        langs = {item["code"] for item in c.json()["supported_languages"]}
        self.assertEqual(langs, {"en", "hi", "te"})

    def test_full_flow_english(self) -> None:
        self._run_full_flow(
            "en",
            [
                "My truck broke down near Kamareddy toll plaza due to tyre puncture",
                "TS09 AB 1234",
                "TS08 CD 5678",
                "123456789012",
                "180 km",
            ],
            idem_key="idem-en-001",
        )

    def test_full_flow_hindi(self) -> None:
        self._run_full_flow(
            "hi",
            [
                "मेरी गाड़ी कामारेड्डी टोल के पास खराब हो गई है, टायर पंचर हो गया है",
                "मेरी गाड़ी का नंबर TS09 AB 1234 है",
                "दूसरी गाड़ी TS08 CD 5678 है",
                "ई-वे बिल नंबर 123456789012 है",
                "बाकी दूरी 180 किमी है",
            ],
            idem_key="idem-hi-001",
        )

    def test_full_flow_telugu(self) -> None:
        self._run_full_flow(
            "te",
            [
                "నా లారీ కామారెడ్డి టోల్ ప్లాజా దగ్గర పాడైపోయింది, టైర్ పంక్చర్ అయింది",
                "నా వాహనం TS09 AB 1234",
                "కొత్త వాహనం TS08 CD 5678",
                "ఈ-వే బిల్ నంబర్ 123456789012",
                "మిగిలిన దూరం 180 కిమీ",
            ],
            idem_key="idem-te-001",
        )

    def test_negative_invalid_vehicle_rejection_and_cancel(self) -> None:
        s = self.client.post("/api/v1/sessions", json={"language": "en"}).json()
        sid = s["session_id"]
        b = self.client.post(f"/api/v1/sessions/{sid}/workflows/breakdown", json={}).json()
        cid = b["case_id"]

        # Send malformed vehicle number -> must stay in AWAITING_CLARIFICATION
        bad_v = self.client.post(
            f"/api/v1/sessions/{sid}/messages",
            json={"text": "XX99", "language": "en", "case_id": cid},
        ).json()
        self.assertEqual(bad_v["workflow_state"], "AWAITING_CLARIFICATION")

        # Cancel workflow
        cancel = self.client.post(
            f"/api/v1/sessions/{sid}/messages",
            json={"text": "Cancel workflow", "language": "en", "case_id": cid},
        ).json()
        self.assertEqual(cancel["workflow_state"], "CANCELLED")

    def test_negative_user_rejects_confirmation_and_edits(self) -> None:
        s = self.client.post("/api/v1/sessions", json={"language": "en"}).json()
        sid = s["session_id"]
        cid = self.client.post(f"/api/v1/sessions/{sid}/workflows/breakdown", json={}).json()["case_id"]
        for txt in [
            "Truck TS09AB1234 broke down near Kamareddy due to engine issue",
            "Replacement TS08CD5678",
            "EWB 123456789012",
            "200 km",
        ]:
            self.client.post(f"/api/v1/sessions/{sid}/messages", json={"text": txt, "language": "en", "case_id": cid})

        rej = self.client.post(
            f"/api/v1/workflows/{cid}/confirm",
            json={"confirmed": False, "confirmed_fields": {}},
        )
        self.assertEqual(rej.status_code, 200)
        self.assertEqual(rej.json()["state"], "COLLECTING_DETAILS")

    def test_audio_upload_demo_mode_and_invalid_payload(self) -> None:
        sid = self.client.post("/api/v1/sessions", json={"language": "hi"}).json()["session_id"]

        # Invalid non-audio payload must be rejected with 400
        bad = self.client.post(
            f"/api/v1/sessions/{sid}/audio",
            data={"language": "hi", "demo_mode": "true"},
            files={"audio": ("fake.wav", b"NOT_AN_AUDIO_FILE", "audio/wav")},
        )
        self.assertEqual(bad.status_code, 400)

        # Valid WAV header with explicit demo_mode=true returns demo Hindi transcript
        wav_bytes = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 32
        ok = self.client.post(
            f"/api/v1/sessions/{sid}/audio",
            data={"language": "hi", "demo_mode": "true", "demo_step": "report_breakdown"},
            files={"audio": ("sample.wav", wav_bytes, "audio/wav")},
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["provider"], "demo_mode")
        self.assertTrue(ok.json()["is_demo"])

        # Without demo_mode and without BHASHINI keys, returns 503 graceful guidance (never fakes live ASR)
        unavail = self.client.post(
            f"/api/v1/sessions/{sid}/audio",
            data={"language": "hi", "demo_mode": "false"},
            files={"audio": ("sample.wav", wav_bytes, "audio/wav")},
        )
        self.assertEqual(unavail.status_code, 503)

    def test_fleet_dashboard_and_cases_endpoints(self) -> None:
        dash = self.client.get("/api/v1/fleet/dashboard")
        self.assertEqual(dash.status_code, 200)
        self.assertGreaterEqual(dash.json()["total_cases"], 1)

        cases = self.client.get("/api/v1/fleet/cases?limit=10&offset=0")
        self.assertEqual(cases.status_code, 200)
        self.assertGreaterEqual(cases.json()["total"], 1)


if __name__ == "__main__":
    unittest.main()
