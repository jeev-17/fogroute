"""Abstract weather adapter interface and forecast validation utilities."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from app.config import RiskThresholds
from app.models import FogSeverity, ForecastSnapshot, HighwaySegment


class WeatherSourceUnavailableError(RuntimeError):
    """Raised when a live external weather feed cannot be retrieved."""


def classify_fog_severity(visibility_m: int, thresholds: RiskThresholds | None = None) -> FogSeverity:
    """Map numeric visibility (meters) to standard fog severity categories."""
    th = thresholds or RiskThresholds()
    if visibility_m <= th.very_dense_visibility_m:
        return FogSeverity.VERY_DENSE
    if visibility_m <= th.dense_visibility_m:
        return FogSeverity.DENSE
    if visibility_m <= th.moderate_visibility_m:
        return FogSeverity.MODERATE
    if visibility_m <= 1000:
        return FogSeverity.SHALLOW
    return FogSeverity.NONE


def validate_forecast_snapshots(
    snapshots: list[ForecastSnapshot],
    valid_segment_ids: set[str],
) -> list[ForecastSnapshot]:
    """Validate imported or fetched forecast snapshots before storage."""
    validated: list[ForecastSnapshot] = []
    for snap in snapshots:
        if snap.segment_id not in valid_segment_ids:
            raise ValueError(f"Unknown highway segment_id '{snap.segment_id}' in forecast {snap.forecast_id}")
        if snap.forecast_end <= snap.forecast_start:
            raise ValueError(
                f"Forecast {snap.forecast_id} has invalid time window: end ({snap.forecast_end}) <= start ({snap.forecast_start})"
            )
        if snap.visibility_m < 0:
            raise ValueError(f"Forecast {snap.forecast_id} has negative visibility")
        validated.append(snap)
    return validated


class WeatherAdapter(ABC):
    """Modular adapter contract so forecast sources can be swapped cleanly."""

    @property
    @abstractmethod
    def adapter_name(self) -> str:
        """Human-readable adapter identifier."""

    @abstractmethod
    def fetch_forecasts(
        self,
        segments: list[HighwaySegment],
        now: datetime | None = None,
    ) -> list[ForecastSnapshot]:
        """Retrieve normalized forecast snapshots for the supplied segments."""
