export type LanguageCode = 'en' | 'hi' | 'te';

export interface CapabilitiesResponse {
  supported_languages: Array<{ code: LanguageCode; name: string; native_name: string }>;
  voice: {
    active_provider: string;
    providers: Record<string, { available: boolean; requires_credentials: boolean }>;
  };
  demo_mode_enabled: boolean;
  available_workflows: string[];
  supported_output_formats: string[];
  gst_mode: string;
}

export interface SessionResponse {
  session_id: string;
  status: string;
  language: LanguageCode;
  driver_name?: string | null;
  created_at: string;
}

export interface BreakdownStartResponse {
  case_id: string;
  state: string;
  next_question: string;
  missing_fields: string[];
}

export interface MessageResponse {
  message_id: string;
  case_id: string;
  recognized_intent: string;
  intent_confidence: number;
  extracted_entities: Record<string, unknown>;
  field_confidence: Record<string, number>;
  workflow_state: string;
  assistant_response: string;
  next_question: string | null;
  missing_fields: string[];
  requires_confirmation: boolean;
}

export interface WorkflowCaseData {
  id: string;
  session_id: string;
  workflow_type: string;
  current_state: string;
  existing_vehicle_number: string | null;
  replacement_vehicle_number: string | null;
  ewb_number: string | null;
  location: string | null;
  breakdown_reason: string | null;
  remaining_distance_km: number | null;
  consignment_reference: string | null;
  created_at: string;
  updated_at: string;
}

export interface WorkflowDetailResponse {
  case: WorkflowCaseData;
  field_confidence: Record<string, number>;
  confirmed_fields: Record<string, boolean>;
  validation: {
    valid: boolean;
    errors: Array<{ field: string; code: string; message: string }>;
    warnings: string[];
    missing_fields: string[];
    uncertain_fields: string[];
    requires_confirmation: boolean;
  };
  transitions: Array<{
    id: string;
    previous_state: string;
    next_state: string;
    event_type: string;
    created_at: string;
  }>;
  transactions: Array<{
    id: string;
    status: string;
    simulation_reference: string;
    report_url: string;
    created_at: string;
  }>;
}

export interface SimulationResultResponse {
  transaction_id: string;
  status: string;
  simulation_reference: string;
  simulated_result: {
    disclaimer: string;
    is_simulated: boolean;
    submitted_to_gstn: boolean;
    rule_version: string;
    part_b_vehicle_update: Record<string, unknown>;
    validity_extension: {
      eligible_in_simulation: boolean;
      explanation: string;
      simulated_new_valid_until: string | null;
      remaining_distance_km: number;
    };
  };
  report_url: string;
  disclaimer: string;
  idempotent_replay: boolean;
  created_at: string;
}

export interface FleetDashboardResponse {
  data_source_label: string;
  total_cases: number;
  total_active_cases: number;
  pending_confirmation_cases: number;
  completed_simulations: number;
  status_distribution: Record<string, number>;
  recent_breakdowns: Array<{
    case_id: string;
    driver_name: string;
    language: string;
    state: string;
    existing_vehicle_number: string | null;
    replacement_vehicle_number: string | null;
    ewb_number: string | null;
    location: string | null;
    breakdown_reason: string | null;
    remaining_distance_km: number | null;
    report_url: string | null;
    updated_at: string;
    is_demo_data: boolean;
  }>;
}

export interface ChatTurn {
  id: string;
  role: 'driver' | 'assistant';
  text: string;
  language: LanguageCode;
  timestamp: string;
  provider?: string;
}
