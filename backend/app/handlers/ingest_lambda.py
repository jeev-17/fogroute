"""AWS Lambda handler for scheduled forecast ingestion via Amazon EventBridge."""

from __future__ import annotations

import json
import logging
from typing import Any
from app.api.main import create_store
from app.config import get_settings
from app.services.dispatch_service import DispatchService
from app.weather.base import WeatherSourceUnavailableError

logger = logging.getLogger("fogroute.lambda.ingest")


def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Triggered by EventBridge schedule to refresh forecasts, archive to S3, and recompute risks."""
    settings = get_settings()
    store = create_store(settings)
    service = DispatchService(store=store, settings=settings)

    if settings.enable_open_meteo or settings.data_mode == "open_meteo":
        try:
            result = service.refresh_from_open_meteo()
            logger.info("Scheduled live forecast ingestion succeeded: %s", json.dumps(result, default=str))
            return {"status": "ok", "mode": "open_meteo", **result}
        except WeatherSourceUnavailableError as exc:
            logger.error("Scheduled live forecast ingestion failed (no fake substitution): %s", exc)
            return {"status": "error", "mode": "open_meteo", "detail": str(exc)}

    # In simulated/demo mode, refresh the active scenario snapshot cleanly
    scenario_id = store.get_active_scenario()
    result = service.switch_scenario(scenario_id)
    logger.info("Scheduled demo scenario refresh completed: %s", scenario_id)
    return {"status": "ok", "mode": "simulated", "scenario_id": scenario_id, "forecasts_loaded": result["forecasts_loaded"]}
