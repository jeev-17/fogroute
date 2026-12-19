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

> **Re-deploying later?** `sam deploy` may reuse stale answers saved in `samconfig.toml` (for example `AllowedCorsOrigin=http://localhost:3000`) and silently undo your CORS setting. Pass the parameters explicitly:
> ```powershell
> sam deploy --stack-name fogroute-dev --region ap-south-1 --capabilities CAPABILITY_IAM --parameter-overrides EnvironmentName=dev AllowedCorsOrigin=https://<your-amplify-domain> DataMode=aws EnableOpenMeteo=false ScheduleState=DISABLED
> ```
> Read the change set before confirming: only **Modify** on the Lambda functions is expected. Stop if it shows **Remove** or **Replace** on a DynamoDB table or the S3 bucket.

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
3. Select your repository and branch (`main`).
4. Set the build settings exactly as follows (these are the settings verified to work for this repository):

   | Setting | Value |
   |---|---|
   | **Root directory** | *(leave empty)* |
   | **Install command** | `npm --prefix frontend install` |
   | **Build command** | `npm --prefix frontend run build` |
   | **Output directory** | `frontend/out` |

   Why these values:
   - **Root directory is empty.** Setting it to `frontend` made the Amplify Gen 3 build runner fail within one second with `failed to spawn command ... No such file or directory` and no build log. The `--prefix frontend` commands point at the folder instead.
   - **Output directory is `frontend/out`.** `frontend/next.config.ts` sets `output: "export"`, so `npm run build` produces a plain static website in `frontend/out`. The old value `frontend/.next` is Next.js's internal build folder, not a website, and the site shows `Not Found`.
   - Type these values by hand. A stray leading space pasted into a command field makes the runner look for a program with a space in its name.
5. Add an **Environment variable** in Amplify Console **before** deploying:
   - `NEXT_PUBLIC_API_URL` = the real `ApiEndpointUrl` from Step 1, for example `https://abc123xyz.execute-api.ap-south-1.amazonaws.com/dev` (no trailing slash, include the stage name such as `/dev`)
   - Optional: `NEXT_PUBLIC_APP_ENV` = `aws` (informational; the app does not read it)

   Do not paste placeholder text as the value. The URL is baked into the site at build time, so **changing it requires a new deployment**.
6. Click **Save and deploy**.

---

## Step 3: Lock Down CORS to Your Amplify URL

Once Amplify assigns your live URL (for example `https://fogroute.amplify.app`), update `AllowedCorsOrigin` to that exact origin. The API allows **one** origin only, so the preview and production domains cannot both work at the same time. You can do this from the **CloudFormation console** (stack -> **Update** -> **Use existing template** -> change the parameter), or redeploy SAM:

```powershell
sam deploy --parameter-overrides EnvironmentName=dev AllowedCorsOrigin=https://main.d123456789.amplifyapp.com DataMode=aws EnableOpenMeteo=false ScheduleState=DISABLED
```

---

## Troubleshooting

- **Amplify build fails after 1 second with `Failed to spawn process: No such file or directory` and empty logs:** Clear the Amplify **Root directory** field and use the `--prefix frontend` commands from Step 2. Also check for a stray space at the start of a command field.
- **Amplify build succeeds but the site shows `Not Found`:** The output directory must be `frontend/out`, not `frontend/.next`, and `frontend/next.config.ts` must contain `output: "export"`.
- **Site loads but shows `Request failed (404)` on every page:** `NEXT_PUBLIC_API_URL` holds a wrong or placeholder value. Set it to the real `ApiEndpointUrl` (with the stage, no trailing slash) and **redeploy**.
- **Site shows `Cannot reach FogRoute backend` and the browser console says `blocked by CORS policy`:** The API is not sending `Access-Control-Allow-Origin` for your site's origin. Check that `AllowedCorsOrigin` in CloudFormation exactly equals the address in the browser bar (`https://...`, no trailing slash, no `www`), and check **API Gateway -> your API -> CORS** shows the same value. Opening an API URL directly in a tab always works because it is not subject to CORS.
- **Red `STALE FORECAST WARNING` banner:** This is the designed freshness guardrail. Forecast data older than 180 minutes suspends confident dispatch clearance. Pick a scenario in the dropdown (top right) to load a fresh snapshot. Scenario D deliberately demonstrates the stale state.
- **Dashboard counts are higher than the 20 trips (for example 60 assessments):** Older backend versions kept every recalculation's assessments in DynamoDB. Deploy the current backend (the API reader now keeps only the latest assessment per trip). To clear old rows, empty the `RiskAssessments` table in the DynamoDB console and pick a scenario once.
- **CORS error in browser:** Ensure `AllowedCorsOrigin` in `infrastructure/template.yaml` matches the exact Amplify origin (including `https://`, without trailing `/`).
- **500 Internal Server Error on first API call:** Check CloudWatch Logs for `fogroute-api-handler-dev` to confirm IAM policies and `FOGROUTE_DDB_*` table names match.
- **Map tiles fail to load:** Ensure corporate firewall/VPN is not blocking `tile.openstreetmap.org`.
- **Clean Up / Delete Stack:** To avoid any ongoing charges after the hackathon:
  1. Empty the S3 bucket `ForecastBucketName` in AWS Console.
  2. Run `sam delete --stack-name fogroute-dev`.
  3. Delete the Amplify app from the Amplify Console.
