"""Centralized configuration and risk thresholds for FogRoute."""

from __future__ import annotations

import os
from functools import lru_cache
from pydantic import BaseModel, Field


class RiskThresholds(BaseModel):
    """Configurable deterministic scoring and safety thresholds."""

    safe_visibility_m: int = Field(default=500, ge=100, le=5000)
    moderate_visibility_m: int = Field(default=500, ge=100, le=2000)
    dense_visibility_m: int = Field(default=200, ge=50, le=1000)
    very_dense_visibility_m: int = Field(default=50, ge=10, le=200)
    stale_forecast_minutes: int = Field(default=180, ge=15, le=1440)

    # Risk category cutoffs (0-100 scale)
    moderate_score_min: int = Field(default=25, ge=1, le=99)
    high_score_min: int = Field(default=50, ge=1, le=99)
    critical_score_min: int = Field(default=75, ge=1, le=100)

    # Peak winter fog hours in IST (hour of day 0-23)
    peak_fog_start_hour: int = Field(default=22, ge=0, le=23)
    peak_fog_end_hour: int = Field(default=8, ge=0, le=23)


class AppSettings(BaseModel):
    """Runtime settings loaded from environment variables."""

    data_mode: str = Field(default="simulated")  # simulated | local_import | open_meteo | aws
    corridor_id: str = Field(default="NH19-DEL-KNP")
    default_scenario: str = Field(default="SCENARIO_B_SEVERE_FOG")
    local_store_path: str = Field(default="./local_data/fogroute_state.json")
    allowed_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )
    log_level: str = Field(default="INFO")
    enable_open_meteo: bool = Field(default=False)

    # AWS resource names (populated when deployed with SAM)
    aws_region: str = Field(default="ap-south-1")
    s3_bucket: str = Field(default="")
    ddb_segments_table: str = Field(default="FogRoute-HighwaySegments")
    ddb_forecasts_table: str = Field(default="FogRoute-ForecastSnapshots")
    ddb_trips_table: str = Field(default="FogRoute-Trips")
    ddb_assessments_table: int | str = Field(default="FogRoute-RiskAssessments")
    ddb_decisions_table: str = Field(default="FogRoute-DispatchDecisions")

    thresholds: RiskThresholds = Field(default_factory=RiskThresholds)


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    origins_raw = os.getenv(
        "FOGROUTE_ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    )
    origins = [o.strip() for o in origins_raw.split(",") if o.strip()]

    thresholds = RiskThresholds(
        safe_visibility_m=int(os.getenv("FOGROUTE_SAFE_VISIBILITY_M", "500")),
        moderate_visibility_m=int(os.getenv("FOGROUTE_MODERATE_VISIBILITY_M", "500")),
        dense_visibility_m=int(os.getenv("FOGROUTE_DENSE_VISIBILITY_M", "200")),
        very_dense_visibility_m=int(os.getenv("FOGROUTE_VERY_DENSE_VISIBILITY_M", "50")),
        stale_forecast_minutes=int(os.getenv("FOGROUTE_STALE_FORECAST_MINUTES", "180")),
    )

    return AppSettings(
        data_mode=os.getenv("FOGROUTE_DATA_MODE", "simulated"),
        corridor_id=os.getenv("FOGROUTE_CORRIDOR_ID", "NH19-DEL-KNP"),
        default_scenario=os.getenv("FOGROUTE_DEFAULT_SCENARIO", "SCENARIO_B_SEVERE_FOG"),
        local_store_path=os.getenv("FOGROUTE_LOCAL_STORE_PATH", "./local_data/fogroute_state.json"),
        allowed_origins=origins,
        log_level=os.getenv("FOGROUTE_LOG_LEVEL", "INFO"),
        enable_open_meteo=os.getenv("FOGROUTE_ENABLE_OPEN_METEO", "false").lower() == "true",
        aws_region=os.getenv("AWS_REGION", "ap-south-1"),
        s3_bucket=os.getenv("FOGROUTE_S3_BUCKET", ""),
        ddb_segments_table=os.getenv("FOGROUTE_DDB_SEGMENTS_TABLE", "FogRoute-HighwaySegments"),
        ddb_forecasts_table=os.getenv("FOGROUTE_DDB_FORECASTS_TABLE", "FogRoute-ForecastSnapshots"),
        ddb_trips_table=os.getenv("FOGROUTE_DDB_TRIPS_TABLE", "FogRoute-Trips"),
        ddb_assessments_table=os.getenv("FOGROUTE_DDB_ASSESSMENTS_TABLE", "FogRoute-RiskAssessments"),
        ddb_decisions_table=os.getenv("FOGROUTE_DDB_DECISIONS_TABLE", "FogRoute-DispatchDecisions"),
        thresholds=thresholds,
    )
