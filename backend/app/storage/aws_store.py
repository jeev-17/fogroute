"""AWS DynamoDB + Amazon S3 persistence store using boto3."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import json
from typing import Any
from app.config import AppSettings, RiskThresholds
from app.models import (
    DispatchDecision,
    ForecastSnapshot,
    HighwaySegment,
    LogisticsHub,
    RiskAssessment,
    Trip,
)
from app.storage.base import ConcurrencyConflictError, FogRouteStore

try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:  # pragma: no cover - boto3 is installed in AWS Lambda runtime
    boto3 = None  # type: ignore[assignment]
    ClientError = Exception  # type: ignore[misc,assignment]


def _to_ddb(value: Any) -> Any:
    """Convert floats recursively to Decimal for DynamoDB compatibility."""
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: _to_ddb(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [_to_ddb(v) for v in value]
    return value


def _from_ddb(value: Any) -> Any:
    """Convert Decimal values back to int/float for Pydantic parsing."""
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    if isinstance(value, dict):
        return {k: _from_ddb(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_from_ddb(v) for v in value]
    return value


def latest_assessment_per_trip(assessments: list[RiskAssessment]) -> list[RiskAssessment]:
    """Return one assessment per trip: the one with the latest assessed_at."""
    latest: dict[str, RiskAssessment] = {}
    for asm in assessments:
        current = latest.get(asm.trip_id)
        if current is None or asm.assessed_at >= current.assessed_at:
            latest[asm.trip_id] = asm
    return list(latest.values())


class AwsDynamoS3Store(FogRouteStore):
    """Production AWS store backed by DynamoDB tables and an S3 bucket."""

    CONFIG_KEY_SCENARIO = "__CONFIG_SCENARIO__"
    CONFIG_KEY_THRESHOLDS = "__CONFIG_THRESHOLDS__"
    CONFIG_KEY_HUBS = "__CONFIG_HUBS__"

    def __init__(self, settings: AppSettings) -> None:
        if boto3 is None:
            raise RuntimeError("boto3 is required when FOGROUTE_DATA_MODE=aws")
        self.settings = settings
        self.corridor_id = settings.corridor_id
        self.ddb = boto3.resource("dynamodb", region_name=settings.aws_region)
        self.s3 = boto3.client("s3", region_name=settings.aws_region)

        self.segments_table = self.ddb.Table(settings.ddb_segments_table)
        self.forecasts_table = self.ddb.Table(settings.ddb_forecasts_table)
        self.trips_table = self.ddb.Table(settings.ddb_trips_table)
        self.assessments_table = self.ddb.Table(str(settings.ddb_assessments_table))
        self.decisions_table = self.ddb.Table(settings.ddb_decisions_table)

    def _put_config_item(self, segment_id: str, payload: dict[str, Any]) -> None:
        self.segments_table.put_item(
            Item=_to_ddb({"corridor_id": "__META__", "segment_id": segment_id, "payload": payload})
        )

    def _get_config_item(self, segment_id: str) -> dict[str, Any] | None:
        resp = self.segments_table.get_item(Key={"corridor_id": "__META__", "segment_id": segment_id})
        item = resp.get("Item")
        return _from_ddb(item["payload"]) if item and "payload" in item else None

    def get_active_scenario(self) -> str:
        item = self._get_config_item(self.CONFIG_KEY_SCENARIO)
        return str(item["scenario_id"]) if item else self.settings.default_scenario

    def set_active_scenario(self, scenario_id: str) -> None:
        self._put_config_item(self.CONFIG_KEY_SCENARIO, {"scenario_id": scenario_id})

    def get_thresholds(self) -> RiskThresholds:
        item = self._get_config_item(self.CONFIG_KEY_THRESHOLDS)
        return RiskThresholds.model_validate(item) if item else self.settings.thresholds

    def save_thresholds(self, thresholds: RiskThresholds) -> None:
        self._put_config_item(self.CONFIG_KEY_THRESHOLDS, thresholds.model_dump(mode="json"))

    def get_hubs(self) -> list[LogisticsHub]:
        item = self._get_config_item(self.CONFIG_KEY_HUBS)
        if not item:
            return []
        return [LogisticsHub.model_validate(h) for h in item.get("hubs", [])]

    def save_hubs(self, hubs: list[LogisticsHub]) -> None:
        self._put_config_item(
            self.CONFIG_KEY_HUBS, {"hubs": [h.model_dump(mode="json") for h in hubs]}
        )

    def get_segments(self) -> list[HighwaySegment]:
        resp = self.segments_table.query(
            KeyConditionExpression="corridor_id = :cid",
            ExpressionAttributeValues={":cid": self.corridor_id},
        )
        return [HighwaySegment.model_validate(_from_ddb(item)) for item in resp.get("Items", [])]

    def save_segments(self, segments: list[HighwaySegment]) -> None:
        with self.segments_table.batch_writer() as batch:
            for seg in segments:
                batch.put_item(Item=_to_ddb(seg.model_dump(mode="json")))

    def get_forecasts(self) -> list[ForecastSnapshot]:
        resp = self.forecasts_table.scan()
        items = resp.get("Items", [])
        return [ForecastSnapshot.model_validate(_from_ddb(item)) for item in items]

    def save_forecasts(self, forecasts: list[ForecastSnapshot], archive_label: str = "snapshot") -> str | None:
        # Clear previous active forecast snapshots for clean window lookup, then write new batch
        existing = self.forecasts_table.scan(ProjectionExpression="segment_id, forecast_id").get("Items", [])
        with self.forecasts_table.batch_writer() as batch:
            for old in existing:
                batch.delete_item(Key={"segment_id": old["segment_id"], "forecast_id": old["forecast_id"]})
            for fc in forecasts:
                batch.put_item(Item=_to_ddb(fc.model_dump(mode="json")))

        if self.settings.s3_bucket:
            ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            key = f"forecasts/{self.corridor_id}/{archive_label}-{ts}.json"
            self.s3.put_object(
                Bucket=self.settings.s3_bucket,
                Key=key,
                Body=json.dumps([f.model_dump(mode="json") for f in forecasts], indent=2).encode("utf-8"),
                ContentType="application/json",
            )
            return f"s3://{self.settings.s3_bucket}/{key}"
        return None

    def get_trips(self) -> list[Trip]:
        resp = self.trips_table.query(
            KeyConditionExpression="corridor_id = :cid",
            ExpressionAttributeValues={":cid": self.corridor_id},
        )
        return [Trip.model_validate(_from_ddb(item)) for item in resp.get("Items", [])]

    def get_trip(self, trip_id: str) -> Trip | None:
        resp = self.trips_table.get_item(Key={"corridor_id": self.corridor_id, "trip_id": trip_id})
        item = resp.get("Item")
        return Trip.model_validate(_from_ddb(item)) if item else None

    def save_trips(self, trips: list[Trip]) -> None:
        with self.trips_table.batch_writer() as batch:
            for trip in trips:
                doc = trip.model_dump(mode="json")
                doc["corridor_id"] = self.corridor_id
                batch.put_item(Item=_to_ddb(doc))

    def update_trip_with_version(self, trip: Trip, expected_version: int) -> Trip:
        updated = trip.model_copy(update={"version": expected_version + 1})
        doc = updated.model_dump(mode="json")
        doc["corridor_id"] = self.corridor_id
        try:
            self.trips_table.put_item(
                Item=_to_ddb(doc),
                ConditionExpression="version = :expected_version",
                ExpressionAttributeValues={":expected_version": expected_version},
            )
            return updated
        except ClientError as exc:
            code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
            if code == "ConditionalCheckFailedException":
                raise ConcurrencyConflictError(
                    f"Trip {trip.trip_id} was modified concurrently (expected version {expected_version})."
                ) from exc
            raise

    def get_assessments(self) -> list[RiskAssessment]:
        # Scan every page (a single scan call returns at most 1 MB).
        items: list[dict] = []
        resp = self.assessments_table.scan()
        items.extend(resp.get("Items", []))
        while resp.get("LastEvaluatedKey"):
            resp = self.assessments_table.scan(ExclusiveStartKey=resp["LastEvaluatedKey"])
            items.extend(resp.get("Items", []))
        assessments = [RiskAssessment.model_validate(_from_ddb(item)) for item in items]
        # Every recalculation adds new rows (random assessment_id), so keep
        # only the most recent assessment per trip, matching the local store.
        return latest_assessment_per_trip(assessments)

    def save_assessments(self, assessments: list[RiskAssessment]) -> None:
        with self.assessments_table.batch_writer() as batch:
            for asm in assessments:
                batch.put_item(Item=_to_ddb(asm.model_dump(mode="json")))

        if self.settings.s3_bucket:
            ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            key = f"trip-analysis/{self.corridor_id}/assessments-{ts}.json"
            self.s3.put_object(
                Bucket=self.settings.s3_bucket,
                Key=key,
                Body=json.dumps([a.model_dump(mode="json") for a in assessments], indent=2).encode("utf-8"),
                ContentType="application/json",
            )

    def get_decisions(self, trip_id: str | None = None) -> list[DispatchDecision]:
        if trip_id:
            resp = self.decisions_table.query(
                KeyConditionExpression="trip_id = :tid",
                ExpressionAttributeValues={":tid": trip_id},
            )
            items = resp.get("Items", [])
        else:
            items = self.decisions_table.scan().get("Items", [])
        decisions = [DispatchDecision.model_validate(_from_ddb(i)) for i in items]
        return sorted(decisions, key=lambda d: d.created_at, reverse=True)

    def save_decision(self, decision: DispatchDecision) -> None:
        self.decisions_table.put_item(Item=_to_ddb(decision.model_dump(mode="json")))
