import type {
  DispatchDecision,
  DispatcherAction,
  ForecastSnapshot,
  HighwaySegment,
  LogisticsHub,
  OverviewResponse,
  SettingsResponse,
  TripWithAssessment,
} from "./types";

export interface TripDetailResponseShape {
  trip: TripWithAssessment["trip"];
  assessment: TripWithAssessment["assessment"];
  decisions: DispatchDecision[];
}

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, "");

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(options?.headers || {}),
      },
      cache: "no-store",
    });
  } catch {
    throw new Error(
      `Cannot reach FogRoute backend at ${API_BASE}. Ensure the Python API server is running.`
    );
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }

  return res.json() as Promise<T>;
}

export const api = {
  getBaseUrl: () => API_BASE,

  getOverview: () => request<OverviewResponse>("/api/overview"),

  getCorridor: () =>
    request<{ corridor_id: string; hubs: LogisticsHub[]; segments: HighwaySegment[] }>(
      "/api/corridor"
    ),

  getForecasts: () =>
    request<{
      forecasts: ForecastSnapshot[];
      count: number;
      stale_threshold_minutes: number;
      is_simulated: boolean;
    }>("/api/forecasts"),

  getTrips: (filters?: {
    risk_level?: string;
    origin?: string;
    destination?: string;
    status?: string;
    departure_window?: string;
    search?: string;
  }) => {
    const params = new URLSearchParams();
    if (filters) {
      Object.entries(filters).forEach(([k, v]) => {
        if (v) params.set(k, v);
      });
    }
    const qs = params.toString();
    return request<{ items: TripWithAssessment[]; count: number }>(
      `/api/trips${qs ? `?${qs}` : ""}`
    );
  },

  getTripDetail: (tripId: string) =>
    request<TripDetailResponseShape>(`/api/trips/${encodeURIComponent(tripId)}`),

  submitDecision: (
    tripId: string,
    payload: {
      dispatcher_action: DispatcherAction;
      revised_departure?: string | null;
      notes: string;
      dispatcher_name: string;
      expected_version?: number;
    }
  ) =>
    request<{
      trip: TripWithAssessment["trip"];
      assessment: TripWithAssessment["assessment"];
      decision: DispatchDecision;
    }>(`/api/trips/${encodeURIComponent(tripId)}/decision`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getDecisions: (tripId?: string) =>
    request<{ decisions: DispatchDecision[]; count: number }>(
      `/api/decisions${tripId ? `?trip_id=${encodeURIComponent(tripId)}` : ""}`
    ),

  switchScenario: (scenarioId: string) =>
    request<{ scenario: { id: string; name: string }; forecasts_loaded: number }>(
      "/api/scenarios/switch",
      {
        method: "POST",
        body: JSON.stringify({ scenario_id: scenarioId }),
      }
    ),

  getSettings: () => request<SettingsResponse>("/api/settings"),

  updateThresholds: (payload: {
    safe_visibility_m: number;
    dense_visibility_m: number;
    very_dense_visibility_m: number;
    stale_forecast_minutes: number;
  }) =>
    request<{ thresholds: SettingsResponse["thresholds"]; assessments_recalculated: number }>(
      "/api/settings/thresholds",
      {
        method: "PUT",
        body: JSON.stringify(payload),
      }
    ),

  importForecasts: (payload: {
    is_simulated: boolean;
    forecasts: Array<{
      segment_id: string;
      visibility_m: number;
      forecast_start: string;
      forecast_end: string;
      source: string;
      advisory_text?: string;
    }>;
  }) =>
    request<{ forecasts_loaded: number; assessments_computed: number }>("/api/forecasts/import", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  refreshLiveForecasts: () =>
    request<{ forecasts_loaded: number; source: string }>("/api/forecasts/refresh-live", {
      method: "POST",
    }),

  recalculateRisks: () =>
    request<{ recalculated: number }>("/api/risk/recalculate", {
      method: "POST",
    }),
};
