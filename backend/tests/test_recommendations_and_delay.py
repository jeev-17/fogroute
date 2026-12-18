"""Tests for smart dispatch recommendations, alternative-route guardrails, and delay impact."""

from datetime import datetime
from app.config import RiskThresholds
from app.data.sample_corridor import (
    IST,
    build_sample_trips,
    build_scenario_forecasts,
    get_highway_segments,
)
from app.engine.risk_engine import FogRiskEngine
from app.models import DeadlineStatus, RecommendationAction


def _ref_now() -> datetime:
    return datetime(2026, 12, 18, 1, 0, tzinfo=IST)


def test_delay_impact_marks_deadline_missed_or_at_risk_in_scenario_c() -> None:
    now = _ref_now()
    segments = get_highway_segments()
    trips = {t.trip_id: t for t in build_sample_trips(now=now)}
    forecasts = build_scenario_forecasts("SCENARIO_C_DEADLINE_CONFLICT", now=now)

    engine = FogRiskEngine(RiskThresholds())
    # FR-108 departs 02:45 IST (duration 220m, deadline 07:15 IST). Fog lifts at 08:30-09:00 IST.
    assessment = engine.assess_trip(trips["FR-108"], segments, forecasts, now=now)

    assert assessment.recommendation == RecommendationAction.DELAY_AND_REASSESS
    assert assessment.delay_impact.estimated_additional_delay_minutes > 0
    assert assessment.delay_impact.deadline_status in (DeadlineStatus.AT_RISK, DeadlineStatus.MISSED)


def test_alternative_route_unavailable_for_agra_kanpur_stretch() -> None:
    now = _ref_now()
    segments = get_highway_segments()
    trips = {t.trip_id: t for t in build_sample_trips(now=now)}
    forecasts = build_scenario_forecasts("SCENARIO_B_SEVERE_FOG", now=now)

    engine = FogRiskEngine(RiskThresholds())
    # FR-107 travels SEG-04 -> SEG-05 -> SEG-06 (Agra-Kanpur), where no alternative route geometry exists
    assessment = engine.assess_trip(trips["FR-107"], segments, forecasts, now=now)

    assert assessment.alternative_route_available is False
    assert "unavailable" in assessment.alternative_route_note.lower()
    assert assessment.recommendation != RecommendationAction.CONSIDER_ALTERNATIVE_ROUTE


def test_verified_alternative_route_offered_only_when_fresh_and_clear() -> None:
    now = _ref_now()
    segments = get_highway_segments()
    trips = {t.trip_id: t for t in build_sample_trips(now=now)}
    forecasts = build_scenario_forecasts("SCENARIO_B_SEVERE_FOG", now=now)

    engine = FogRiskEngine(RiskThresholds())
    # FR-103 travels FBD-HUB -> AGR-HUB (SEG-02, SEG-03); ALT-YEW-01 is clear (820m) in Scenario B
    assessment = engine.assess_trip(trips["FR-103"], segments, forecasts, now=now)

    assert assessment.alternative_route_available is True
    assert assessment.recommendation == RecommendationAction.CONSIDER_ALTERNATIVE_ROUTE
    assert "ALT-YEW-01" in assessment.alternative_route_note
