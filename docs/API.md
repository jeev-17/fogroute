# FogRoute REST API Reference

Base URL:
- Local: `http://localhost:8000`
- AWS: `https://<api-id>.execute-api.<region>.amazonaws.com/dev`

## Endpoints

### Health & Overview
- `GET /health` — Service health, active `data_mode`, and `corridor_id`.
- `GET /api/overview` — Corridor KPIs, risk distribution, priority alerts, recent decisions, active scenario, and freshness metadata.
- `GET /api/corridor` — NH19 logistics hubs and highway segment geometries.

### Trips & Dispatch Decisions
- `GET /api/trips` — List trips with risk assessments.
  - Optional query params: `risk_level`, `origin`, `destination`, `status`, `departure_window` (`NIGHT_FOG`, `EARLY_MORNING`, `DAYTIME`, `EVENING`), `search`.
- `GET /api/trips/{trip_id}` — Detailed trip record, risk assessment, and decision history.
- `POST /api/trips/{trip_id}/decision` — Record a dispatcher decision (`ACCEPT`, `REJECT`, `MODIFY_DEPARTURE`, `ESCALATE_REVIEW`).
  - Body: `{ "dispatcher_action": "MODIFY_DEPARTURE", "revised_departure": "2026-12-18T09:30:00+05:30", "notes": "...", "dispatcher_name": "...", "expected_version": 1 }`
  - Returns `409 Conflict` if `expected_version` does not match current persisted trip version.
- `GET /api/decisions` — Chronological dispatch decision audit log (optional `?trip_id=FR-102`).

### Forecasts & Ingestion
- `GET /api/forecasts` — Active segment forecast snapshots and freshness limit.
- `POST /api/forecasts/import` — Validate and ingest custom/IMD-formatted JSON forecast windows.
- `POST /api/forecasts/refresh-live` — Fetch public hourly visibility forecasts from Open-Meteo (requires `FOGROUTE_ENABLE_OPEN_METEO=true`; returns `403` if disabled or `502` if upstream is unreachable).

### Demo Scenarios & Configuration
- `POST /api/scenarios/switch` — Switch between `SCENARIO_A_NORMAL`, `SCENARIO_B_SEVERE_FOG`, `SCENARIO_C_DEADLINE_CONFLICT`, and `SCENARIO_D_STALE_FORECAST`.
- `GET /api/settings` — Active mode, scenarios, thresholds, and AWS table/bucket configuration flags.
- `PUT /api/settings/thresholds` — Update `safe_visibility_m`, `dense_visibility_m`, `very_dense_visibility_m`, and `stale_forecast_minutes`, then recalculate all trip risks.
- `POST /api/risk/recalculate` — Trigger batch risk recalculation across all corridor trips.
