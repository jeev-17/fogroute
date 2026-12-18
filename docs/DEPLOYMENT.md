# FogRoute Deployment Guide (AWS SAM + AWS Amplify)

This guide explains how to deploy FogRoute to AWS using **AWS SAM** (Backend: Lambda, API Gateway, DynamoDB, S3, EventBridge) and **AWS Amplify Hosting** (Frontend: Next.js).

## Prerequisites

1. An **AWS Account** with IAM permissions to create CloudFormation stacks, Lambda functions, API Gateway APIs, DynamoDB tables, S3 buckets, EventBridge rules, and Amplify apps.
2. **Billing / Free Tier:** DynamoDB uses `PAY_PER_REQUEST`, Lambda/API Gateway/S3 are serverless pay-per-use. Review AWS Free Tier limits and set a billing alarm in AWS Budgets before deploying.
3. Local tools installed:
   - [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
   - [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
   - Python 3.12+ and Node.js 20+
4. Configure AWS credentials locally (never commit credentials to Git):
   ```powershell
   aws configure
   ```

---

## Step 1: Deploy the Backend Stack (AWS SAM)

From the repository root (`fogroute/`):

```powershell
cd infrastructure
sam build --template-file template.yaml
sam deploy --guided
```

Suggested `sam deploy --guided` answers:
- **Stack Name:** `fogroute-dev`
- **AWS Region:** `ap-south-1` (Mumbai)
- **Parameter EnvironmentName:** `dev`
- **Parameter AllowedCorsOrigin:** `http://localhost:3000` (update this to your Amplify URL once deployed!)
- **Parameter DataMode:** `aws`
- **Parameter EnableOpenMeteo:** `false` (or `true` to allow public Open-Meteo pulls)
- **Parameter ScheduleState:** `DISABLED` (change to `ENABLED` if you want hourly EventBridge triggers)
- **Confirm changes before deploy:** `Y`
- **Allow SAM CLI IAM role creation:** `Y`

### Expected Outputs

After deployment succeeds, CloudFormation prints:
- `ApiEndpointUrl`: e.g. `https://abc123xyz.execute-api.ap-south-1.amazonaws.com/dev`
- `ForecastBucketName`: e.g. `fogroute-forecasts-<account>-ap-south-1-dev`
- `TripsTableName`: `FogRoute-Trips-dev`

Test the deployed API:
```powershell
curl https://<your-api-id>.execute-api.ap-south-1.amazonaws.com/dev/health
```
Expected response:
```json
{"status":"ok","service":"fogroute-api","data_mode":"aws","corridor_id":"NH19-DEL-KNP"}
```

Calling `GET /api/overview` once automatically seeds the NH19 corridor hubs, segments, 20 simulated sample trips, and initial scenario forecasts into DynamoDB + archives the initial snapshot into S3.

---

## Step 2: Deploy the Frontend (AWS Amplify Hosting)

1. Push your FogRoute repository to a public (or connected) GitHub repository.
2. Open the **AWS Amplify Console** -> **Create new app** -> **Host web app** -> **GitHub**.
3. Select your repository and branch (`main`), and set the **App root directory** to `frontend`.
4. Amplify auto-detects Next.js. Verify the build settings (`frontend` app):
   - Build command: `npm ci && npm run build`
   - Output directory: `.next`
5. Add **Environment Variables** in Amplify Console before deploying:
   - `NEXT_PUBLIC_API_URL` = your `ApiEndpointUrl` from Step 1 (no trailing slash)
   - `NEXT_PUBLIC_APP_ENV` = `aws`
6. Click **Save and deploy**.

---

## Step 3: Lock Down CORS to Your Amplify URL

Once Amplify assigns your live URL (e.g. `https://main.d123456789.amplifyapp.com`), redeploy SAM with `AllowedCorsOrigin` set to that exact Amplify URL:

```powershell
sam deploy --parameter-overrides EnvironmentName=dev AllowedCorsOrigin=https://main.d123456789.amplifyapp.com DataMode=aws EnableOpenMeteo=false ScheduleState=DISABLED
```

---

## Troubleshooting

- **CORS error in browser:** Ensure `AllowedCorsOrigin` in `infrastructure/template.yaml` matches the exact Amplify origin (including `https://`, without trailing `/`).
- **500 Internal Server Error on first API call:** Check CloudWatch Logs for `fogroute-api-handler-dev` to confirm IAM policies and `FOGROUTE_DDB_*` table names match.
- **Map tiles fail to load:** Ensure corporate firewall/VPN is not blocking `tile.openstreetmap.org`.
- **Clean Up / Delete Stack:** To avoid any ongoing charges after the hackathon:
  1. Empty the S3 bucket `ForecastBucketName` in AWS Console.
  2. Run `sam delete --stack-name fogroute-dev`.
  3. Delete the Amplify app from the Amplify Console.
