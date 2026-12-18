"""Smart dispatch recommendation engine with explicit safety guardrails."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable
from app.config import RiskThresholds
from app.models import (
    DataQuality,
    ForecastSnapshot,
    HighwaySegment,
    RecommendationAction,
    RiskLevel,
    SegmentExposure,
    Trip,
)


def evaluate_alternative_route(
    trip: Trip,
    exposures: list[SegmentExposure],
    segments_by_id: dict[str, HighwaySegment],
    forecasts_by_segment: dict[str, list[ForecastSnapshot]],
    thresholds: RiskThresholds,
    now: datetime,
) -> tuple[bool, str, int | None]:
    """Check if a verified alternative segment covers all risky segments safely.

    Safety rule: Never claim a route is safe unless geometry, travel time, and
    fresh forecast coverage are all present and meet safe visibility thresholds.
    """
    risky_seg_ids = {
        e.segment_id
        for e in exposures
        if e.visibility_m is not None and e.visibility_m < thresholds.safe_visibility_m
    }
    if not risky_seg_ids:
        return False, "No hazardous segments require detouring.", None

    alt_segments = [s for s in segments_by_id.values() if s.is_alternative]
    for alt in alt_segments:
        covered = set(alt.alternative_for_segment_ids)
        if not risky_seg_ids.issubset(covered):
            continue
        if not alt.coordinates or alt.typical_travel_minutes <= 0:
            continue

        alt_forecasts = forecasts_by_segment.get(alt.segment_id, [])
        if not alt_forecasts:
            continue

        dep = trip.revised_departure or trip.planned_departure
        alt_end = dep + timedelta(minutes=alt.typical_travel_minutes)
        overlapping = [
            f
            for f in alt_forecasts
            if f.forecast_start < alt_end and f.forecast_end > dep
        ]
        if not overlapping:
            continue

        any_stale = any(
            (now - f.retrieved_at).total_seconds() / 60.0 > thresholds.stale_forecast_minutes
            for f in overlapping
        )
        if any_stale:
            continue

        min_vis = min(f.visibility_m for f in overlapping)
        if min_vis >= thresholds.safe_visibility_m:
            replaced_duration = sum(
                segments_by_id[sid].typical_travel_minutes
                for sid in trip.segment_ids
                if sid in covered and sid in segments_by_id
            )
            new_total_duration = max(
                alt.typical_travel_minutes,
                trip.estimated_duration_minutes - replaced_duration + alt.typical_travel_minutes,
            )
            return (
                True,
                (
                    f"Verified parallel link '{alt.name}' ({alt.segment_id}) covers "
                    f"{', '.join(sorted(risky_seg_ids))} with fresh forecast visibility of {min_vis}m "
                    f"(>= {thresholds.safe_visibility_m}m threshold)."
                ),
                new_total_duration,
            )

    return (
        False,
        "Alternative-route assessment unavailable: no verified alternate corridor geometry or clear fresh forecast coverage for the affected segments.",
        None,
    )


def find_clearer_departure_window(
    trip: Trip,
    segments_by_id: dict[str, HighwaySegment],
    forecasts_by_segment: dict[str, list[ForecastSnapshot]],
    thresholds: RiskThresholds,
    compute_min_visibility: Callable[[datetime], tuple[int | None, bool]],
) -> datetime | None:
    """Scan 30-minute departure increments up to +10h for a safe visibility window."""
    base_dep = trip.revised_departure or trip.planned_departure
    for step in range(1, 21):  # +30 min to +10 hours
        candidate = base_dep + timedelta(minutes=30 * step)
        min_vis, missing = compute_min_visibility(candidate)
        if not missing and min_vis is not None and min_vis >= thresholds.safe_visibility_m:
            return candidate
    return None


def generate_recommendation(
    trip: Trip,
    risk_level: RiskLevel,
    data_quality: DataQuality,
    exposures: list[SegmentExposure],
    segments_by_id: dict[str, HighwaySegment],
    forecasts_by_segment: dict[str, list[ForecastSnapshot]],
    thresholds: RiskThresholds,
    now: datetime,
    compute_min_visibility: Callable[[datetime], tuple[int | None, bool]],
) -> tuple[RecommendationAction, str, datetime | None, datetime | None, bool, str, int | None]:
    """Produce explainable dispatch recommendation respecting all safety guardrails.

    Returns:
      (action, reason, recommended_departure, suggested_reassessment_time,
       alt_available, alt_note, alt_duration_override)
    """
    effective_dep = trip.revised_departure or trip.planned_departure

    if data_quality != DataQuality.FRESH:
        reason = (
            "Forecast data is stale or incomplete for one or more corridor segments. "
            "Automated clearance is disabled; a qualified dispatcher must verify current "
            "official IMD/highway advisories before dispatch."
        )
        return (
            RecommendationAction.MANUAL_SAFETY_REVIEW,
            reason,
            None,
            now + timedelta(minutes=30),
            False,
            "Alternative-route assessment unavailable while primary forecast data is stale or incomplete.",
            None,
        )

    if risk_level == RiskLevel.LOW:
        return (
            RecommendationAction.DEPART_AS_SCHEDULED,
            (
                f"Forecast visibility remains above safe threshold ({thresholds.safe_visibility_m}m) "
                "across all scheduled NH19 segments. Proceed per standard dispatch SOP."
            ),
            effective_dep,
            None,
            False,
            "Alternative route not required under low-risk visibility conditions.",
            None,
        )

    hazardous = [
        e
        for e in exposures
        if e.visibility_m is not None and e.visibility_m < thresholds.safe_visibility_m
    ]

    if risk_level == RiskLevel.MODERATE and not hazardous:
        return (
            RecommendationAction.DEPART_AS_SCHEDULED,
            (
                "Moderate overall risk driven by schedule tightness or night travel, "
                f"while segment visibility stays >= {thresholds.safe_visibility_m}m. "
                "Depart as scheduled with heightened fog-monitoring check-in."
            ),
            effective_dep,
            effective_dep + timedelta(minutes=60),
            False,
            "Alternative route not required; forecast visibility meets safe threshold.",
            None,
        )

    # Check verified alternative route first if available
    alt_available, alt_note, alt_duration = evaluate_alternative_route(
        trip=trip,
        exposures=exposures,
        segments_by_id=segments_by_id,
        forecasts_by_segment=forecasts_by_segment,
        thresholds=thresholds,
        now=now,
    )

    clearer_dep = find_clearer_departure_window(
        trip=trip,
        segments_by_id=segments_by_id,
        forecasts_by_segment=forecasts_by_segment,
        thresholds=thresholds,
        compute_min_visibility=compute_min_visibility,
    )

    if alt_available and risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL):
        if clearer_dep is not None:
            delay_min = int((clearer_dep - effective_dep).total_seconds() // 60)
            alt_extra = max(0, (alt_duration or trip.estimated_duration_minutes) - trip.estimated_duration_minutes)
            if alt_extra < delay_min:
                return (
                    RecommendationAction.CONSIDER_ALTERNATIVE_ROUTE,
                    (
                        f"Primary NH19 stretch faces hazardous fog. {alt_note} "
                        f"Routing via the verified alternative adds ~{alt_extra} min vs. waiting {delay_min} min."
                    ),
                    effective_dep,
                    effective_dep + timedelta(minutes=45),
                    True,
                    alt_note,
                    alt_duration,
                )

    if clearer_dep is not None:
        worst = min(hazardous, key=lambda e: e.visibility_m or 99999) if hazardous else exposures[0]
        return (
            RecommendationAction.DELAY_AND_REASSESS,
            (
                f"Planned departure overlaps {worst.fog_severity.value if worst.fog_severity else 'fog'} "
                f"on {worst.segment_name} ({worst.visibility_m}m visibility). "
                f"Delay departure until {clearer_dep.strftime('%H:%M IST')} when corridor visibility clears above {thresholds.safe_visibility_m}m."
            ),
            clearer_dep,
            clearer_dep - timedelta(minutes=30),
            alt_available,
            alt_note,
            None,
        )

    return (
        RecommendationAction.MANUAL_SAFETY_REVIEW,
        (
            "Severe fog persists across the planned planning horizon with no cleared departure window "
            "and no verified clear detour. Hold dispatch and escalate for manual safety review."
        ),
        None,
        effective_dep + timedelta(minutes=60),
        alt_available,
        alt_note,
        None,
    )
