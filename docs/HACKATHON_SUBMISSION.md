# FogRoute — Hackathon Submission Write-Up

## Official Event Alignment (AWS Winter Hackathon 2026 / Winter Hacks)
- **Event:** AWS Winter Hackathon 2026 (Winter Hacks, Bharat Builds Tour)
- **Submission Window:** December 17 – December 20, 2026
- **Deliverables Prepared:** Working AWS-ready prototype, public GitHub-ready codebase, architecture & deployment documentation, and under-3-minute demo script.
- *Reminder for solo student applicant:* Complete student verification via SheerID on AWS Builder Center and verify your submission before the portal deadline (December 20, 2026, Midnight IST).

## Problem Statement
Dense winter fog across North India severely reduces visibility along major freight corridors such as NH19 (Delhi–Agra–Kanpur). General weather alerts fail to answer operational logistics questions: which scheduled trucks traverse fog-hit segments during peak risk hours, whether delaying departure protects safety without breaking delivery SLAs, and whether forecast data is fresh enough to trust.

## Solution
FogRoute is a **fog-aware highway logistics and dispatch intelligence prototype** that correlates segment-level visibility forecasts with planned truck departure windows, travel durations, and delivery deadlines to produce explainable risk scores, delay-impact projections, and auditable dispatch recommendations.

## Meaningful AWS Usage
- **AWS Amplify Hosting:** Hosts the Next.js TypeScript dispatcher command dashboard.
- **Amazon API Gateway (HTTP API v2):** Exposes validated, CORS-restricted, rate-throttled REST endpoints.
- **AWS Lambda (Python 3.12):** Runs the API handler, scheduled forecast ingestion, and batch risk recalculation.
- **Amazon DynamoDB:** Persists highway segments, forecast snapshots, trips (with optimistic locking via `ConditionExpression`), risk assessments, and dispatcher decision audit logs.
- **Amazon S3:** Archives raw forecast snapshots and trip-analysis exports in an encrypted private bucket with lifecycle expiration.
- **Amazon EventBridge:** Triggers periodic forecast ingestion and risk recalculation when enabled.

## Differentiation
Commercial TMS platforms, meteorological agencies (IMD), and highway safety systems already address parts of routing and weather monitoring. FogRoute demonstrates a focused, beginner-maintainable decision-support workflow that specifically links **segment time-window fog overlap**, **explainable deterministic scoring**, **data-freshness safety guardrails**, and **SLA delay trade-offs** into a single dispatcher workflow.

## Known Limitations
1. **Forecast Source:** Official IMD APIs require institutional registration, static public IP whitelisting, and JWT Bearer credentials. Consequently, the prototype ships with clearly labeled `SIMULATED DATA` scenarios, a validated JSON import adapter (for IMD exports), and an optional Open-Meteo public forecast adapter.
2. **Corridor Scope & Geometry:** Focused strictly on NH19 (Delhi–Agra–Kanpur) using preconfigured OpenStreetMap reference coordinates rather than live GPS telemetry or live traffic feeds.
3. **Scoring Model:** Risk scores (0–100) are deterministic operational indicators based on configurable thresholds, not statistically validated accident probabilities.
4. **Authentication:** The prototype focuses on the core dispatch workflow without enterprise SSO/Cognito login.

## Future Scope
- Official IMD Highway Nowcast & 5-Day Warning API integration once static IP and JWT credentials are provisioned.
- Amazon Cognito role-based dispatcher authentication and multi-corridor expansion (NH44, NH48).
- Amazon SNS notifications to hub managers when a scheduled truck is flagged `CRITICAL`.
- Historical fog-delay analytics using Amazon Athena over the archived S3 trip-analysis dataset.
