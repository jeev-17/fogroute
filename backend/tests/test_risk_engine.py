"""Tests for deterministic fog-risk scoring, time-window matching, and freshness checks."""

from datetime import datetime, timedelta
from app.config import RiskThresholds
from app.data.sample_corridor import (
    IST,
    build_sample_trips,
    build_scenario_forecasts,
    get_highway_segments,
)
from app.engine.risk_engine import FogRiskEngine
from app.models import (
    DataQuality,
    FogSeverity,
    ForecastSnapshot,
    RecommendationAction,
    RiskLevel,
)


def _ref_now() -> datetime:
    return datetime(2026, 12, 18, 1, 0, tzinfo=IST)


def test_trip_with_no_fog_exposure_is_low_risk() -> None:
    now = _ref_now()
    segments = get_highway_segments()
    trips = {t.trip_id: t for t in build_sample_trips(now=now)}
    forecasts = build_scenario_forecasts("SCENARIO_A_NORMAL", now=now)

    engine = FogRiskEngine(RiskThresholds())
    # FR-101 departs 11:30 IST in clear Scenario A conditions
    assessment = engine.assess_trip(trips["FR-101"], segments, forecasts, now=now)

    assert assessment.risk_level == RiskLevel.LOW
    assert assessment.risk_score < 25
    assert assessment.data_quality == DataQuality.FRESH
    assert assessment.recommendation == RecommendationAction.DEPART_AS_SCHEDULED


def test_trip_crossing_severe_fog_segment_is_flagged_high_or_critical() -> None:
    now = _ref_now()
    segments = get_highway_segments()
    trips = {t.trip_id: t for t in build_sample_trips(now=now)}
    forecasts = build_scenario_forecasts("SCENARIO_B_SEVERE_FOG", now=now)

    engine = FogRiskEngine(RiskThresholds())
    # FR-102 departs 01:30 IST across SEG-03 (35m very dense fog) and SEG-04 (110m dense fog)
    assessment = engine.assess_trip(trips["FR-102"], segments, forecasts, now=now)

    assert assessment.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL)
    assert assessment.risk_score >= 50
    assert any(seg.segment_id == "SEG-03" and seg.visibility_m == 35 for seg in assessment.affected_segments)
    assert len(assessment.score_breakdown) == 4
    assert sum(f.points for f in assessment.score_breakdown) == assessment.risk_score


def test_trip_departing_after_fog_warning_expires_is_safe() -> None:
    now = _ref_now()
    segments = get_highway_segments()
    trips = {t.trip_id: t for t in build_sample_trips(now=now)}
    forecasts = build_scenario_forecasts("SCENARIO_B_SEVERE_FOG", now=now)

    engine = FogRiskEngine(RiskThresholds())
    # FR-105 departs at 10:30 IST, after the 00:00-08:30 IST dense fog clears
    assessment = engine.assess_trip(trips["FR-105"], segments, forecasts, now=now)

    assert assessment.risk_level == RiskLevel.LOW
    assert assessment.recommendation == RecommendationAction.DEPART_AS_SCHEDULED


def test_stale_forecast_blocks_confident_clearance() -> None:
    now = _ref_now()
    segments = get_highway_segments()
    trips = {t.trip_id: t for t in build_sample_trips(now=now)}
    forecasts = build_scenario_forecasts("SCENARIO_D_STALE_FORECAST", now=now)

    engine = FogRiskEngine(RiskThresholds(stale_forecast_minutes=180))
    # Even a daytime clear-looking trip must not be auto-cleared if underlying forecast is >5h stale
    assessment = engine.assess_trip(trips["FR-101"], segments, forecasts, now=now)

    assert assessment.data_quality == DataQuality.STALE
    assert assessment.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL)
    assert assessment.recommendation == RecommendationAction.MANUAL_SAFETY_REVIEW
    assert any("STALE FORECAST WARNING" in r for r in assessment.reasons)


def test_missing_forecast_coverage_is_marked_incomplete() -> None:
    now = _ref_now()
    segments = get_highway_segments()
    trips = {t.trip_id: t for t in build_sample_trips(now=now)}
    # Provide only SEG-01 forecast, omitting SEG-02 and SEG-03 for FR-101
    partial_forecasts = [
        ForecastSnapshot(
            forecast_id="FC-ONLY-1",
            segment_id="SEG-01",
            visibility_m=2500,
            fog_severity=FogSeverity.NONE,
            forecast_start=now,
            forecast_end=now + timedelta(hours=24),
            source="Test Source",
            retrieved_at=now,
            is_simulated=True,
        )
    ]

    engine = FogRiskEngine(RiskThresholds())
    assessment = engine.assess_trip(trips["FR-101"], segments, partial_forecasts, now=now)

    assert assessment.data_quality == DataQuality.INCOMPLETE
    assert assessment.recommendation == RecommendationAction.MANUAL_SAFETY_REVIEW
