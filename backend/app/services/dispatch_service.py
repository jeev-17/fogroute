"""Orchestration service for FogRoute dispatch intelligence."""

from __future__ import annotations

from datetime import datetime
import logging
import uuid
from app.config import AppSettings, RiskThresholds
from app.data.sample_corridor import (
    IST,
    SCENARIOS,
    build_sample_trips,
    get_corridor_hubs,
    get_highway_segments,
)
from app.engine.risk_engine import FogRiskEngine
from app.models import (
    DataQuality,
    DispatchDecision,
    DispatchDecisionRequest,
    DispatcherAction,
    ForecastSnapshot,
    HighwaySegment,
    ImportForecastRequest,
    LogisticsHub,
    RecommendationAction,
    RiskAssessment,
    RiskLevel,
    Trip,
    TripStatus,
)
from app.storage.base import FogRouteStore
from app.weather.json_import import ImportedForecastAdapter
from app.weather.open_meteo import OpenMeteoWeatherAdapter
from app.weather.simulated import SimulatedDemoWeatherAdapter

logger = logging.getLogger("fogroute.service")


class DispatchService:
    """Coordinates weather ingestion, risk evaluation, and dispatch decisions."""

    def __init__(self, store: FogRouteStore, settings: AppSettings) -> None:
        self.store = store
        self.settings = settings
        self._ensure_seeded()

    def _ensure_seeded(self) -> None:
        if not self.store.get_hubs():
            self.store.save_hubs(get_corridor_hubs())
        if not self.store.get_segments():
            self.store.save_segments(get_highway_segments())
        if not self.store.get_trips():
            self.store.save_trips(build_sample_trips())
        if not self.store.get_forecasts():
            scenario_id = self.store.get_active_scenario()
            adapter = SimulatedDemoWeatherAdapter(scenario_id=scenario_id)
            forecasts = adapter.fetch_forecasts(self.store.get_segments())
            self.store.save_forecasts(forecasts, archive_label=scenario_id.lower())
        if not self.store.get_assessments():
            self.recalculate_all_risks()

    def get_corridor(self) -> tuple[list[LogisticsHub], list[HighwaySegment]]:
        return self.store.get_hubs(), self.store.get_segments()

    def recalculate_all_risks(self, now: datetime | None = None) -> list[RiskAssessment]:
        ref_now = (now or datetime.now(IST)).astimezone(IST)
        thresholds = self.store.get_thresholds()
        engine = FogRiskEngine(thresholds=thresholds)
        segments = self.store.get_segments()
        forecasts = self.store.get_forecasts()
        trips = self.store.get_trips()

        assessments: list[RiskAssessment] = []
        updated_trips: list[Trip] = []
        trips_changed = False

        for trip in trips:
            asm = engine.assess_trip(trip=trip, segments=segments, forecasts=forecasts, now=ref_now)
            assessments.append(asm)

            # Auto-flag PLANNED trips that have elevated risk or non-fresh data
            if trip.status == TripStatus.PLANNED and (
                asm.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL)
                or asm.data_quality != DataQuality.FRESH
            ):
                trip = trip.model_copy(update={"status": TripStatus.FLAGGED})
                trips_changed = True
            updated_trips.append(trip)

        if trips_changed:
            self.store.save_trips(updated_trips)
        self.store.save_assessments(assessments)
        return assessments

    def switch_scenario(self, scenario_id: str, now: datetime | None = None) -> dict:
        if scenario_id not in SCENARIOS:
            raise ValueError(f"Unknown scenario_id '{scenario_id}'")
        ref_now = (now or datetime.now(IST)).astimezone(IST)

        self.store.set_active_scenario(scenario_id)
        segments = self.store.get_segments()
        adapter = SimulatedDemoWeatherAdapter(scenario_id=scenario_id)
        forecasts = adapter.fetch_forecasts(segments, now=ref_now)
        archive_ref = self.store.save_forecasts(forecasts, archive_label=scenario_id.lower())

        # Reset sample trips cleanly for deterministic demo replay
        fresh_trips = build_sample_trips(now=ref_now)
        self.store.save_trips(fresh_trips)
        assessments = self.recalculate_all_risks(now=ref_now)

        logger.info("Switched demo scenario", extra={"scenario_id": scenario_id, "archive": archive_ref})
        return {
            "scenario": SCENARIOS[scenario_id],
            "forecasts_loaded": len(forecasts),
            "assessments_computed": len(assessments),
            "archive_location": archive_ref,
        }

    def import_forecasts(self, payload: ImportForecastRequest, now: datetime | None = None) -> dict:
        ref_now = (now or datetime.now(IST)).astimezone(IST)
        thresholds = self.store.get_thresholds()
        segments = self.store.get_segments()
        adapter = ImportedForecastAdapter(payload=payload, thresholds=thresholds)
        forecasts = adapter.fetch_forecasts(segments, now=ref_now)
        archive_ref = self.store.save_forecasts(forecasts, archive_label="imported")
        assessments = self.recalculate_all_risks(now=ref_now)
        return {
            "forecasts_loaded": len(forecasts),
            "assessments_computed": len(assessments),
            "is_simulated": payload.is_simulated,
            "archive_location": archive_ref,
        }

    def refresh_from_open_meteo(self, now: datetime | None = None) -> dict:
        if not self.settings.enable_open_meteo and self.settings.data_mode != "open_meteo":
            raise PermissionError(
                "Live Open-Meteo retrieval is disabled. Set FOGROUTE_ENABLE_OPEN_METEO=true to enable public forecast fetching."
            )
        ref_now = (now or datetime.now(IST)).astimezone(IST)
        thresholds = self.store.get_thresholds()
        segments = self.store.get_segments()
        adapter = OpenMeteoWeatherAdapter(thresholds=thresholds)
        forecasts = adapter.fetch_forecasts(segments, now=ref_now)
        archive_ref = self.store.save_forecasts(forecasts, archive_label="open-meteo")
        assessments = self.recalculate_all_risks(now=ref_now)
        return {
            "forecasts_loaded": len(forecasts),
            "assessments_computed": len(assessments),
            "source": adapter.adapter_name,
            "is_simulated": False,
            "archive_location": archive_ref,
        }

    def update_thresholds(self, new_thresholds: RiskThresholds, now: datetime | None = None) -> dict:
        self.store.save_thresholds(new_thresholds)
        assessments = self.recalculate_all_risks(now=now)
        return {
            "thresholds": new_thresholds,
            "assessments_recalculated": len(assessments),
        }

    def list_trips_with_assessments(
        self,
        risk_level: str | None = None,
        origin: str | None = None,
        destination: str | None = None,
        status: str | None = None,
        departure_window: str | None = None,
        search: str | None = None,
    ) -> list[dict]:
        trips = self.store.get_trips()
        assessments = {a.trip_id: a for a in self.store.get_assessments()}
        results: list[dict] = []

        for trip in trips:
            asm = assessments.get(trip.trip_id)
            if risk_level and asm and asm.risk_level.value != risk_level:
                continue
            if origin and trip.origin != origin:
                continue
            if destination and trip.destination != destination:
                continue
            if status and trip.status.value != status:
                continue
            if departure_window:
                dep_hour = (trip.revised_departure or trip.planned_departure).astimezone(IST).hour
                if departure_window == "NIGHT_FOG" and not (dep_hour >= 22 or dep_hour < 6):
                    continue
                if departure_window == "EARLY_MORNING" and not (6 <= dep_hour < 10):
                    continue
                if departure_window == "DAYTIME" and not (10 <= dep_hour < 18):
                    continue
                if departure_window == "EVENING" and not (18 <= dep_hour < 22):
                    continue
            if search:
                q = search.lower()
                hay = f"{trip.trip_id} {trip.truck_id} {trip.cargo_type} {trip.origin} {trip.destination}".lower()
                if q not in hay:
                    continue

            results.append({"trip": trip, "assessment": asm})

        return results

    def get_trip_detail(self, trip_id: str) -> dict:
        trip = self.store.get_trip(trip_id)
        if not trip:
            raise KeyError(f"Trip '{trip_id}' not found")
        assessments = {a.trip_id: a for a in self.store.get_assessments()}
        decisions = self.store.get_decisions(trip_id=trip_id)
        return {
            "trip": trip,
            "assessment": assessments.get(trip_id),
            "decisions": decisions,
        }

    def submit_decision(
        self,
        trip_id: str,
        req: DispatchDecisionRequest,
        now: datetime | None = None,
    ) -> dict:
        ref_now = (now or datetime.now(IST)).astimezone(IST)
        trip = self.store.get_trip(trip_id)
        if not trip:
            raise KeyError(f"Trip '{trip_id}' not found")

        assessments = self.store.get_assessments()
        current_asm = next((a for a in assessments if a.trip_id == trip_id), None)
        if not current_asm:
            raise RuntimeError(f"No risk assessment found for trip '{trip_id}'")

        expected_version = req.expected_version if req.expected_version is not None else trip.version
        revised_dep = req.revised_departure
        if revised_dep and revised_dep.tzinfo is None:
            revised_dep = revised_dep.replace(tzinfo=IST)

        if req.dispatcher_action == DispatcherAction.ACCEPT:
            if current_asm.recommendation == RecommendationAction.DELAY_AND_REASSESS:
                revised_dep = revised_dep or current_asm.delay_impact.recommended_departure
                new_status = TripStatus.DELAYED
            elif current_asm.recommendation == RecommendationAction.CONSIDER_ALTERNATIVE_ROUTE:
                new_status = TripStatus.ALTERNATIVE_ASSIGNED
            elif current_asm.recommendation == RecommendationAction.MANUAL_SAFETY_REVIEW:
                new_status = TripStatus.MANUAL_REVIEW
            else:
                new_status = TripStatus.APPROVED_TO_DEPART
        elif req.dispatcher_action == DispatcherAction.MODIFY_DEPARTURE:
            if revised_dep is None:
                raise ValueError("revised_departure is required when dispatcher_action is MODIFY_DEPARTURE")
            new_status = TripStatus.DELAYED
        elif req.dispatcher_action == DispatcherAction.REJECT:
            new_status = TripStatus.MANUAL_REVIEW
        else:  # ESCALATE_REVIEW
            new_status = TripStatus.MANUAL_REVIEW

        updated_trip = trip.model_copy(
            update={
                "status": new_status,
                "revised_departure": revised_dep if revised_dep is not None else trip.revised_departure,
            }
        )
        saved_trip = self.store.update_trip_with_version(updated_trip, expected_version=expected_version)

        # Reassess this trip immediately with the new departure/status
        engine = FogRiskEngine(thresholds=self.store.get_thresholds())
        new_asm = engine.assess_trip(
            trip=saved_trip,
            segments=self.store.get_segments(),
            forecasts=self.store.get_forecasts(),
            now=ref_now,
        )
        new_assessments = [new_asm if a.trip_id == trip_id else a for a in assessments]
        self.store.save_assessments(new_assessments)

        decision = DispatchDecision(
            decision_id=f"DEC-{uuid.uuid4().hex[:8].upper()}",
            trip_id=trip_id,
            original_recommendation=current_asm.recommendation,
            dispatcher_action=req.dispatcher_action,
            revised_departure=saved_trip.revised_departure,
            resulting_status=new_status,
            notes=req.notes.strip(),
            dispatcher_name=req.dispatcher_name.strip() or "On-Duty Dispatcher",
            created_at=ref_now,
        )
        self.store.save_decision(decision)

        return {
            "trip": saved_trip,
            "assessment": new_asm,
            "decision": decision,
        }

    def get_overview(self, now: datetime | None = None) -> dict:
        ref_now = (now or datetime.now(IST)).astimezone(IST)
        trips = self.store.get_trips()
        assessments = self.store.get_assessments()
        forecasts = self.store.get_forecasts()
        segments = self.store.get_segments()
        decisions = self.store.get_decisions()
        thresholds = self.store.get_thresholds()
        scenario_id = self.store.get_active_scenario()

        by_level = {lvl.value: 0 for lvl in RiskLevel}
        requiring_decision = 0
        potentially_delayed = 0
        stale_count = 0

        for asm in assessments:
            by_level[asm.risk_level.value] += 1
            if asm.recommendation != RecommendationAction.DEPART_AS_SCHEDULED:
                requiring_decision += 1
            if asm.delay_impact.deadline_status.value in ("AT_RISK", "MISSED") or asm.delay_impact.estimated_additional_delay_minutes > 0:
                potentially_delayed += 1
            if asm.data_quality != DataQuality.FRESH:
                stale_count += 1

        last_retrieved = max((f.retrieved_at for f in forecasts), default=None)
        age_minutes = (
            max(0, int((ref_now - last_retrieved).total_seconds() // 60))
            if last_retrieved
            else None
        )
        is_simulated = any(f.is_simulated for f in forecasts) or self.settings.data_mode == "simulated"
        is_stale = (age_minutes is not None and age_minutes > thresholds.stale_forecast_minutes) or stale_count > 0

        worst_fc = min(forecasts, key=lambda f: f.visibility_m) if forecasts else None
        corridor_weather_status = (
            f"Worst segment visibility {worst_fc.visibility_m}m ({worst_fc.fog_severity.value})"
            if worst_fc
            else "No active forecasts"
        )

        # Top priority alerts (CRITICAL & HIGH first, sorted by score desc)
        priority_alerts = sorted(
            [a for a in assessments if a.risk_level in (RiskLevel.CRITICAL, RiskLevel.HIGH)],
            key=lambda a: a.risk_score,
            reverse=True,
        )[:6]

        return {
            "corridor_id": self.settings.corridor_id,
            "corridor_name": "NH19 Delhi - Agra - Kanpur Freight Corridor",
            "data_mode": self.settings.data_mode,
            "active_scenario": SCENARIOS.get(scenario_id, {"id": scenario_id, "name": scenario_id}),
            "scenarios": list(SCENARIOS.values()),
            "is_simulated": is_simulated,
            "is_stale": is_stale,
            "forecast_age_minutes": age_minutes,
            "last_forecast_update": last_retrieved,
            "corridor_weather_status": corridor_weather_status,
            "kpis": {
                "total_trips": len(trips),
                "critical_risk_trips": by_level["CRITICAL"],
                "high_risk_trips": by_level["HIGH"],
                "moderate_risk_trips": by_level["MODERATE"],
                "low_risk_trips": by_level["LOW"],
                "trips_requiring_decision": requiring_decision,
                "potentially_delayed_deliveries": potentially_delayed,
                "active_segments": len([s for s in segments if not s.is_alternative]),
            },
            "risk_distribution": [
                {"level": "CRITICAL", "count": by_level["CRITICAL"]},
                {"level": "HIGH", "count": by_level["HIGH"]},
                {"level": "MODERATE", "count": by_level["MODERATE"]},
                {"level": "LOW", "count": by_level["LOW"]},
            ],
            "priority_alerts": priority_alerts,
            "recent_decisions": decisions[:8],
            "thresholds": thresholds,
        }
