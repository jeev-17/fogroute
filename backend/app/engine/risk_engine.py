"""Deterministic, explainable fog-risk scoring engine for FogRoute.

Note: Risk scores are operational decision-support indicators based on configurable
visibility, exposure, timing, and SLA thresholds. They do NOT represent
statistically validated crash or accident probabilities.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import uuid
from app.config import RiskThresholds
from app.data.sample_corridor import IST
from app.engine.delay_calculator import calculate_delay_impact
from app.engine.recommendations import generate_recommendation
from app.models import (
    DataQuality,
    FogSeverity,
    ForecastSnapshot,
    HighwaySegment,
    RiskAssessment,
    RiskLevel,
    ScoreFactor,
    SegmentExposure,
    Trip,
)


def _is_peak_fog_hour(dt: datetime, thresholds: RiskThresholds) -> bool:
    hour = dt.astimezone(IST).hour
    start, end = thresholds.peak_fog_start_hour, thresholds.peak_fog_end_hour
    if start > end:  # Wraps midnight, e.g., 22 -> 08
        return hour >= start or hour <= end
    return start <= hour <= end


def _overlap_minutes(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> int:
    latest_start = max(a_start, b_start)
    earliest_end = min(a_end, b_end)
    if earliest_end <= latest_start:
        return 0
    return int((earliest_end - latest_start).total_seconds() // 60)


class FogRiskEngine:
    """Evaluates trip fog exposure, freshness, risk score, and dispatch recommendations."""

    def __init__(self, thresholds: RiskThresholds | None = None) -> None:
        self.thresholds = thresholds or RiskThresholds()

    def _compute_segment_exposures(
        self,
        trip: Trip,
        departure_time: datetime,
        segments_by_id: dict[str, HighwaySegment],
        forecasts_by_segment: dict[str, list[ForecastSnapshot]],
        now: datetime,
    ) -> list[SegmentExposure]:
        exposures: list[SegmentExposure] = []
        cursor = departure_time

        raw_durations = [
            segments_by_id[sid].typical_travel_minutes if sid in segments_by_id else 60
            for sid in trip.segment_ids
        ]
        total_raw = sum(raw_durations) or 1

        for sid, raw_min in zip(trip.segment_ids, raw_durations):
            seg = segments_by_id.get(sid)
            seg_name = seg.name if seg else sid
            scaled_min = max(15, round(trip.estimated_duration_minutes * (raw_min / total_raw)))
            entry_time = cursor
            exit_time = cursor + timedelta(minutes=scaled_min)
            cursor = exit_time

            seg_forecasts = forecasts_by_segment.get(sid, [])
            overlapping = [
                f
                for f in seg_forecasts
                if f.forecast_start < exit_time and f.forecast_end > entry_time
            ]

            if not overlapping:
                exposures.append(
                    SegmentExposure(
                        segment_id=sid,
                        segment_name=seg_name,
                        entry_time=entry_time,
                        exit_time=exit_time,
                        is_missing=True,
                        exposure_minutes=0,
                        risk_contribution="No forecast window covers this traversal period.",
                    )
                )
                continue

            # Conservative safety choice: evaluate worst visibility overlapping the segment traversal
            worst = min(overlapping, key=lambda f: f.visibility_m)
            age_minutes = (now - worst.retrieved_at).total_seconds() / 60.0
            is_stale = age_minutes > self.thresholds.stale_forecast_minutes
            overlap_min = max(
                _overlap_minutes(entry_time, exit_time, worst.forecast_start, worst.forecast_end),
                1,
            )

            if worst.visibility_m <= self.thresholds.very_dense_visibility_m:
                contrib = f"Critical: {worst.visibility_m}m visibility (very dense fog) for ~{overlap_min} min."
            elif worst.visibility_m <= self.thresholds.dense_visibility_m:
                contrib = f"High: {worst.visibility_m}m visibility (dense fog) for ~{overlap_min} min."
            elif worst.visibility_m <= self.thresholds.moderate_visibility_m:
                contrib = f"Moderate: {worst.visibility_m}m visibility for ~{overlap_min} min."
            else:
                contrib = f"Clear/Shallow: {worst.visibility_m}m visibility."

            exposures.append(
                SegmentExposure(
                    segment_id=sid,
                    segment_name=seg_name,
                    entry_time=entry_time,
                    exit_time=exit_time,
                    forecast_id=worst.forecast_id,
                    visibility_m=worst.visibility_m,
                    fog_severity=worst.fog_severity,
                    forecast_window=f"{worst.forecast_start.astimezone(IST).strftime('%H:%M')}-{worst.forecast_end.astimezone(IST).strftime('%H:%M')} IST",
                    is_stale=is_stale,
                    is_missing=False,
                    exposure_minutes=overlap_min if worst.visibility_m <= self.thresholds.moderate_visibility_m else 0,
                    risk_contribution=contrib,
                )
            )

        return exposures

    def assess_trip(
        self,
        trip: Trip,
        segments: list[HighwaySegment],
        forecasts: list[ForecastSnapshot],
        now: datetime | None = None,
    ) -> RiskAssessment:
        ref_now = (now or datetime.now(IST)).astimezone(IST)
        segments_by_id = {s.segment_id: s for s in segments}
        forecasts_by_segment: dict[str, list[ForecastSnapshot]] = {}
        for fc in forecasts:
            forecasts_by_segment.setdefault(fc.segment_id, []).append(fc)

        effective_dep = trip.revised_departure or trip.planned_departure
        exposures = self._compute_segment_exposures(
            trip=trip,
            departure_time=effective_dep,
            segments_by_id=segments_by_id,
            forecasts_by_segment=forecasts_by_segment,
            now=ref_now,
        )

        any_missing = any(e.is_missing for e in exposures)
        any_stale = any(e.is_stale for e in exposures)
        if any_missing:
            data_quality = DataQuality.INCOMPLETE
        elif any_stale:
            data_quality = DataQuality.STALE
        else:
            data_quality = DataQuality.FRESH

        # 1. Visibility & Fog Severity (0-45 pts)
        available_vis = [e.visibility_m for e in exposures if e.visibility_m is not None]
        worst_vis = min(available_vis) if available_vis else None
        if worst_vis is None:
            vis_pts = 30
            vis_detail = "Missing forecast visibility data (conservative penalty applied)."
        elif worst_vis <= self.thresholds.very_dense_visibility_m:
            vis_pts = 45
            vis_detail = f"Worst segment visibility {worst_vis}m <= {self.thresholds.very_dense_visibility_m}m (Very Dense Fog)."
        elif worst_vis <= self.thresholds.dense_visibility_m:
            vis_pts = 35
            vis_detail = f"Worst segment visibility {worst_vis}m <= {self.thresholds.dense_visibility_m}m (Dense Fog)."
        elif worst_vis <= self.thresholds.moderate_visibility_m:
            vis_pts = 20
            vis_detail = f"Worst segment visibility {worst_vis}m <= {self.thresholds.moderate_visibility_m}m (Moderate Fog)."
        elif worst_vis <= 1000:
            vis_pts = 10
            vis_detail = f"Worst segment visibility {worst_vis}m (Shallow Mist)."
        else:
            vis_pts = 0
            vis_detail = f"Minimum route visibility {worst_vis}m (>1000m clear)."

        # 2. Exposure Duration & Route Share (0-25 pts)
        affected_min = sum(e.exposure_minutes for e in exposures)
        affected_km = sum(
            segments_by_id[e.segment_id].approximate_length_km
            for e in exposures
            if e.exposure_minutes > 0 and e.segment_id in segments_by_id
        )
        total_km = sum(
            segments_by_id[sid].approximate_length_km
            for sid in trip.segment_ids
            if sid in segments_by_id
        ) or 1.0
        dur_pts = min(25, round((affected_min / 180.0) * 15.0 + (affected_km / total_km) * 10.0))
        dur_detail = f"{affected_min} min across {affected_km:.0f}/{total_km:.0f} km in reduced visibility."

        # 3. Time-of-Travel Vulnerability (0-15 pts)
        peak_segments = [
            e
            for e in exposures
            if _is_peak_fog_hour(e.entry_time, self.thresholds)
            or _is_peak_fog_hour(e.exit_time, self.thresholds)
        ]
        if peak_segments and affected_min > 0:
            time_pts = 15
            time_detail = "Traversal overlaps peak North India radiation-fog hours (22:00-08:30 IST)."
        elif peak_segments:
            time_pts = 7
            time_detail = "Scheduled during late-night/early-morning fog-prone window, though current forecast is clear."
        else:
            time_pts = 0
            time_detail = "Daytime corridor traversal outside peak radiation-fog window."

        # 4. Deadline Pressure (0-15 pts)
        expected_arr = effective_dep + timedelta(minutes=trip.estimated_duration_minutes)
        buffer_min = int((trip.delivery_deadline - expected_arr).total_seconds() // 60)
        if buffer_min <= 60:
            sla_pts = 15
            sla_detail = f"Tight SLA buffer ({buffer_min} min); any weather delay threatens delivery deadline."
        elif buffer_min <= 150:
            sla_pts = 8
            sla_detail = f"Moderate SLA buffer ({buffer_min} min) before delivery deadline."
        else:
            sla_pts = 2
            sla_detail = f"Comfortable SLA buffer ({buffer_min} min) before delivery deadline."

        total_score = min(100, vis_pts + dur_pts + time_pts + sla_pts)

        if total_score >= self.thresholds.critical_score_min:
            risk_level = RiskLevel.CRITICAL
        elif total_score >= self.thresholds.high_score_min:
            risk_level = RiskLevel.HIGH
        elif total_score >= self.thresholds.moderate_score_min:
            risk_level = RiskLevel.MODERATE
        else:
            risk_level = RiskLevel.LOW

        # Safety guardrail: stale or incomplete forecast data escalates risk at least to HIGH
        if data_quality != DataQuality.FRESH and risk_level in (RiskLevel.LOW, RiskLevel.MODERATE):
            risk_level = RiskLevel.HIGH
            total_score = max(total_score, self.thresholds.high_score_min)

        breakdown = [
            ScoreFactor(factor="Visibility & Fog Severity", points=vis_pts, max_points=45, detail=vis_detail),
            ScoreFactor(factor="Exposure Duration & Route Share", points=dur_pts, max_points=25, detail=dur_detail),
            ScoreFactor(factor="Time-of-Travel Vulnerability", points=time_pts, max_points=15, detail=time_detail),
            ScoreFactor(factor="Deadline & SLA Tightness", points=sla_pts, max_points=15, detail=sla_detail),
        ]

        reasons: list[str] = []
        if data_quality == DataQuality.STALE:
            reasons.append(
                f"STALE FORECAST WARNING: Forecast data is older than {self.thresholds.stale_forecast_minutes} minutes."
            )
        if data_quality == DataQuality.INCOMPLETE:
            reasons.append("INCOMPLETE FORECAST COVERAGE: One or more route segments lack matching forecast windows.")
        for exp in exposures:
            if exp.visibility_m is not None and exp.visibility_m < self.thresholds.safe_visibility_m:
                reasons.append(
                    f"{exp.segment_name} ({exp.segment_id}): {exp.visibility_m}m visibility ({exp.fog_severity.value if exp.fog_severity else 'FOG'}) during {exp.forecast_window}."
                )
        if not reasons:
            reasons.append(
                f"All traversed segments remain above the {self.thresholds.safe_visibility_m}m safe-visibility threshold."
            )

        def _min_vis_at(dep_candidate: datetime) -> tuple[int | None, bool]:
            cand_exp = self._compute_segment_exposures(
                trip=trip,
                departure_time=dep_candidate,
                segments_by_id=segments_by_id,
                forecasts_by_segment=forecasts_by_segment,
                now=ref_now,
            )
            missing = any(e.is_missing or e.is_stale for e in cand_exp)
            vals = [e.visibility_m for e in cand_exp if e.visibility_m is not None]
            return (min(vals) if vals else None), missing

        (
            rec_action,
            rec_reason,
            rec_dep,
            reassess_at,
            alt_avail,
            alt_note,
            alt_duration,
        ) = generate_recommendation(
            trip=trip,
            risk_level=risk_level,
            data_quality=data_quality,
            exposures=exposures,
            segments_by_id=segments_by_id,
            forecasts_by_segment=forecasts_by_segment,
            thresholds=self.thresholds,
            now=ref_now,
            compute_min_visibility=_min_vis_at,
        )

        delay_impact = calculate_delay_impact(
            trip=trip,
            recommended_departure=rec_dep,
            route_duration_override_minutes=alt_duration,
        )

        used_sources = sorted(
            {
                f.source
                for sid in trip.segment_ids
                for f in forecasts_by_segment.get(sid, [])
            }
        )
        source_summary = "; ".join(used_sources) if used_sources else "No forecast source recorded"
        is_sim = trip.is_simulated or any(
            f.is_simulated
            for sid in trip.segment_ids
            for f in forecasts_by_segment.get(sid, [])
        )

        return RiskAssessment(
            assessment_id=f"ASM-{trip.trip_id}-{uuid.uuid4().hex[:6].upper()}",
            trip_id=trip.trip_id,
            risk_score=total_score,
            risk_level=risk_level,
            affected_segments=exposures,
            score_breakdown=breakdown,
            reasons=reasons,
            recommendation=rec_action,
            recommendation_reason=rec_reason,
            suggested_reassessment_time=reassess_at,
            alternative_route_available=alt_avail,
            alternative_route_note=alt_note,
            delay_impact=delay_impact,
            assessed_at=ref_now,
            data_quality=data_quality,
            data_source_summary=source_summary,
            is_simulated=is_sim,
        )
