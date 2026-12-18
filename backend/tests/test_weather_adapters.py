"""Tests for weather adapters, forecast validation, and error handling."""

from datetime import datetime, timedelta
import pytest
from app.config import RiskThresholds
from app.data.sample_corridor import IST, get_highway_segments
from app.models import FogSeverity, ImportForecastItem, ImportForecastRequest
from app.weather.base import classify_fog_severity
from app.weather.json_import import ImportedForecastAdapter
from app.weather.simulated import SimulatedDemoWeatherAdapter


def test_classify_fog_severity_thresholds() -> None:
    th = RiskThresholds()
    assert classify_fog_severity(35, th) == FogSeverity.VERY_DENSE
    assert classify_fog_severity(150, th) == FogSeverity.DENSE
    assert classify_fog_severity(380, th) == FogSeverity.MODERATE
    assert classify_fog_severity(800, th) == FogSeverity.SHALLOW
    assert classify_fog_severity(2500, th) == FogSeverity.NONE


def test_imported_forecast_validates_segment_and_time_window() -> None:
    now = datetime(2026, 12, 18, 2, 0, tzinfo=IST)
    segments = get_highway_segments()

    bad_segment_req = ImportForecastRequest(
        forecasts=[
            ImportForecastItem(
                segment_id="UNKNOWN-SEG",
                visibility_m=120,
                forecast_start=now,
                forecast_end=now + timedelta(hours=3),
                source="IMD Export Test",
            )
        ]
    )
    with pytest.raises(ValueError, match="Unknown highway segment_id"):
        ImportedForecastAdapter(bad_segment_req).fetch_forecasts(segments, now=now)

    bad_window_req = ImportForecastRequest(
        forecasts=[
            ImportForecastItem(
                segment_id="SEG-03",
                visibility_m=120,
                forecast_start=now + timedelta(hours=3),
                forecast_end=now,
                source="IMD Export Test",
            )
        ]
    )
    with pytest.raises(ValueError, match="invalid time window"):
        ImportedForecastAdapter(bad_window_req).fetch_forecasts(segments, now=now)


def test_simulated_adapter_marks_all_forecasts_as_simulated() -> None:
    segments = get_highway_segments()
    forecasts = SimulatedDemoWeatherAdapter("SCENARIO_B_SEVERE_FOG").fetch_forecasts(segments)
    assert len(forecasts) > 0
    assert all(f.is_simulated is True for f in forecasts)
