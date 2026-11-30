# RaastaVaani

A multilingual voice-first logistics workflow assistant that converts a truck driver's spoken breakdown report into structured, validated, and human-approved digital actions.

> **SIMULATION DISCLAIMER:** All GST / E-Way Bill operations in this Round 2 prototype are **SIMULATED — NOT SUBMITTED TO GSTN**. RaastaVaani does not connect to official GSTN production servers, does not issue legal approvals, and does not generate official government certificates.

## Problem

Independent truck drivers and small fleet operators (1–5 trucks) carry the majority of India's road freight. When a vehicle suffers a mechanical breakdown or tyre burst during transit, drivers must coordinate replacement vehicles, E-Way Bill Part-B updates, and validity extensions under tight statutory windows—often at night on highways without easy access to desktop portals or English forms.

## Solution

RaastaVaani separates interpretation, validation, approval, and execution:

- **AI / NLU interprets** spoken Hindi, Telugu, or English into structured fields with field-level confidence.
- **Deterministic logic validates** Indian vehicle registrations, 12-digit E-Way Bill numbers, breakdown categories, and remaining distance.
- **The human confirms** every critical identifier before any action runs.
- **The workflow engine executes** an idempotent simulated E-Way Bill workflow, records an immutable audit trail, and generates a downloadable PDF report.

## Quick Start (Docker Compose)

No `.env` file or API keys are required.

```bash
git clone <PUBLIC_REPOSITORY_URL>
cd raastavaani
docker compose up --build
```

- **Driver & Fleet UI:** `http://localhost:3000`
- **Backend API:** `http://localhost:8000`
- **Health Check:** `http://localhost:8000/health`
- **Swagger API Docs:** `http://localhost:8000/docs`

## System Architecture

```mermaid
flowchart TD
    A[Driver speaks / types] --> B[Audio capture & Voice provider adapter]
    B --> C[Speech-to-Text: BHASHINI / Browser / Demo]
    C --> D[Conversation Orchestrator]
    D --> E[Intent & Entity Extraction]
    E --> F[Field Confidence Assessment]
    F --> G{All required fields valid?}
    G -- No --> H[Ask multilingual clarification]
    H --> A
    G -- Yes --> I[Driver reviews details]
    I --> J{Driver explicitly confirms?}
    J -- No --> K[Edit details or Cancel]
    K --> A
    J -- Yes --> L[Deterministic Workflow Engine]
    L --> M[Simulated GST / EWB Service]
    M --> N[SQLite + Immutable Audit Log]
    N --> O[ReportLab PDF Report & Fleet Dashboard]
```

## Workflow State Machine

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> SESSION_STARTED
    SESSION_STARTED --> BREAKDOWN_IDENTIFIED
    BREAKDOWN_IDENTIFIED --> COLLECTING_DETAILS
    COLLECTING_DETAILS --> AWAITING_CLARIFICATION: Missing or uncertain
    AWAITING_CLARIFICATION --> COLLECTING_DETAILS: Clarification received
    COLLECTING_DETAILS --> VALIDATING_DETAILS: All fields present
    VALIDATING_DETAILS --> AWAITING_CLARIFICATION: Validation failed
    VALIDATING_DETAILS --> AWAITING_USER_CONFIRMATION: Validated
    AWAITING_USER_CONFIRMATION --> COLLECTING_DETAILS: Reject / Edit
    AWAITING_USER_CONFIRMATION --> READY_FOR_SIMULATION: Driver confirms
    READY_FOR_SIMULATION --> SIMULATION_PROCESSING: Authorized with Idempotency-Key
    SIMULATION_PROCESSING --> COMPLETED
    SIMULATION_PROCESSING --> FAILED
    COLLECTING_DETAILS --> CANCELLED
    AWAITING_CLARIFICATION --> CANCELLED
    AWAITING_USER_CONFIRMATION --> CANCELLED
    READY_FOR_SIMULATION --> CANCELLED
```

## Implemented Features

- **Three Languages:** English, Hindi (`हिन्दी`), and Telugu (`తెలుగు`) across UI, NLU extraction (including Devanagari/Telugu numerals), SQLite persistence, and ReportLab Unicode PDF output.
- **Hybrid Voice Provider Layer:** `BhashiniProvider` (ULCA API adapter) → `BrowserFallbackProvider` (Web Speech API) → `DemoVoiceProvider` (explicitly labeled deterministic demo utterances).
- **Confidence-Aware Extraction:** Engineering thresholds (`>= 0.90` HIGH, `0.65–0.89` MEDIUM, `< 0.65` LOW) with mandatory human confirmation on critical identifiers.
- **12-State Deterministic Workflow Engine:** Persisted state transitions, cancellation support, and idempotency key protection against duplicate simulation runs.
- **ReportLab PDF Generation:** Branded simulation report clearly marked `SIMULATED — NOT SUBMITTED TO GSTN`.
- **Fleet Operator Dashboard:** Live SQLite view of active, pending-confirmation, and completed simulated cases with PDF report downloads.

## Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Nginx
- **Backend:** Python 3.11/3.12, FastAPI, Pydantic, SQLite3, ReportLab, HTTPX
- **Testing:** Python `unittest` / `pytest`, Vitest
- **Packaging:** Docker, Docker Compose

## Environment Variables

See `.env.example` for optional BHASHINI credentials and confidence thresholds. The application starts cleanly with `.env` absent.

## Running Tests

```bash
cd backend
PYTHONPATH=. python3 -m unittest discover -s tests -v
# or with pytest installed:
pytest -v
```

## Honest Limitations

- GST / E-Way Bill updates and validity extensions are **simulated** against synthetic fixtures (`demo_ewb_records`), not submitted to live GSTN APIs.
- BHASHINI live ASR/TTS requires registering credentials (`BHASHINI_API_KEY`, `BHASHINI_USER_ID`, `BHASHINI_BASE_URL`); without them, the app transparently uses Browser Web Speech API or explicit Demo Mode.
- No live GPS telemetry, FASTag integration, or real-time roadside assistance dispatch is included in Round 2.

## Future Roadmap (Not Yet Implemented)

- Authorized GST Suvidha Provider (GSP) / GSTN sandbox and production integration.
- Optional GPS/FASTag location corroboration and WhatsApp / PSTN telephony channels.
- Fleet ERP integration and roadside assistance partner dispatch.
