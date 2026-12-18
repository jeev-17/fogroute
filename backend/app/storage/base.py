"""Abstract storage interface and conflict error."""

from __future__ import annotations

from abc import ABC, abstractmethod
from app.config import RiskThresholds
from app.models import (
    DispatchDecision,
    ForecastSnapshot,
    HighwaySegment,
    LogisticsHub,
    RiskAssessment,
    Trip,
)


class ConcurrencyConflictError(RuntimeError):
    """Raised when a trip update conflicts with a newer version."""


class FogRouteStore(ABC):
    """Repository abstraction decoupling business logic from Local vs AWS storage."""

    @abstractmethod
    def get_active_scenario(self) -> str:
        ...

    @abstractmethod
    def set_active_scenario(self, scenario_id: str) -> None:
        ...

    @abstractmethod
    def get_thresholds(self) -> RiskThresholds:
        ...

    @abstractmethod
    def save_thresholds(self, thresholds: RiskThresholds) -> None:
        ...

    @abstractmethod
    def get_hubs(self) -> list[LogisticsHub]:
        ...

    @abstractmethod
    def save_hubs(self, hubs: list[LogisticsHub]) -> None:
        ...

    @abstractmethod
    def get_segments(self) -> list[HighwaySegment]:
        ...

    @abstractmethod
    def save_segments(self, segments: list[HighwaySegment]) -> None:
        ...

    @abstractmethod
    def get_forecasts(self) -> list[ForecastSnapshot]:
        ...

    @abstractmethod
    def save_forecasts(self, forecasts: list[ForecastSnapshot], archive_label: str = "snapshot") -> str | None:
        ...

    @abstractmethod
    def get_trips(self) -> list[Trip]:
        ...

    @abstractmethod
    def get_trip(self, trip_id: str) -> Trip | None:
        ...

    @abstractmethod
    def save_trips(self, trips: list[Trip]) -> None:
        ...

    @abstractmethod
    def update_trip_with_version(self, trip: Trip, expected_version: int) -> Trip:
        ...

    @abstractmethod
    def get_assessments(self) -> list[RiskAssessment]:
        ...

    @abstractmethod
    def save_assessments(self, assessments: list[RiskAssessment]) -> None:
        ...

    @abstractmethod
    def get_decisions(self, trip_id: str | None = None) -> list[DispatchDecision]:
        ...

    @abstractmethod
    def save_decision(self, decision: DispatchDecision) -> None:
        ...
