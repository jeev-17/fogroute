"""Public Open-Meteo weather adapter (optional live mode, non-IMD fallback).

Explicitly distinguishes Open-Meteo public forecasts from IMD official warnings.
Never silently substitutes simulated data when live retrieval fails.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import httpx
from app.config import RiskThresholds
from app.data.sample_corridor import IST
from app.models import ForecastSnapshot, HighwaySegment
from app.weather.base import (
    WeatherAdapter,
    WeatherSourceUnavailableError,
    classify_fog_severity,
    validate_forecast_snapshots,
)


class OpenMeteoWeatherAdapter(WeatherAdapter):
    """Fetches hourly visibility forecasts at each highway segment midpoint."""

    BASE_URL = "https://api.open-meteo.com/v1/forecast"

    def __init__(self, thresholds: RiskThresholds | None = None, timeout_s: float = 10.0) -> None:
        self.thresholds = thresholds or RiskThresholds()
        self.timeout_s = timeout_s

    @property
    def adapter_name(self) -> str:
        return "Open-Meteo Public Forecast API"

    def fetch_forecasts(
        self,
        segments: list[HighwaySegment],
        now: datetime | None = None,
    ) -> list[ForecastSnapshot]:
        ref_now = (now or datetime.now(IST)).astimezone(IST)
        valid_ids = {s.segment_id for s in segments}
        snapshots: list[ForecastSnapshot] = []

        try:
            with httpx.Client(timeout=self.timeout_s) as client:
                for seg in segments:
                    mid = seg.coordinates[len(seg.coordinates) // 2]
                    resp = client.get(
                        self.BASE_URL,
                        params={
                            "latitude": round(mid.lat, 4),
                            "longitude": round(mid.lng, 4),
                            "hourly": "visibility,temperature_2m,relative_humidity_2m",
                            "forecast_days": 2,
                            "timezone": "Asia/Kolkata",
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    hourly = data.get("hourly", {})
                    times = hourly.get("time", [])
                    vis_list = hourly.get("visibility", [])
                    temps = hourly.get("temperature_2m", [])
                    hums = hourly.get("relative_humidity_2m", [])

                    if not times or not vis_list:
                        raise WeatherSourceUnavailableError(
                            f"Open-Meteo returned empty hourly visibility for {seg.segment_id}"
                        )

                    # Group into 3-hour blocks covering next 36 hours for clean timeline display
                    for idx in range(0, min(len(times), 36), 3):
                        block_vis = [v for v in vis_list[idx : idx + 3] if v is not None]
                        if not block_vis:
                            continue
                        min_vis = int(min(block_vis))
                        start_dt = datetime.fromisoformat(times[idx]).replace(tzinfo=IST)
                        end_dt = start_dt + timedelta(hours=3)
                        severity = classify_fog_severity(min_vis, self.thresholds)
                        temp = temps[idx] if idx < len(temps) else None
                        hum = int(hums[idx]) if idx < len(hums) and hums[idx] is not None else None
                        snapshots.append(
                            ForecastSnapshot(
                                forecast_id=f"OM-{seg.segment_id}-{idx:02d}",
                                segment_id=seg.segment_id,
                                visibility_m=min_vis,
                                fog_severity=severity,
                                forecast_start=start_dt,
                                forecast_end=end_dt,
                                source="Open-Meteo Public Forecast API (non-IMD)",
                                retrieved_at=ref_now,
                                is_simulated=False,
                                temperature_c=temp,
                                humidity_pct=hum,
                                advisory_text=f"Open-Meteo minimum 3h visibility: {min_vis}m ({severity.value}).",
                            )
                        )
        except httpx.HTTPError as exc:
            raise WeatherSourceUnavailableError(
                f"Failed to retrieve live Open-Meteo forecast: {exc}"
            ) from exc

        return validate_forecast_snapshots(snapshots, valid_ids)
