"""Pydantic request and response schemas for RaastaVaani REST API."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    voice_provider: str


class CreateSessionRequest(BaseModel):
    language: str = Field(default="en", description="Supported: en, hi, te")
    driver_name: Optional[str] = Field(default=None, max_length=100)


class CreateSessionResponse(BaseModel):
    session_id: str
    status: str
    language: str
    driver_name: Optional[str] = None
    created_at: str


class StartBreakdownRequest(BaseModel):
    consignment_reference: Optional[str] = Field(default=None, max_length=64)


class StartBreakdownResponse(BaseModel):
    case_id: str
    state: str
    next_question: str
    missing_fields: List[str]


class SendMessageRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1500)
    language: str = Field(default="en")
    input_mode: str = Field(default="text", description="voice | browser_voice | demo_voice | text")
    case_id: Optional[str] = None


class SendMessageResponse(BaseModel):
    message_id: str
    case_id: str
    recognized_intent: str
    intent_confidence: float
    extracted_entities: Dict[str, Any]
    field_confidence: Dict[str, float]
    workflow_state: str
    assistant_response: str
    next_question: Optional[str] = None
    missing_fields: List[str]
    requires_confirmation: bool


class AudioUploadResponse(BaseModel):
    transcript: str
    language: str
    provider: str
    confidence: Optional[float] = None
    processing_status: str
    is_demo: bool = False
    warning: Optional[str] = None


class ValidationErrorSchema(BaseModel):
    field: str
    code: str
    message: str


class ValidateWorkflowResponse(BaseModel):
    valid: bool
    errors: List[ValidationErrorSchema]
    warnings: List[str]
    missing_fields: List[str]
    uncertain_fields: List[str]
    requires_confirmation: bool


class ConfirmWorkflowRequest(BaseModel):
    confirmed: bool
    confirmed_fields: Dict[str, bool] = Field(default_factory=dict)
    corrections: Optional[Dict[str, Any]] = None


class ConfirmWorkflowResponse(BaseModel):
    state: str
    confirmed: bool
    next_action: str


class ExecuteSimulationRequest(BaseModel):
    action_type: str = Field(default="PART_B_AND_EXTENSION_SIMULATION")
    user_confirmation: bool
    confirmation_timestamp: str


class ExecuteSimulationResponse(BaseModel):
    transaction_id: str
    status: str
    simulation_reference: str
    simulated_result: Dict[str, Any]
    report_url: str
    disclaimer: str
    idempotent_replay: bool = False
    created_at: str
