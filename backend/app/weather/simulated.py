"""Simulated demo weather adapter supporting Hackathon Scenarios A-D."""

from __future__ import annotations

from datetime import datetime
from app.data.sample_corridor import SCENARIOS, build_scenario_forecasts
from app.models import ForecastSnapshot, HighwaySegment
from app.weather.base import WeatherAdapter, validate_forecast_snapshots


class SimulatedDemoWeatherAdapter(WeatherAdapter):
    """Produces deterministic simulated NH19 fog forecasts for demo mode."""

    def __init__(self, scenario_id: str = "SCENARIO_B_SEVERE_FOG") -> None:
        if scenario_id not in SCENARIOS:
            raise ValueError(f"Unknown demo scenario '{scenario_id}'")
        self.scenario_id = scenario_id

    @property
    def adapter_name(self) -> str:
        return f"Simulated Demo Adapter ({self.scenario_id})"

    def fetch_forecasts(
        self,
        segments: list[HighwaySegment],
        now: datetime | None = None,
    ) -> list[ForecastSnapshot]:
        valid_ids = {s.segment_id for s in segments}
        forecasts = build_scenario_forecasts(self.scenario_id, now=now)
        filtered = [f for f in forecasts if f.segment_id in valid_ids]
        return validate_forecast_snapshots(filtered, valid_ids)
