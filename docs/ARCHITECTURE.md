# FogRoute System Architecture

FogRoute separates **weather ingestion**, **corridor geometry**, **deterministic fog-risk scoring**, **dispatch recommendation logic**, **persistence**, and **presentation** into clean modules.

## AWS Cloud Architecture

```mermaid
flowchart LR
    Dispatcher["Dispatcher Browser (Desktop / Mobile)"] --> Amplify["AWS Amplify Hosting (Next.js + Leaflet + Recharts)"]
    Amplify -->|HTTPS JSON| APIGW["Amazon API Gateway (HTTP API v2)"]
    APIGW --> ApiLambda["AWS Lambda: ApiHandlerFunction"]

    EventBridge["Amazon EventBridge (Hourly Schedule)"] --> IngestLambda["AWS Lambda: ForecastIngestionFunction"]
    IngestLambda -->|Archive Raw JSON| S3["Amazon S3 (Private Encrypted Bucket)"]
    IngestLambda -->|Normalized Snapshots| DDB_FC["DynamoDB: ForecastSnapshots"]
    IngestLambda -->|Recalculated Scores| DDB_RA["DynamoDB: RiskAssessments"]

    WeatherSrc["Weather Adapters (Simulated Demo / JSON Import / Open-Meteo)"] --> IngestLambda
    ApiLambda -->|Read/Write| DDB_TRIPS["DynamoDB: Trips (Optimistic Lock)"]
    ApiLambda -->|Audit Log| DDB_DEC["DynamoDB: DispatchDecisions"]
    ApiLambda -->|Corridor & Forecasts| DDB_SEG["DynamoDB: HighwaySegments & Forecasts"]
    ApiLambda -->|Archive Analysis| S3
```

## Local Development Architecture

When `FOGROUTE_DATA_MODE=simulated` (default for local development), FogRoute runs **without AWS credentials**:

- **Frontend:** Next.js dev server (`http://localhost:3000`)
- **Backend:** Python FastAPI server (`http://localhost:8000`)
- **Persistence:** `LocalJsonStore` (`backend/local_data/fogroute_state.json`) with the same optimistic version-locking contract as `AwsDynamoS3Store`.

## Core Modules

| Layer | File(s) | Responsibility |
| --- | --- | --- |
| Weather Ingestion | `backend/app/weather/` | Modular `WeatherAdapter` implementations (`SimulatedDemoWeatherAdapter`, `ImportedForecastAdapter`, `OpenMeteoWeatherAdapter`) |
| Corridor & Dataset | `backend/app/data/sample_corridor.py` | 5 NH19 hubs, 6 primary segments + 1 verified Delhi–Agra parallel link (`ALT-YEW-01`), 20 sample trips, 4 demo scenarios |
| Risk Engine | `backend/app/engine/risk_engine.py` | Deterministic 0–100 scoring across visibility, duration, night-fog window, and SLA buffer + data-freshness checks |
| Recommendation Engine | `backend/app/engine/recommendations.py` | Produces `DEPART AS SCHEDULED`, `DELAY AND REASSESS`, `CONSIDER ALTERNATIVE ROUTE`, or `MANUAL SAFETY REVIEW REQUIRED` with safety guardrails |
| Delay Calculator | `backend/app/engine/delay_calculator.py` | Transparent ETA delta, deadline slack, and SLA status (`ON_TIME`, `TIGHT`, `AT_RISK`, `MISSED`) |
| Persistence | `backend/app/storage/` | `LocalJsonStore` (local) and `AwsDynamoS3Store` (DynamoDB conditional writes + S3 snapshot archiving) |
| Lambda Handlers | `backend/app/handlers/` | `api_lambda.py`, `ingest_lambda.py`, `risk_lambda.py` |
