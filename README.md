# RAASTAVAANI

**Speak the breakdown. RaastaVaani turns it into a validated, human-confirmed logistics workflow.**

> **Simulation Boundary:** All GST / E-Way Bill updates and validity extension checks in this Round 2 prototype are **SIMULATED — NOT SUBMITTED TO GSTN**. RaastaVaani does not connect to live GSTN production portals, does not issue legal approvals, and does not generate official government certificates.

## What It Does
RaastaVaani is a multilingual voice-first logistics workflow assistant built for India's independent truck drivers and small fleet operators (1–5 trucks). When a vehicle breaks down during transit, the driver speaks naturally in **Hindi (`हिन्दी`)**, **Telugu (`తెలుగు`)**, or **English**. RaastaVaani extracts structured operational fields, checks field-level confidence, validates critical identifiers deterministically, requires explicit driver confirmation, executes an idempotent simulated E-Way Bill workflow, records an immutable audit trail, and generates a downloadable Unicode PDF report.

## Why It Exists
Over 70% of India's domestic freight moves by road ([NITI Aayog](https://www.niti.gov.in/sites/default/files/2021-06/FreightReportNationalLevel.pdf)), and 71% of commercial trucks are owned by small operators with 1–5 vehicles ([WRI India / UNESCAP](https://www.unescap.org/sites/default/d8files/event-documents/Session%202_WRI%20India_Aparna%20Vijaykumar.pdf)). Under [CGST Rule 138(10)](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter16/rule138_v1.00.html), consignments above ₹50,000 require valid E-Way Bills (1 day per 200 km) with an 8-hour pre/post-expiry extension window, and non-compliance risks detention and a 200% tax penalty under [CGST Section 129](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter19/section129_v1.00.html). Stranded highway drivers cannot reliably navigate multi-screen English web portals at midnight.

## Implementation Status

| Capability | Status | Evidence |
| --- | --- | --- |
| Voice provider abstraction (BHASHINI / Browser / Demo) | Implemented & Tested | `backend/app/voice/`, `frontend/src/hooks/useVoice.ts` |
| Hindi (`हिन्दी`), Telugu (`తెలుగు`), English | Implemented & Tested | Unit, integration, E2E tests + ReportLab Unicode PDF |
| Intent recognition (12 intents) & Entity extraction (8 fields) | Implemented & Tested | `backend/app/intelligence/` |
| Field-level confidence thresholds (`>=0.90` / `0.65–0.89` / `<0.65`) | Implemented & Tested | `backend/app/intelligence/confidence.py` |
| Deterministic Indian plate & 12-digit EWB validation | Implemented & Tested | `backend/app/domain/validators.py` |
| 12-state persisted workflow state machine | Implemented & Tested | `backend/app/workflows/` |
| Explicit human confirmation & idempotent GST simulation | Implemented & Tested | `backend/app/services/simulation.py` |
| ReportLab Unicode PDF report generation | Implemented & Verified | `backend/app/services/pdf_generator.py` |
| Fleet Operator Dashboard (live SQLite data) | Implemented & Verified | `backend/app/api/fleet.py`, `frontend/src/components/dashboard/` |
| Automated Backend Tests (Unit + Integration + E2E) | Verified (21/21 PASS) | `make verify` |
| Docker Compose & Frontend Production Build | Configured (Run Locally) | `docker-compose.yml`, `.github/workflows/ci.yml` |
| Live GSTN Production Submission | Explicitly Excluded (Simulated Only) | Future roadmap |

## Live Architecture

```mermaid
flowchart LR
    Driver --> WebApp[React Driver & Fleet UI]
    WebApp --> API[FastAPI /api/v1]
    API --> Voice[Voice Adapter: BHASHINI / Browser / Demo]
    API --> Intelligence[Multilingual Intent & Entity Extractor]
    Intelligence --> Validation[Deterministic Domain Validators]
    Validation --> Workflow[12-State Workflow Engine + Human Gate]
    Workflow --> Database[(SQLite 7 Tables + Audit Log)]
    Workflow --> Simulation[Idempotent GST Simulation Service]
    Simulation --> Report[ReportLab Unicode PDF]
```

## Core Workflow

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> SESSION_STARTED
    SESSION_STARTED --> BREAKDOWN_IDENTIFIED
    BREAKDOWN_IDENTIFIED --> COLLECTING_DETAILS
    COLLECTING_DETAILS --> AWAITING_CLARIFICATION: Missing or low confidence
    AWAITING_CLARIFICATION --> COLLECTING_DETAILS: Driver replies
    COLLECTING_DETAILS --> VALIDATING_DETAILS: All fields present
    VALIDATING_DETAILS --> AWAITING_CLARIFICATION: Validation error
    VALIDATING_DETAILS --> AWAITING_USER_CONFIRMATION: Validated
    AWAITING_USER_CONFIRMATION --> COLLECTING_DETAILS: Edit / Reject
    AWAITING_USER_CONFIRMATION --> READY_FOR_SIMULATION: Explicit driver confirm
    READY_FOR_SIMULATION --> SIMULATION_PROCESSING: Execute with Idempotency-Key
    SIMULATION_PROCESSING --> COMPLETED
    SIMULATION_PROCESSING --> FAILED
    COLLECTING_DETAILS --> CANCELLED
    AWAITING_CLARIFICATION --> CANCELLED
    AWAITING_USER_CONFIRMATION --> CANCELLED
    READY_FOR_SIMULATION --> CANCELLED
```

## Screenshots (Captured from Live Backend)

| Driver Voice Workspace (`NEEDS CLARIFICATION`) | Validated Review & Confirmation Gate |
| --- | --- |
| ![Driver Voice Workspace](docs/screenshots/driver-voice-workspace.png) | ![Review and Confirmation](docs/screenshots/review-and-confirmation.png) |

| Fleet Operator Dashboard (SQLite) | Generated ReportLab Simulation PDF |
| --- | --- |
| ![Fleet Dashboard](docs/screenshots/fleet-dashboard.png) | ![Generated PDF Report](docs/screenshots/generated-pdf-report.png) |

## Demo (8-Step Walkthrough)
1. Select **Hindi**, **Telugu**, or **English** on Driver Home.
2. Start the breakdown conversation (no API key required).
3. Report a breakdown via microphone, Browser Voice, Demo Mode, or manual text.
4. Answer RaastaVaani's short follow-up prompt for any missing or uncertain field.
5. Review all 6 extracted fields and confidence scores (`Missing` / `Uncertain` / `Valid` / `Confirmed`).
6. Confirm all critical identifiers after reviewing the `SIMULATED — NOT SUBMITTED TO GSTN` notice.
7. Execute the idempotent simulated E-Way Bill update.
8. Download the generated Unicode PDF report and view the logged case on the Fleet Dashboard.

## Quick Start & Docker

```bash
git clone <PUBLIC_REPOSITORY_URL>
cd raastavaani
docker compose up --build
```

- **Driver & Fleet UI:** `http://localhost:3000`
- **Backend API:** `http://localhost:8000`
- **Health Check:** `http://localhost:8000/health`
- **Swagger OpenAPI Docs:** `http://localhost:8000/docs`

## Environment
See `.env.example`. The system boots cleanly with `.env` completely absent and zero external API keys. Supply `BHASHINI_API_KEY`, `BHASHINI_USER_ID`, and `BHASHINI_BASE_URL` only when enabling live server-side BHASHINI ULCA calls.

## API & Database
- **REST API (`/api/v1`):** 15 endpoints documented in [`docs/api-contracts.md`](docs/api-contracts.md) and live at `/docs`.
- **SQLite Schema (7 Indexed Tables):** `driver_sessions`, `conversations`, `workflow_cases`, `workflow_events`, `demo_ewb_records`, `simulation_transactions`, `audit_logs` with UUID primary keys and UTC timestamps.

## Voice Providers & Fallback Architecture
```text
             ┌─ BHASHINI ULCA API (Primary when credentials configured)
Voice Layer ─┼─ Browser Web Speech API (Zero-key local browser fallback)
             └─ Deterministic Demo Mode (Explicitly labeled sample utterances)
```
See [`docs/model-dependencies.md`](docs/model-dependencies.md) for the complete dependency matrix.

## Testing & Quality Gate
```bash
make verify
```
Runs Python bytecode lint checks, all 21 backend unit/integration/E2E tests (`PYTHONPATH=. python3 -m unittest discover -s tests -v`), and Docker Compose validation when Docker is installed. Frontend tests run via `cd frontend && npm install && npm run build && npm test`. See [`docs/testing.md`](docs/testing.md).

## Project Structure
```text
raastavaani/
├── backend/          # FastAPI app, voice adapters, NLU, domain validators, state machine, PDF, tests
├── frontend/         # React + TypeScript + Vite + Tailwind CSS driver & fleet UI, Nginx, Dockerfile
├── docs/             # Architecture, workflow, API contracts, model deps, audit, demo script, screenshots
├── pitch/            # RaastaVaani_Round2_Pitch_Deck.pdf + editable HTML/SVG source
├── .github/          # CI workflow (ci.yml) and issue templates
├── docker-compose.yml
├── Makefile
├── .env.example
└── README.md
```

## Limitations & Security
- **Honest Limitations:** GST operations are strictly simulated against synthetic `demo_ewb_records`; no live GPS, FASTag, or GSTN production connectivity exists in Round 2. See [`docs/limitations.md`](docs/limitations.md).
- **Security Controls:** Parameterized SQLite queries, audio magic-byte & size validation (10 MB cap), no permanent raw audio storage, no secrets committed, `Idempotency-Key` duplicate prevention, and sanitized user-facing errors without stack traces.

## Roadmap (Future Capabilities — Not Yet Implemented)
- Authorized GST Suvidha Provider (GSP) / GSTN sandbox & production integration.
- WhatsApp voice-note and PSTN telephony channels for low-bandwidth 2G highway corridors.
- Optional GPS / FASTag timestamp corroboration and roadside assistance dispatch.

## Contributing
Issues and pull requests are welcome. Please use `.github/ISSUE_TEMPLATE/` and ensure `make verify` passes before opening a PR.
