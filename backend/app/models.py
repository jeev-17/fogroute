"""Core domain models for FogRoute."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class FogSeverity(str, Enum):
    NONE = "NONE"
    SHALLOW = "SHALLOW"
    MODERATE = "MODERATE"
    DENSE = "DENSE"
    VERY_DENSE = "VERY_DENSE"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class RecommendationAction(str, Enum):
    DEPART_AS_SCHEDULED = "DEPART AS SCHEDULED"
    DELAY_AND_REASSESS = "DELAY AND REASSESS"
    CONSIDER_ALTERNATIVE_ROUTE = "CONSIDER ALTERNATIVE ROUTE"
    MANUAL_SAFETY_REVIEW = "MANUAL SAFETY REVIEW REQUIRED"


class TripStatus(str, Enum):
    PLANNED = "PLANNED"
    FLAGGED = "FLAGGED"
    APPROVED_TO_DEPART = "APPROVED_TO_DEPART"
    DELAYED = "DELAYED"
    ALTERNATIVE_ASSIGNED = "ALTERNATIVE_ASSIGNED"
    MANUAL_REVIEW = "MANUAL_REVIEW"


class DataQuality(str, Enum):
    FRESH = "FRESH"
    STALE = "STALE"
    INCOMPLETE = "INCOMPLETE"


class DispatcherAction(str, Enum):
    ACCEPT = "ACCEPT"
    REJECT = "REJECT"
    MODIFY_DEPARTURE = "MODIFY_DEPARTURE"
    ESCALATE_REVIEW = "ESCALATE_REVIEW"


class DeadlineStatus(str, Enum):
    ON_TIME = "ON_TIME"
    TIGHT = "TIGHT"
    AT_RISK = "AT_RISK"
    MISSED = "MISSED"


class Coordinate(BaseModel):
    lat: float
    lng: float


class LogisticsHub(BaseModel):
    hub_id: str
    name: str
    city: str
    code: str
    lat: float
    lng: float


class HighwaySegment(BaseModel):
    segment_id: str
    name: str
    corridor_id: str
    from_hub: str
    to_hub: str
    coordinates: list[Coordinate]
    approximate_length_km: float = Field(gt=0)
    typical_travel_minutes: int = Field(gt=0)
    is_alternative: bool = False
    alternative_for_segment_ids: list[str] = Field(default_factory=list)
    geometry_note: str = "Preconfigured NH19 corridor reference geometry"


class ForecastSnapshot(BaseModel):
    forecast_id: str
    segment_id: str
    visibility_m: int = Field(ge=0, le=50000)
    fog_severity: FogSeverity
    forecast_start: datetime
    forecast_end: datetime
    source: str
    retrieved_at: datetime
    is_simulated: bool = True
    temperature_c: Optional[float] = None
    humidity_pct: Optional[int] = None
    advisory_text: str = ""


class Trip(BaseModel):
    trip_id: str
    truck_id: str
    cargo_type: str = "General Freight"
    origin: str
    destination: str
    segment_ids: list[str] = Field(min_length=1)
    planned_departure: datetime
    estimated_duration_minutes: int = Field(gt=0)
    delivery_deadline: datetime
    status: TripStatus = TripStatus.PLANNED
    revised_departure: Optional[datetime] = None
    is_simulated: bool = True
    version: int = 1


class ScoreFactor(BaseModel):
    factor: str
    points: int
    max_points: int
    detail: str


class SegmentExposure(BaseModel):
    segment_id: str
    segment_name: str
    entry_time: datetime
    exit_time: datetime
    forecast_id: Optional[str] = None
    visibility_m: Optional[int] = None
    fog_severity: Optional[FogSeverity] = None
    forecast_window: Optional[str] = None
    is_stale: bool = False
    is_missing: bool = False
    exposure_minutes: int = 0
    risk_contribution: str = ""


class DelayImpact(BaseModel):
    original_departure: datetime
    recommended_departure: Optional[datetime] = None
    estimated_additional_delay_minutes: int = 0
    original_expected_arrival: datetime
    projected_arrival: datetime
    delivery_deadline: datetime
    deadline_status: DeadlineStatus
    slack_minutes: int
    is_simulated_eta: bool = True
    explanation: str


class RiskAssessment(BaseModel):
    assessment_id: str
    trip_id: str
    risk_score: int = Field(ge=0, le=100)
    risk_level: RiskLevel
    affected_segments: list[SegmentExposure]
    score_breakdown: list[ScoreFactor]
    reasons: list[str]
    recommendation: RecommendationAction
    recommendation_reason: str
    suggested_reassessment_time: Optional[datetime] = None
    alternative_route_available: bool = False
    alternative_route_note: str = ""
    delay_impact: DelayImpact
    assessed_at: datetime
    data_quality: DataQuality
    data_source_summary: str
    is_simulated: bool = True


class DispatchDecision(BaseModel):
    decision_id: str
    trip_id: str
    original_recommendation: RecommendationAction
    dispatcher_action: DispatcherAction
    revised_departure: Optional[datetime] = None
    resulting_status: TripStatus
    notes: str = ""
    dispatcher_name: str = "On-Duty Dispatcher"
    created_at: datetime


class DispatchDecisionRequest(BaseModel):
    dispatcher_action: DispatcherAction
    revised_departure: Optional[datetime] = None
    notes: str = Field(default="", max_length=500)
    dispatcher_name: str = Field(default="On-Duty Dispatcher", max_length=80)
    expected_version: Optional[int] = None


class ScenarioSwitchRequest(BaseModel):
    scenario_id: str


class ThresholdUpdateRequest(BaseModel):
    safe_visibility_m: int = Field(ge=100, le=5000)
    dense_visibility_m: int = Field(ge=50, le=1000)
    very_dense_visibility_m: int = Field(ge=10, le=200)
    stale_forecast_minutes: int = Field(ge=15, le=1440)


class ImportForecastItem(BaseModel):
    segment_id: str
    visibility_m: int = Field(ge=0, le=50000)
    fog_severity: Optional[FogSeverity] = None
    forecast_start: datetime
    forecast_end: datetime
    source: str = Field(min_length=2, max_length=120)
    retrieved_at: Optional[datetime] = None
    advisory_text: str = ""


class ImportForecastRequest(BaseModel):
    forecasts: list[ImportForecastItem] = Field(min_length=1)
    is_simulated: bool = False
