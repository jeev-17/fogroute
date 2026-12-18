# Least-Privilege IAM Notes for FogRoute

Each Lambda function in `template.yaml` receives only the DynamoDB and S3 permissions it requires:

1. `ApiHandlerFunction`:
   - DynamoDB CRUD scoped exclusively to the five `FogRoute-*` tables.
   - S3 Read/Write scoped exclusively to `ForecastDataBucket`.
   - No IAM wildcard (`*`) resource access.

2. `ForecastIngestionFunction`:
   - DynamoDB write access to segments, forecasts, trips, and risk assessments (no write access to `DispatchDecisionsTable`, so automated ingestion can never overwrite human dispatcher decisions).
   - S3 Write access only to archive forecast bundles.

3. `RiskRecalculationFunction`:
   - DynamoDB Read-only on segments and forecasts; CRUD on trips/assessments; no access to `DispatchDecisionsTable`.

4. `ForecastDataBucket`:
   - `BlockPublicAcls`, `BlockPublicPolicy`, `IgnorePublicAcls`, `RestrictPublicBuckets` all `true`.
   - Server-side AES-256 encryption enabled by default.
   - 90-day lifecycle expiration rule to control storage costs.
