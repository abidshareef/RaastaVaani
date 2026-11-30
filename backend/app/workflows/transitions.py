"""Strict deterministic state transition table rejecting invalid transitions."""

from __future__ import annotations

from app.workflows.states import TERMINAL_STATES, WorkflowState


class InvalidStateTransitionError(ValueError):
    def __init__(self, current: WorkflowState, target: WorkflowState) -> None:
        self.current = current
        self.target = target
        super().__init__(f"Invalid workflow transition: {current.value} -> {target.value}")


ALLOWED_TRANSITIONS: dict[WorkflowState, frozenset[WorkflowState]] = {
    WorkflowState.IDLE: frozenset({WorkflowState.SESSION_STARTED, WorkflowState.CANCELLED}),
    WorkflowState.SESSION_STARTED: frozenset({WorkflowState.BREAKDOWN_IDENTIFIED, WorkflowState.CANCELLED}),
    WorkflowState.BREAKDOWN_IDENTIFIED: frozenset({WorkflowState.COLLECTING_DETAILS, WorkflowState.CANCELLED}),
    WorkflowState.COLLECTING_DETAILS: frozenset(
        {
            WorkflowState.COLLECTING_DETAILS,
            WorkflowState.AWAITING_CLARIFICATION,
            WorkflowState.VALIDATING_DETAILS,
            WorkflowState.CANCELLED,
            WorkflowState.FAILED,
        }
    ),
    WorkflowState.AWAITING_CLARIFICATION: frozenset(
        {
            WorkflowState.COLLECTING_DETAILS,
            WorkflowState.VALIDATING_DETAILS,
            WorkflowState.CANCELLED,
            WorkflowState.FAILED,
        }
    ),
    WorkflowState.VALIDATING_DETAILS: frozenset(
        {
            WorkflowState.AWAITING_CLARIFICATION,
            WorkflowState.AWAITING_USER_CONFIRMATION,
            WorkflowState.CANCELLED,
            WorkflowState.FAILED,
        }
    ),
    WorkflowState.AWAITING_USER_CONFIRMATION: frozenset(
        {
            WorkflowState.COLLECTING_DETAILS,
            WorkflowState.READY_FOR_SIMULATION,
            WorkflowState.CANCELLED,
            WorkflowState.FAILED,
        }
    ),
    WorkflowState.READY_FOR_SIMULATION: frozenset(
        {
            WorkflowState.SIMULATION_PROCESSING,
            WorkflowState.COLLECTING_DETAILS,
            WorkflowState.CANCELLED,
            WorkflowState.FAILED,
        }
    ),
    WorkflowState.SIMULATION_PROCESSING: frozenset(
        {
            WorkflowState.COMPLETED,
            WorkflowState.FAILED,
            WorkflowState.CANCELLED,
        }
    ),
    WorkflowState.COMPLETED: frozenset(),
    WorkflowState.FAILED: frozenset(),
    WorkflowState.CANCELLED: frozenset(),
}


def validate_transition(current: WorkflowState, target: WorkflowState) -> None:
    if current in TERMINAL_STATES:
        raise InvalidStateTransitionError(current, target)
    if target not in ALLOWED_TRANSITIONS.get(current, frozenset()):
        raise InvalidStateTransitionError(current, target)
