"""AWS Lambda handler for on-demand or batch risk recalculation."""

from __future__ import annotations

import logging
from typing import Any
from app.api.main import create_store
from app.config import get_settings
from app.services.dispatch_service import DispatchService

logger = logging.getLogger("fogroute.lambda.risk")


def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Recalculate fog-risk assessments for all planned corridor trips."""
    settings = get_settings()
    store = create_store(settings)
    service = DispatchService(store=store, settings=settings)

    assessments = service.recalculate_all_risks()
    logger.info("Batch risk recalculation completed for %d trips", len(assessments))
    return {
        "status": "ok",
        "assessments_recalculated": len(assessments),
        "corridor_id": settings.corridor_id,
    }
