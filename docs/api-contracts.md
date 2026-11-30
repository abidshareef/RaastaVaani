# RaastaVaani — API Contracts (`/api/v1`)

Interactive Swagger UI is served at `http://localhost:8000/docs`.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` & `/api/v1/health` | Service status, version, SQLite health, active voice provider |
| `GET` | `/api/v1/capabilities` | Supported languages (`en`, `hi`, `te`), voice provider statuses, workflows |
| `POST` | `/api/v1/sessions` | Create driver session (`language`, optional `driver_name`) |
| `GET` | `/api/v1/sessions/{session_id}` | Retrieve session, active workflow, and conversation history |
| `POST` | `/api/v1/sessions/{session_id}/workflows/breakdown` | Initialize breakdown workflow (`case_id`, initial question, missing fields) |
| `POST` | `/api/v1/sessions/{session_id}/messages` | Submit driver utterance; returns intent, entities, confidence, state, assistant reply |
| `POST` | `/api/v1/sessions/{session_id}/audio` | Upload validated audio (`multipart/form-data`); returns transcript & provider |
| `POST` | `/api/v1/workflows/{case_id}/validate` | Run deterministic validation engine on collected fields |
| `POST` | `/api/v1/workflows/{case_id}/confirm` | Record explicit driver confirmation or rejection/corrections |
| `POST` | `/api/v1/workflows/{case_id}/execute-simulation` | Execute idempotent simulated GST workflow (`Idempotency-Key` header required) |
| `GET` | `/api/v1/workflows/{case_id}` | Fetch full case fields, confidence, validation, transitions, and transactions |
| `GET` | `/api/v1/fleet/dashboard` | Fleet summary counts and recent breakdown records (labeled synthetic/demo) |
| `GET` | `/api/v1/fleet/cases` | Paginated workflow case listing with optional `status` filter |
| `GET` | `/api/v1/transactions/{transaction_id}` | Fetch simulation transaction payload and status |
| `GET` | `/api/v1/reports/{transaction_id}` | Download generated ReportLab PDF report (`application/pdf`) |
