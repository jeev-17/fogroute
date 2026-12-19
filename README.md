# FogRoute

**Weather-aware logistics. Safer journeys. Smarter dispatch.**

FogRoute is a **fog-aware highway logistics and dispatch intelligence platform** built for the **AWS Winter Hackathon 2026**. It focuses on North India's winter-fog freight corridor along **NH19 (Delhi – Agra – Kanpur)**, translating highway visibility forecasts into trip-specific risk scores, explainable dispatch recommendations, and delivery-delay impact estimates.

> **Disclaimer:** FogRoute is an independent hackathon decision-support prototype. It is **not** an official Amazon system and does not access Amazon internal logistics data or infrastructure.

---

## Live Demo

**https://fogroute.amplify.app**

Hosted on AWS Amplify Hosting, backed by an API Gateway + Lambda + DynamoDB + S3 stack in `ap-south-1` (Mumbai).

**First thing to try:** open the scenario dropdown (top right) and pick **Scenario B: Severe NH19 Winter Fog**. This reloads the demo forecasts and all 20 trips relative to the current time and recalculates every risk score.

> **If you see a red "STALE FORECAST WARNING":** that is FogRoute's safety guardrail working as designed. Forecast data older than 180 minutes suspends confident dispatch clearance and requires manual safety review. Selecting a scenario loads a fresh snapshot and clears it. (Scenario D deliberately demonstrates this stale-data behavior.)

---

## Core Features

1. **Dispatcher Command Overview (`/`)** — Real-time corridor KPIs, risk distribution chart, priority fog alerts, weather freshness strip, and recent dispatch decisions.
2. **Interactive NH19 Corridor Map (`/map`)** — Built with Leaflet & OpenStreetMap reference coordinates across 5 logistics hubs (`DEL-HUB`, `FBD-HUB`, `MTR-HUB`, `AGR-HUB`, `KNP-HUB`), 6 primary NH19 segments, and 1 parallel link (`ALT-YEW-01`). Click any segment or highlight any trip route.
3. **Truck Journey Management (`/trips`)** — 20 realistic NH19 truck journeys (`FR-101` – `FR-120`) with search and filtering by risk level, origin, destination, departure window, and dispatch status.
4. **Explainable Fog Risk Engine (`/risk`)** — Deterministic 0–100 scoring across 4 transparent factors:
   - Visibility & Fog Severity (`0–45 pts`)
   - Exposure Duration & Route Share (`0–25 pts`)
   - Time-of-Travel Vulnerability during peak IST radiation-fog hours (`0–15 pts`)
   - Deadline & SLA Tightness (`0–15 pts`)
5. **Smart Dispatch Recommendations (`/recommendations`)** — Generates `DEPART AS SCHEDULED`, `DELAY AND REASSESS`, `CONSIDER ALTERNATIVE ROUTE`, or `MANUAL SAFETY REVIEW REQUIRED`, with explicit safety guardrails (never marks an alternate route safe without verified geometry, travel time, and fresh clear forecast coverage).
6. **Delivery Delay Impact & Decision Workflow** — Quantifies additional delay, projected arrival, and SLA status (`ON_TIME`, `TIGHT`, `AT_RISK`, `MISSED`). Dispatchers can accept, modify departure time, reject, or escalate with operational notes and optimistic version locking.
7. **Forecast Intelligence & Freshness Guardrails (`/forecasts`)** — Tracks source provenance, `retrieved_at` timestamps, and stale-data warnings (`>180 min` suspends confident automated clearance).
8. **Activity Log & Settings (`/activity`, `/settings`)** — Full audit trail, one-click demo scenario selector (Scenarios A–D), configurable thresholds, and validated JSON forecast import.

---

## Architecture

```mermaid
flowchart LR
    Dispatcher["Dispatcher Browser"] --> Amplify["AWS Amplify Hosting (Next.js)"]
    Amplify -->|HTTPS| APIGW["Amazon API Gateway (HTTP API)"]
    APIGW --> ApiLambda["AWS Lambda (ApiHandlerFunction)"]
    EventBridge["Amazon EventBridge"] --> IngestLambda["AWS Lambda (ForecastIngestionFunction)"]
    IngestLambda --> S3["Amazon S3 (Forecast Archive)"]
    IngestLambda --> DDB["Amazon DynamoDB (5 Tables)"]
    ApiLambda --> DDB
    ApiLambda --> S3
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed module responsibilities.

### How each AWS service is used

| Service | Role in FogRoute |
|---|---|
| **AWS Amplify Hosting** | Serves the Next.js dispatcher dashboard as a static site |
| **Amazon API Gateway (HTTP API)** | Public HTTPS entry point with throttling and a CORS allow-list |
| **AWS Lambda** | Runs the FastAPI risk, recommendation and decision logic (API handler, forecast ingestion, risk recalculation) |
| **Amazon DynamoDB** | Five tables: segments, forecast snapshots, trips, risk assessments, dispatch decisions (conditional writes for optimistic locking) |
| **Amazon S3** | Private, encrypted archive of forecast snapshots |
| **Amazon EventBridge** | Optional hourly forecast ingestion schedule (disabled by default) |

---

## Real vs. Simulated

- Trips, segments and the default forecasts are **simulated demo data**, clearly labeled in the UI (`SIMULATED DATA` badge).
- The risk engine, recommendations, delay calculator, decision workflow and audit log are **real, deterministic logic** with unit tests.
- Real forecasts can be loaded through the validated JSON import (IMD-compatible format) or the optional Open-Meteo adapter.
- Alternative routes are never marked safe without verified geometry, travel time and a fresh clear forecast.

---

## Technology Stack

- **Frontend:** Next.js 15, React 18, TypeScript, Tailwind CSS, Recharts, Leaflet / React-Leaflet, Lucide Icons
- **Backend:** Python 3.12, FastAPI, Pydantic v2, httpx, pytest
- **AWS Infrastructure (SAM):** AWS Lambda, Amazon API Gateway HTTP API, Amazon DynamoDB, Amazon S3, Amazon EventBridge, AWS Amplify Hosting

---

## Project Structure

```text
fogroute/
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
├── backend/
│   ├── pytest.ini
│   ├── requirements.txt
│   ├── app/
│   │   ├── config.py                  # Configurable thresholds & env settings
│   │   ├── models.py                  # Pydantic domain models
│   │   ├── api/main.py                # FastAPI REST endpoints
│   │   ├── data/sample_corridor.py    # NH19 hubs, segments, 20 trips, Scenarios A-D
│   │   ├── engine/
│   │   │   ├── risk_engine.py         # Deterministic scoring & freshness engine
│   │   │   ├── recommendations.py     # Dispatch recommendations & safety rules
│   │   │   └── delay_calculator.py    # Transparent delay & SLA impact calculator
│   │   ├── handlers/
│   │   │   ├── api_lambda.py          # API Gateway Lambda proxy bridge
│   │   │   ├── ingest_lambda.py       # EventBridge forecast ingestion handler
│   │   │   └── risk_lambda.py         # Batch risk recalculation handler
│   │   ├── services/dispatch_service.py
│   │   ├── storage/
│   │   │   ├── base.py                # Store contract + ConcurrencyConflictError
│   │   │   ├── local_store.py         # Local JSON state store (no AWS creds needed)
│   │   │   └── aws_store.py           # DynamoDB conditional writes + S3 archiving
│   │   └── weather/
│   │       ├── base.py                # WeatherAdapter ABC & validation
│   │       ├── simulated.py           # Demo scenarios A-D (is_simulated=True)
│   │       ├── json_import.py         # IMD-compatible JSON forecast importer
│   │       └── open_meteo.py          # Optional public Open-Meteo adapter
│   └── tests/                         # 16 unit & API integration tests
├── infrastructure/
│   ├── template.yaml                  # AWS SAM template
│   ├── samconfig.toml.example
│   └── iam-least-privilege-notes.md
├── docs/
│   ├── API.md
│   ├── ARCHITECTURE.md
│   ├── DEMO_SCRIPT.md
│   ├── DEPLOYMENT.md
│   └── HACKATHON_SUBMISSION.md
└── frontend/
    ├── package.json
    └── src/
        ├── app/                       # 8 Next.js App Router pages
        ├── components/                # Sidebar shell, Leaflet map, Recharts, Decision drawer
        ├── context/FogRouteContext.tsx
        └── lib/                       # Typed API client, types, formatting helpers
```

---

## Local Setup & Running (No AWS Credentials Required)

### 1. Start the Backend API (`http://localhost:8000`)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.api.main:app --reload --port 8000
```

> Note: The backend runs in `FOGROUTE_DATA_MODE=simulated` by default and persists local session state to `backend/local_data/fogroute_state.json`. All simulated data is clearly labeled `SIMULATED DATA` in the UI.

### 2. Start the Frontend (`http://localhost:3000`)

In a second terminal:

```powershell
cd frontend
npm install
copy ..\.env.example .env.local
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

---

## Running Tests

### Backend Tests (`pytest`)
```powershell
cd backend
python -m pytest -v
```

### Frontend Verification
```powershell
cd frontend
npm test
npm run typecheck
npm run build
```

---

## Environment Variables

See `.env.example` for all options:
- `FOGROUTE_DATA_MODE`: `simulated` (local demo) | `aws` (DynamoDB + S3)
- `FOGROUTE_ALLOWED_ORIGINS`: Comma-separated CORS origins (`http://localhost:3000`)
- `FOGROUTE_SAFE_VISIBILITY_M` / `FOGROUTE_DENSE_VISIBILITY_M` / `FOGROUTE_VERY_DENSE_VISIBILITY_M`: Visibility thresholds in meters
- `FOGROUTE_STALE_FORECAST_MINUTES`: Freshness cutoff (default `180`)
- `FOGROUTE_ENABLE_OPEN_METEO`: `true` or `false`
- `NEXT_PUBLIC_API_URL`: Backend URL for the Next.js frontend

---

## AWS Deployment & Demo Script

- Full AWS SAM + AWS Amplify deployment instructions: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)
- API documentation: [docs/API.md](docs/API.md)
- 3-minute hackathon demo script: [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)
- Hackathon write-up, limitations & future scope: [docs/HACKATHON_SUBMISSION.md](docs/HACKATHON_SUBMISSION.md)

---

## Screenshots

- *Overview Dashboard* — KPIs, risk distribution chart, priority alerts (`/`).
- *Live NH19 Corridor Map* — Segment-level fog severity & route highlighting (`/map`).
- *Trip Inspector & Decision Workflow* — 4-factor risk breakdown, delay impact, and decision form.

---

## License

MIT License — see [LICENSE](LICENSE).
