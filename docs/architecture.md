# RaastaVaani — Technical Architecture

## Architectural Pattern
RaastaVaani is implemented as a **modular monolith** separating concerns cleanly across frontend UI, FastAPI REST routes, voice provider adapters, deterministic domain validation, workflow orchestration, simulation execution, and SQLite persistence.

## Core Design Principle
> **AI interprets → Deterministic logic validates → Human confirms → Workflow engine executes.**

## System Flow
```mermaid
flowchart TD
    UI[React Mobile-First Driver UI] --> API[FastAPI REST /api/v1]
    API --> VOICE[Voice Provider Selector: BHASHINI / Browser / Demo]
    API --> ORCH[Workflow Orchestrator]
    ORCH --> NLU[Multilingual Intent & Entity Extractor]
    NLU --> CONF[Confidence Policy >=0.90 / 0.65-0.89 / <0.65]
    CONF --> VAL[Deterministic Domain Validators]
    VAL --> SM[12-State Workflow Machine]
    SM --> CONFIRM[Explicit Human Confirmation Gate]
    CONFIRM --> SIM[Idempotent GST Simulation Service]
    SIM --> DB[(SQLite 7-Table Store + Audit Log)]
    SIM --> PDF[ReportLab Unicode PDF Generator]
```

## Module Boundaries
- `backend/app/voice/`: Provider interfaces (`SpeechToTextProvider`, `TextToSpeechProvider`, `TranslationProvider`) and isolated adapters (`bhashini.py`, `browser_fallback.py`, `demo_provider.py`, `selector.py`).
- `backend/app/intelligence/`: Deterministic multilingual intent classifier (`intent.py`), entity extractor (`entities.py`), confidence classifier (`confidence.py`), and EN/HI/TE templates (`conversation.py`).
- `backend/app/domain/`: Indian vehicle plate & EWB validators (`validators.py`) and versioned GST simulation rules (`gst_rules.py`, `rule_versions.py`).
- `backend/app/workflows/`: 12-state enum (`states.py`), strict transition matrix (`transitions.py`), and orchestrator (`orchestrator.py`).
- `backend/app/services/`: Idempotent simulation (`simulation.py`), ReportLab PDF generator (`pdf_generator.py`), and append-only audit log (`audit.py`).
- `backend/app/database/`: 7-table indexed SQLite schema (`session.py`) and synthetic demo fixtures (`seed.py`).
