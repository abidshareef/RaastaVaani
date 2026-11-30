import type {
  BreakdownStartResponse,
  CapabilitiesResponse,
  FleetDashboardResponse,
  LanguageCode,
  MessageResponse,
  SessionResponse,
  SimulationResultResponse,
  WorkflowDetailResponse,
} from '../types/api';

const API_BASE = '/api/v1';

async function requestJson<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body && body.detail) detail = String(body.detail);
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getCapabilities(): Promise<CapabilitiesResponse> {
    return requestJson(`${API_BASE}/capabilities`);
  },

  createSession(language: LanguageCode, driverName?: string): Promise<SessionResponse> {
    return requestJson(`${API_BASE}/sessions`, {
      method: 'POST',
      body: JSON.stringify({ language, driver_name: driverName || null }),
    });
  },

  startBreakdown(sessionId: string): Promise<BreakdownStartResponse> {
    return requestJson(`${API_BASE}/sessions/${sessionId}/workflows/breakdown`, {
      method: 'POST',
      body: JSON.stringify({}),
    });
  },

  sendMessage(
    sessionId: string,
    text: string,
    language: LanguageCode,
    inputMode: string,
    caseId?: string
  ): Promise<MessageResponse> {
    return requestJson(`${API_BASE}/sessions/${sessionId}/messages`, {
      method: 'POST',
      body: JSON.stringify({ text, language, input_mode: inputMode, case_id: caseId || null }),
    });
  },

  getWorkflow(caseId: string): Promise<WorkflowDetailResponse> {
    return requestJson(`${API_BASE}/workflows/${caseId}`);
  },

  confirmWorkflow(
    caseId: string,
    confirmed: boolean,
    confirmedFields: Record<string, boolean>,
    corrections?: Record<string, unknown>
  ): Promise<{ state: string; confirmed: boolean; next_action: string }> {
    return requestJson(`${API_BASE}/workflows/${caseId}/confirm`, {
      method: 'POST',
      body: JSON.stringify({
        confirmed,
        confirmed_fields: confirmedFields,
        corrections: corrections || null,
      }),
    });
  },

  executeSimulation(caseId: string, idempotencyKey: string): Promise<SimulationResultResponse> {
    return requestJson(`${API_BASE}/workflows/${caseId}/execute-simulation`, {
      method: 'POST',
      headers: { 'Idempotency-Key': idempotencyKey },
      body: JSON.stringify({
        action_type: 'PART_B_AND_EXTENSION_SIMULATION',
        user_confirmation: true,
        confirmation_timestamp: new Date().toISOString(),
      }),
    });
  },

  getFleetDashboard(): Promise<FleetDashboardResponse> {
    return requestJson(`${API_BASE}/fleet/dashboard`);
  },
};
