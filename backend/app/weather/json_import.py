"""Adapter for validating and ingesting imported JSON forecast payloads (e.g. IMD exports)."""

from __future__ import annotations

from datetime import datetime
import uuid
from app.config import RiskThresholds
from app.data.sample_corridor import IST
from app.models import ForecastSnapshot, HighwaySegment, ImportForecastRequest
from app.weather.base import WeatherAdapter, classify_fog_severity, validate_forecast_snapshots


class ImportedForecastAdapter(WeatherAdapter):
    """Normalizes and validates user-imported forecast JSON payloads."""

    def __init__(
        self,
        payload: ImportForecastRequest,
        thresholds: RiskThresholds | None = None,
    ) -> None:
        self.payload = payload
        self.thresholds = thresholds or RiskThresholds()

    @property
    def adapter_name(self) -> str:
        return "Imported Forecast JSON Adapter"

    def fetch_forecasts(
        self,
        segments: list[HighwaySegment],
        now: datetime | None = None,
    ) -> list[ForecastSnapshot]:
        ref_now = (now or datetime.now(IST)).astimezone(IST)
        valid_ids = {s.segment_id for s in segments}
        snapshots: list[ForecastSnapshot] = []

        for item in self.payload.forecasts:
            severity = item.fog_severity or classify_fog_severity(item.visibility_m, self.thresholds)
            f_start = item.forecast_start if item.forecast_start.tzinfo else item.forecast_start.replace(tzinfo=IST)
            f_end = item.forecast_end if item.forecast_end.tzinfo else item.forecast_end.replace(tzinfo=IST)
            retrieved = (
                item.retrieved_at
                if item.retrieved_at and item.retrieved_at.tzinfo
                else (item.retrieved_at.replace(tzinfo=IST) if item.retrieved_at else ref_now)
            )
            snapshots.append(
                ForecastSnapshot(
                    forecast_id=f"IMP-{uuid.uuid4().hex[:8].upper()}",
                    segment_id=item.segment_id,
                    visibility_m=item.visibility_m,
                    fog_severity=severity,
                    forecast_start=f_start,
                    forecast_end=f_end,
                    source=item.source,
                    retrieved_at=retrieved,
                    is_simulated=self.payload.is_simulated,
                    advisory_text=item.advisory_text or f"Imported forecast ({severity.value})",
                )
            )

        return validate_forecast_snapshots(snapshots, valid_ids)
