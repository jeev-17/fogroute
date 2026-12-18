export type FogSeverity = "NONE" | "SHALLOW" | "MODERATE" | "DENSE" | "VERY_DENSE";
export type RiskLevel = "LOW" | "MODERATE" | "HIGH" | "CRITICAL";
export type RecommendationAction =
  | "DEPART AS SCHEDULED"
  | "DELAY AND REASSESS"
  | "CONSIDER ALTERNATIVE ROUTE"
  | "MANUAL SAFETY REVIEW REQUIRED";
export type TripStatus =
  | "PLANNED"
  | "FLAGGED"
  | "APPROVED_TO_DEPART"
  | "DELAYED"
  | "ALTERNATIVE_ASSIGNED"
  | "MANUAL_REVIEW";
export type DataQuality = "FRESH" | "STALE" | "INCOMPLETE";
export type DispatcherAction = "ACCEPT" | "REJECT" | "MODIFY_DEPARTURE" | "ESCALATE_REVIEW";
export type DeadlineStatus = "ON_TIME" | "TIGHT" | "AT_RISK" | "MISSED";

export interface Coordinate {
  lat: number;
  lng: number;
}

export interface LogisticsHub {
  hub_id: string;
  name: string;
  city: string;
  code: string;
  lat: number;
  lng: number;
}

export interface HighwaySegment {
  segment_id: string;
  name: string;
  corridor_id: string;
  from_hub: string;
  to_hub: string;
  coordinates: Coordinate[];
  approximate_length_km: number;
  typical_travel_minutes: number;
  is_alternative: boolean;
  alternative_for_segment_ids: string[];
  geometry_note: string;
}

export interface ForecastSnapshot {
  forecast_id: string;
  segment_id: string;
  visibility_m: number;
  fog_severity: FogSeverity;
  forecast_start: string;
  forecast_end: string;
  source: string;
  retrieved_at: string;
  is_simulated: boolean;
  temperature_c?: number | null;
  humidity_pct?: number | null;
  advisory_text: string;
}

export interface Trip {
  trip_id: string;
  truck_id: string;
  cargo_type: string;
  origin: string;
  destination: string;
  segment_ids: string[];
  planned_departure: string;
  estimated_duration_minutes: number;
  delivery_deadline: string;
  status: TripStatus;
  revised_departure?: string | null;
  is_simulated: boolean;
  version: number;
}

export interface ScoreFactor {
  factor: string;
  points: number;
  max_points: number;
  detail: string;
}

export interface SegmentExposure {
  segment_id: string;
  segment_name: string;
  entry_time: string;
  exit_time: string;
  forecast_id?: string | null;
  visibility_m?: number | null;
  fog_severity?: FogSeverity | null;
  forecast_window?: string | null;
  is_stale: boolean;
  is_missing: boolean;
  exposure_minutes: number;
  risk_contribution: string;
}

export interface DelayImpact {
  original_departure: string;
  recommended_departure?: string | null;
  estimated_additional_delay_minutes: number;
  original_expected_arrival: string;
  projected_arrival: string;
  delivery_deadline: string;
  deadline_status: DeadlineStatus;
  slack_minutes: number;
  is_simulated_eta: boolean;
  explanation: string;
}

export interface RiskAssessment {
  assessment_id: string;
  trip_id: string;
  risk_score: number;
  risk_level: RiskLevel;
  affected_segments: SegmentExposure[];
  score_breakdown: ScoreFactor[];
  reasons: string[];
  recommendation: RecommendationAction;
  recommendation_reason: string;
  suggested_reassessment_time?: string | null;
  alternative_route_available: boolean;
  alternative_route_note: string;
  delay_impact: DelayImpact;
  assessed_at: string;
  data_quality: DataQuality;
  data_source_summary: string;
  is_simulated: boolean;
}

export interface TripWithAssessment {
  trip: Trip;
  assessment: RiskAssessment;
}

export interface DispatchDecision {
  decision_id: string;
  trip_id: string;
  original_recommendation: RecommendationAction;
  dispatcher_action: DispatcherAction;
  revised_departure?: string | null;
  resulting_status: TripStatus;
  notes: string;
  dispatcher_name: string;
  created_at: string;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  short_label: string;
  description: string;
}

export interface RiskThresholds {
  safe_visibility_m: number;
  moderate_visibility_m: number;
  dense_visibility_m: number;
  very_dense_visibility_m: number;
  stale_forecast_minutes: number;
  moderate_score_min: number;
  high_score_min: number;
  critical_score_min: number;
  peak_fog_start_hour: number;
  peak_fog_end_hour: number;
}

export interface OverviewResponse {
  corridor_id: string;
  corridor_name: string;
  data_mode: string;
  active_scenario: ScenarioInfo;
  scenarios: ScenarioInfo[];
  is_simulated: boolean;
  is_stale: boolean;
  forecast_age_minutes: number | null;
  last_forecast_update: string | null;
  corridor_weather_status: string;
  kpis: {
    total_trips: number;
    critical_risk_trips: number;
    high_risk_trips: number;
    moderate_risk_trips: number;
    low_risk_trips: number;
    trips_requiring_decision: number;
    potentially_delayed_deliveries: number;
    active_segments: number;
  };
  risk_distribution: { level: RiskLevel; count: number }[];
  priority_alerts: RiskAssessment[];
  recent_decisions: DispatchDecision[];
  thresholds: RiskThresholds;
}

export interface SettingsResponse {
  data_mode: string;
  corridor_id: string;
  active_scenario: string;
  scenarios: ScenarioInfo[];
  thresholds: RiskThresholds;
  enable_open_meteo: boolean;
  aws: {
    region: string;
    s3_bucket_configured: boolean;
    tables: Record<string, string>;
  };
}
