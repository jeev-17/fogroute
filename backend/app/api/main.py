"""FastAPI application exposing FogRoute dispatch intelligence APIs."""

from __future__ import annotations

import logging
import os
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from app.config import AppSettings, RiskThresholds, get_settings
from app.data.sample_corridor import SCENARIOS
from app.models import (
    DispatchDecisionRequest,
    ImportForecastRequest,
    ScenarioSwitchRequest,
    ThresholdUpdateRequest,
)
from app.services.dispatch_service import DispatchService
from app.storage.aws_store import AwsDynamoS3Store
from app.storage.base import ConcurrencyConflictError, FogRouteStore
from app.storage.local_store import LocalJsonStore
from app.weather.base import WeatherSourceUnavailableError

logging.basicConfig(
    level=getattr(logging, os.getenv("FOGROUTE_LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)


def create_store(settings: AppSettings) -> FogRouteStore:
    if settings.data_mode == "aws":
        return AwsDynamoS3Store(settings=settings)
    return LocalJsonStore(
        file_path=settings.local_store_path,
        default_scenario=settings.default_scenario,
    )


def create_app(
    custom_store: FogRouteStore | None = None,
    custom_settings: AppSettings | None = None,
) -> FastAPI:
    settings = custom_settings or get_settings()
    store = custom_store or create_store(settings)
    service = DispatchService(store=store, settings=settings)

    app = FastAPI(
        title="FogRoute Dispatch Intelligence API",
        version="1.0.0",
        description="Weather-aware highway logistics and dispatch decision-support API.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "service": "fogroute-api",
            "data_mode": settings.data_mode,
            "corridor_id": settings.corridor_id,
        }

    @app.get("/api/overview")
    def get_overview() -> dict:
        return service.get_overview()

    @app.get("/api/corridor")
    def get_corridor() -> dict:
        hubs, segments = service.get_corridor()
        return {
            "corridor_id": settings.corridor_id,
            "hubs": hubs,
            "segments": segments,
        }

    @app.get("/api/forecasts")
    def get_forecasts() -> dict:
        forecasts = store.get_forecasts()
        thresholds = store.get_thresholds()
        return {
            "forecasts": forecasts,
            "count": len(forecasts),
            "stale_threshold_minutes": thresholds.stale_forecast_minutes,
            "is_simulated": any(f.is_simulated for f in forecasts),
        }

    @app.post("/api/forecasts/import")
    def import_forecasts(payload: ImportForecastRequest) -> dict:
        try:
            return service.import_forecasts(payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/forecasts/refresh-live")
    def refresh_live_forecasts() -> dict:
        try:
            return service.refresh_from_open_meteo()
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except WeatherSourceUnavailableError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.get("/api/trips")
    def list_trips(
        risk_level: str | None = Query(default=None),
        origin: str | None = Query(default=None),
        destination: str | None = Query(default=None),
        status: str | None = Query(default=None),
        departure_window: str | None = Query(default=None),
        search: str | None = Query(default=None),
    ) -> dict:
        items = service.list_trips_with_assessments(
            risk_level=risk_level,
            origin=origin,
            destination=destination,
            status=status,
            departure_window=departure_window,
            search=search,
        )
        return {"items": items, "count": len(items)}

    @app.get("/api/trips/{trip_id}")
    def get_trip(trip_id: str) -> dict:
        try:
            return service.get_trip_detail(trip_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/trips/{trip_id}/decision")
    def submit_decision(trip_id: str, payload: DispatchDecisionRequest) -> dict:
        try:
            return service.submit_decision(trip_id, payload)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ConcurrencyConflictError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.get("/api/decisions")
    def list_decisions(trip_id: str | None = Query(default=None)) -> dict:
        decisions = store.get_decisions(trip_id=trip_id)
        return {"decisions": decisions, "count": len(decisions)}

    @app.post("/api/scenarios/switch")
    def switch_scenario(payload: ScenarioSwitchRequest) -> dict:
        try:
            return service.switch_scenario(payload.scenario_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/settings")
    def get_app_settings() -> dict:
        return {
            "data_mode": settings.data_mode,
            "corridor_id": settings.corridor_id,
            "active_scenario": store.get_active_scenario(),
            "scenarios": list(SCENARIOS.values()),
            "thresholds": store.get_thresholds(),
            "enable_open_meteo": settings.enable_open_meteo,
            "aws": {
                "region": settings.aws_region,
                "s3_bucket_configured": bool(settings.s3_bucket),
                "tables": {
                    "segments": settings.ddb_segments_table,
                    "forecasts": settings.ddb_forecasts_table,
                    "trips": settings.ddb_trips_table,
                    "assessments": settings.ddb_assessments_table,
                    "decisions": settings.ddb_decisions_table,
                },
            },
        }

    @app.put("/api/settings/thresholds")
    def update_thresholds(payload: ThresholdUpdateRequest) -> dict:
        if payload.very_dense_visibility_m >= payload.dense_visibility_m:
            raise HTTPException(
                status_code=400,
                detail="very_dense_visibility_m must be less than dense_visibility_m",
            )
        if payload.dense_visibility_m >= payload.safe_visibility_m:
            raise HTTPException(
                status_code=400,
                detail="dense_visibility_m must be less than safe_visibility_m",
            )
        current = store.get_thresholds()
        updated = current.model_copy(
            update={
                "safe_visibility_m": payload.safe_visibility_m,
                "moderate_visibility_m": payload.safe_visibility_m,
                "dense_visibility_m": payload.dense_visibility_m,
                "very_dense_visibility_m": payload.very_dense_visibility_m,
                "stale_forecast_minutes": payload.stale_forecast_minutes,
            }
        )
        return service.update_thresholds(updated)

    @app.post("/api/risk/recalculate")
    def recalculate_risks() -> dict:
        assessments = service.recalculate_all_risks()
        return {"recalculated": len(assessments)}

    return app


app = create_app()
