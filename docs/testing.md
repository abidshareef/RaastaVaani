# RaastaVaani — Testing Guide & Verified Results

## Running Backend Tests
```bash
cd backend
PYTHONPATH=. python3 -m unittest discover -s tests -v
# Or with pytest:
pytest -v
```

## Running Frontend Tests
```bash
cd frontend
npm install
npm test
```

## Verified Backend Test Coverage (21 Automated Tests)
- **Unit Tests (`backend/tests/unit/test_core_logic.py`):** 8 tests covering Indian state & BH vehicle validation, 12-digit EWB validation, confidence thresholds (`>=0.90`, `0.65-0.89`, `<0.65`), EN/HI/TE intent & entity extraction, Devanagari & Telugu numeral normalization, strict state transitions, domain validation errors, GST simulation disclaimers, and ReportLab Unicode PDF generation.
- **Integration Tests (`backend/tests/integration/test_api_flows.py`):** 8 tests covering `/health` & `/capabilities`, full end-to-end flows in **English**, **Hindi**, and **Telugu** (session -> breakdown -> messages -> validate -> block unconfirmed execution -> confirm -> execute simulation -> idempotent replay -> PDF download), invalid vehicle rejection + cancellation, user confirmation rejection/edit, audio magic-byte validation + demo mode + graceful 503 when BHASHINI is unconfigured, and Fleet Dashboard endpoints.
- **E2E Acceptance Tests (`backend/tests/e2e/test_acceptance_scenarios.py`):** 5 multi-step acceptance suites covering Scenarios A–H (voice-confirmed Hindi flow, missing EWB prompt, invalid vehicle rejection, ambiguous Telugu utterance clarification, session resume, duplicate execution blocking across new idempotency keys, and zero-key clean startup).
