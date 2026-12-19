"""End-to-end API workflow, persistence, optimistic locking, and Lambda handler tests."""

from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from app.api.main import create_app
from app.config import AppSettings
from app.data.sample_corridor import IST
from app.handlers.api_lambda import handler as api_lambda_handler
from app.storage.local_store import LocalJsonStore


def _make_client() -> TestClient:
    store = LocalJsonStore(file_path=None, default_scenario="SCENARIO_B_SEVERE_FOG")
    app = create_app(custom_store=store, custom_settings=AppSettings())
    return TestClient(app)


def test_overview_and_trip_filtering_endpoints() -> None:
    client = _make_client()

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    overview = client.get("/api/overview")
    assert overview.status_code == 200
    data = overview.json()
    assert data["kpis"]["total_trips"] == 20
    assert data["is_simulated"] is True

    filtered = client.get("/api/trips", params={"origin": "DEL-HUB", "risk_level": "HIGH"})
    assert filtered.status_code == 200
    for item in filtered.json()["items"]:
        assert item["trip"]["origin"] == "DEL-HUB"
        assert item["assessment"]["risk_level"] == "HIGH"


def test_dispatcher_decision_updates_trip_and_persists_history() -> None:
    client = _make_client()

    detail = client.get("/api/trips/FR-107").json()
    orig_version = detail["trip"]["version"]
    revised_time = (datetime.now(IST).replace(hour=9, minute=30, second=0, microsecond=0)).isoformat()

    resp = client.post(
        "/api/trips/FR-107/decision",
        json={
            "dispatcher_action": "MODIFY_DEPARTURE",
            "revised_departure": revised_time,
            "notes": "Delaying until fog lifts after 09:00 IST.",
            "dispatcher_name": "A. Sharma",
            "expected_version": orig_version,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["trip"]["status"] == "DELAYED"
    assert body["trip"]["version"] == orig_version + 1
    assert body["decision"]["notes"] == "Delaying until fog lifts after 09:00 IST."

    # Stale expected_version must fail with 409 Conflict
    conflict = client.post(
        "/api/trips/FR-107/decision",
        json={
            "dispatcher_action": "REJECT",
            "notes": "Conflicting update",
            "expected_version": orig_version,
        },
    )
    assert conflict.status_code == 409

    # Decision appears in activity log
    decisions = client.get("/api/decisions", params={"trip_id": "FR-107"}).json()["decisions"]
    assert len(decisions) == 1
    assert decisions[0]["dispatcher_name"] == "A. Sharma"


def test_scenario_switching_changes_risk_profile() -> None:
    client = _make_client()

    res_a = client.post("/api/scenarios/switch", json={"scenario_id": "SCENARIO_A_NORMAL"})
    assert res_a.status_code == 200
    ov_a = client.get("/api/overview").json()
    assert ov_a["kpis"]["critical_risk_trips"] == 0

    res_d = client.post("/api/scenarios/switch", json={"scenario_id": "SCENARIO_D_STALE_FORECAST"})
    assert res_d.status_code == 200
    ov_d = client.get("/api/overview").json()
    assert ov_d["is_stale"] is True


def test_forecast_import_rejects_invalid_and_accepts_valid() -> None:
    client = _make_client()
    now = datetime.now(IST)

    bad = client.post(
        "/api/forecasts/import",
        json={
            "forecasts": [
                {
                    "segment_id": "NON-EXISTENT",
                    "visibility_m": 100,
                    "forecast_start": now.isoformat(),
                    "forecast_end": (now + timedelta(hours=2)).isoformat(),
                    "source": "IMD Test",
                }
            ]
        },
    )
    assert bad.status_code == 400

    good = client.post(
        "/api/forecasts/import",
        json={
            "is_simulated": False,
            "forecasts": [
                {
                    "segment_id": "SEG-03",
                    "visibility_m": 40,
                    "forecast_start": now.isoformat(),
                    "forecast_end": (now + timedelta(hours=4)).isoformat(),
                    "source": "IMD Agra Station Export",
                }
            ],
        },
    )
    assert good.status_code == 200
    assert good.json()["forecasts_loaded"] == 1


def test_aws_api_lambda_handler_processes_http_api_v2_event() -> None:
    event = {
        "version": "2.0",
        "rawPath": "/health",
        "rawQueryString": "",
        "headers": {"accept": "application/json"},
        "requestContext": {"http": {"method": "GET"}},
    }
    resp = api_lambda_handler(event, None)
    assert resp["statusCode"] == 200
    assert "fogroute-api" in resp["body"]

    staged_event = {
        "version": "2.0",
        "rawPath": "/dev/health",
        "rawQueryString": "",
        "headers": {"accept": "application/json"},
        "requestContext": {"stage": "dev", "http": {"method": "GET"}},
    }
    staged_resp = api_lambda_handler(staged_event, None)
    assert staged_resp["statusCode"] == 200
    assert "fogroute-api" in staged_resp["body"]


def test_aws_store_keeps_only_latest_assessment_per_trip() -> None:
    """Repeated recalculations must not inflate counts (one assessment per trip)."""
    from app.storage.aws_store import latest_assessment_per_trip
    from app.data.sample_corridor import build_sample_trips, get_highway_segments
    from app.engine.risk_engine import FogRiskEngine
    from app.weather.simulated import SimulatedDemoWeatherAdapter
    from app.config import RiskThresholds

    now = datetime.now(IST)
    segments = get_highway_segments()
    forecasts = SimulatedDemoWeatherAdapter(scenario_id="SCENARIO_B_SEVERE_FOG").fetch_forecasts(segments, now=now)
    trips = build_sample_trips(now=now)
    engine = FogRiskEngine(thresholds=RiskThresholds())

    old = [engine.assess_trip(trip=t, segments=segments, forecasts=forecasts, now=now) for t in trips]
    new = [engine.assess_trip(trip=t, segments=segments, forecasts=forecasts, now=now + timedelta(minutes=5)) for t in trips]

    result = latest_assessment_per_trip(old + new + old)

    assert len(result) == len(trips)
    assert {a.assessment_id for a in result} == {a.assessment_id for a in new}
