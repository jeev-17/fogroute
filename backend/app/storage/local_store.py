"""Local JSON-backed store for development and offline demo execution."""

from __future__ import annotations

import json
from pathlib import Path
from threading import RLock
from typing import Any
from app.config import RiskThresholds
from app.models import (
    DispatchDecision,
    ForecastSnapshot,
    HighwaySegment,
    LogisticsHub,
    RiskAssessment,
    Trip,
)
from app.storage.base import ConcurrencyConflictError, FogRouteStore


class LocalJsonStore(FogRouteStore):
    """Thread-safe local JSON state store with optimistic locking."""

    def __init__(self, file_path: str | None = None, default_scenario: str = "SCENARIO_B_SEVERE_FOG") -> None:
        self._lock = RLock()
        self._file_path = Path(file_path) if file_path else None
        self._state: dict[str, Any] = {
            "active_scenario": default_scenario,
            "thresholds": RiskThresholds().model_dump(mode="json"),
            "hubs": [],
            "segments": [],
            "forecasts": [],
            "trips": [],
            "assessments": [],
            "decisions": [],
        }
        if self._file_path and self._file_path.exists():
            try:
                loaded = json.loads(self._file_path.read_text(encoding="utf-8"))
                self._state.update(loaded)
            except (json.JSONDecodeError, OSError):
                pass

    def _persist(self) -> None:
        if not self._file_path:
            return
        self._file_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._file_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._state, indent=2, default=str), encoding="utf-8")
        tmp.replace(self._file_path)

    def get_active_scenario(self) -> str:
        with self._lock:
            return str(self._state.get("active_scenario", "SCENARIO_B_SEVERE_FOG"))

    def set_active_scenario(self, scenario_id: str) -> None:
        with self._lock:
            self._state["active_scenario"] = scenario_id
            self._persist()

    def get_thresholds(self) -> RiskThresholds:
        with self._lock:
            return RiskThresholds.model_validate(self._state["thresholds"])

    def save_thresholds(self, thresholds: RiskThresholds) -> None:
        with self._lock:
            self._state["thresholds"] = thresholds.model_dump(mode="json")
            self._persist()

    def get_hubs(self) -> list[LogisticsHub]:
        with self._lock:
            return [LogisticsHub.model_validate(h) for h in self._state["hubs"]]

    def save_hubs(self, hubs: list[LogisticsHub]) -> None:
        with self._lock:
            self._state["hubs"] = [h.model_dump(mode="json") for h in hubs]
            self._persist()

    def get_segments(self) -> list[HighwaySegment]:
        with self._lock:
            return [HighwaySegment.model_validate(s) for s in self._state["segments"]]

    def save_segments(self, segments: list[HighwaySegment]) -> None:
        with self._lock:
            self._state["segments"] = [s.model_dump(mode="json") for s in segments]
            self._persist()

    def get_forecasts(self) -> list[ForecastSnapshot]:
        with self._lock:
            return [ForecastSnapshot.model_validate(f) for f in self._state["forecasts"]]

    def save_forecasts(self, forecasts: list[ForecastSnapshot], archive_label: str = "snapshot") -> str | None:
        with self._lock:
            self._state["forecasts"] = [f.model_dump(mode="json") for f in forecasts]
            self._persist()
            return f"local://{archive_label}"

    def get_trips(self) -> list[Trip]:
        with self._lock:
            return [Trip.model_validate(t) for t in self._state["trips"]]

    def get_trip(self, trip_id: str) -> Trip | None:
        with self._lock:
            for item in self._state["trips"]:
                if item["trip_id"] == trip_id:
                    return Trip.model_validate(item)
            return None

    def save_trips(self, trips: list[Trip]) -> None:
        with self._lock:
            self._state["trips"] = [t.model_dump(mode="json") for t in trips]
            self._persist()

    def update_trip_with_version(self, trip: Trip, expected_version: int) -> Trip:
        with self._lock:
            for idx, item in enumerate(self._state["trips"]):
                if item["trip_id"] == trip.trip_id:
                    current_version = int(item.get("version", 1))
                    if current_version != expected_version:
                        raise ConcurrencyConflictError(
                            f"Trip {trip.trip_id} was modified concurrently (expected v{expected_version}, found v{current_version})."
                        )
                    updated = trip.model_copy(update={"version": current_version + 1})
                    self._state["trips"][idx] = updated.model_dump(mode="json")
                    self._persist()
                    return updated
            raise KeyError(f"Trip {trip.trip_id} not found")

    def get_assessments(self) -> list[RiskAssessment]:
        with self._lock:
            return [RiskAssessment.model_validate(a) for a in self._state["assessments"]]

    def save_assessments(self, assessments: list[RiskAssessment]) -> None:
        with self._lock:
            self._state["assessments"] = [a.model_dump(mode="json") for a in assessments]
            self._persist()

    def get_decisions(self, trip_id: str | None = None) -> list[DispatchDecision]:
        with self._lock:
            all_dec = [DispatchDecision.model_validate(d) for d in self._state["decisions"]]
            if trip_id:
                all_dec = [d for d in all_dec if d.trip_id == trip_id]
            return sorted(all_dec, key=lambda d: d.created_at, reverse=True)

    def save_decision(self, decision: DispatchDecision) -> None:
        with self._lock:
            self._state["decisions"].append(decision.model_dump(mode="json"))
            self._persist()
