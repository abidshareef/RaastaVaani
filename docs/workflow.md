# RaastaVaani — Workflow State Machine

## States (12 Explicit States)
1. `IDLE`
2. `SESSION_STARTED`
3. `BREAKDOWN_IDENTIFIED`
4. `COLLECTING_DETAILS`
5. `VALIDATING_DETAILS`
6. `AWAITING_CLARIFICATION`
7. `AWAITING_USER_CONFIRMATION`
8. `READY_FOR_SIMULATION`
9. `SIMULATION_PROCESSING`
10. `COMPLETED`
11. `FAILED`
12. `CANCELLED`

## State Diagram
```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> SESSION_STARTED
    SESSION_STARTED --> BREAKDOWN_IDENTIFIED
    BREAKDOWN_IDENTIFIED --> COLLECTING_DETAILS
    COLLECTING_DETAILS --> AWAITING_CLARIFICATION: Missing or low confidence
    AWAITING_CLARIFICATION --> COLLECTING_DETAILS: Driver replies
    COLLECTING_DETAILS --> VALIDATING_DETAILS: All fields present
    VALIDATING_DETAILS --> AWAITING_CLARIFICATION: Invalid format
    VALIDATING_DETAILS --> AWAITING_USER_CONFIRMATION: Validation passed
    AWAITING_USER_CONFIRMATION --> COLLECTING_DETAILS: Driver edits / rejects
    AWAITING_USER_CONFIRMATION --> READY_FOR_SIMULATION: Explicit confirmation
    READY_FOR_SIMULATION --> SIMULATION_PROCESSING: Execute with Idempotency-Key
    SIMULATION_PROCESSING --> COMPLETED
    SIMULATION_PROCESSING --> FAILED
    COLLECTING_DETAILS --> CANCELLED
    AWAITING_CLARIFICATION --> CANCELLED
    AWAITING_USER_CONFIRMATION --> CANCELLED
    READY_FOR_SIMULATION --> CANCELLED
```

## Safety Invariants
- Invalid transitions raise `InvalidStateTransitionError` (HTTP 409).
- Every transition is persisted in `workflow_events`.
- Simulation execution strictly requires state `READY_FOR_SIMULATION` and `user_confirmation=true`.
- Duplicate execution is prevented by `Idempotency-Key` replay and terminal-state blocking.
