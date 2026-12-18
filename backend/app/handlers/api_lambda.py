"""AWS Lambda handler bridging API Gateway HTTP API v2 / REST v1 events to FastAPI."""

from __future__ import annotations

import base64
import json
import logging
from typing import Any
from fastapi.testclient import TestClient
from app.api.main import app

logger = logging.getLogger("fogroute.lambda.api")
_client = TestClient(app)


def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Handle API Gateway HTTP API v2.0 or REST API v1.0 proxy events."""
    request_ctx = event.get("requestContext", {})
    http_meta = request_ctx.get("http", {})

    method = http_meta.get("method") or event.get("httpMethod", "GET")
    raw_path = event.get("rawPath") or event.get("path", "/")
    stage = request_ctx.get("stage")
    if stage and stage != "$default":
        stage_prefix = f"/{stage}"
        if raw_path == stage_prefix:
            raw_path = "/"
        elif raw_path.startswith(f"{stage_prefix}/"):
            raw_path = raw_path[len(stage_prefix):]
    raw_query = event.get("rawQueryString") or ""
    if not raw_query and event.get("queryStringParameters"):
        from urllib.parse import urlencode

        raw_query = urlencode(event["queryStringParameters"])

    path = f"{raw_path}?{raw_query}" if raw_query else raw_path
    headers = {k: v for k, v in (event.get("headers") or {}).items() if v is not None}

    body_str = event.get("body")
    body_bytes: bytes | None = None
    if body_str is not None:
        body_bytes = (
            base64.b64decode(body_str)
            if event.get("isBase64Encoded")
            else body_str.encode("utf-8")
        )

    response = _client.request(method=method, url=path, headers=headers, content=body_bytes)

    resp_headers = {
        k: v
        for k, v in response.headers.items()
        if k.lower() not in ("content-length", "transfer-encoding", "content-encoding")
    }

    return {
        "statusCode": response.status_code,
        "headers": resp_headers,
        "body": response.text,
        "isBase64Encoded": False,
    }
