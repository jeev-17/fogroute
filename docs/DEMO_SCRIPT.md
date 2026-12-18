# FogRoute 3-Minute Hackathon Demo Script

**Target Duration:** 2 minutes 45 seconds (under the 3-minute limit)  
**Pre-flight Check:** Backend running on `http://localhost:8000` (or deployed AWS API Gateway URL) and Frontend open on `http://localhost:3000` (or Amplify URL) in **Scenario B: Severe NH19 Winter Fog**.

---

### [0:00 – 0:30] The Problem & Differentiation
- **Say:** "Every winter across North India's NH19 Delhi–Agra–Kanpur freight corridor, dense radiation fog drops highway visibility below 50 meters. A generic weather app only says *'fog warning in Mathura'*—it doesn't tell a logistics dispatcher *which trucks* are exposed, *when* visibility improves, or *what delivery deadline* breaks if they wait."
- **Show:** Overview page (`/`). Point to the **SIMULATED DATA** badge (honest prototype labeling), the 4 KPI cards (20 planned trips, Critical/High risk trips, trips requiring decisions), and the Risk Distribution bar chart.

### [0:30 – 1:10] Corridor Map & Segment Exposure
- **Say:** "FogRoute connects highway forecast windows directly to planned truck schedules."
- **Action:** Click **Live Corridor Map** (`/map`).
  - Click **SEG-03 (Mathura – Agra Yamuna Floodplain)** (highlighted red, 35m visibility).
  - Show the affected journeys list in the right panel.
  - Select trip **FR-102** in the *Highlight Trip Route* dropdown to highlight the full Delhi-to-Kanpur path.

### [1:10 – 2:00] Explainable Risk & Real Dispatch Decision Workflow
- **Action:** Click **Inspect & Decide** on **FR-102** (or **FR-107** on the Agra–Kanpur stretch) to open the slide-over Trip Inspector.
- **Say:** "Here is why FR-107 is flagged HIGH risk: our deterministic risk engine scores 4 transparent factors—visibility severity, exposure duration, night-fog timing, and SLA buffer. Notice the safety guardrail: for Agra–Kanpur, FogRoute explicitly states alternative-route assessment is unavailable because no verified alternate geometry with fresh forecast coverage exists."
- **Action:** Scroll to **Record Dispatch Decision**:
  1. Choose **Accept Recommendation (`DELAY AND REASSESS`)** or **Set Custom Revised Departure** (e.g., `09:00 IST`).
  2. Enter note: `"Hold at Agra hub until 09:00 IST visibility recovery."`
  3. Click **Save Dispatch Decision** -> Confirm dialog -> Toast confirms trip status updated to `DELAYED` and risk score recalculated!
- **Action:** Briefly click **Activity Log** (`/activity`) to show the persisted audit entry.

### [2:00 – 2:30] Handling Edge Cases: SLA Conflicts & Stale Forecasts
- **Action:** Use the header **Demo Scenario** dropdown:
  - Switch to **Scenario C: Delivery Deadline Conflict** -> click **Dispatch Actions** (`/recommendations`) to show how FogRoute quantifies `AT_RISK` / `MISSED` SLA consequences of delaying for safety.
  - Switch to **Scenario D: Stale Forecast Warning** -> point to the red top alert banner: *"STALE FORECAST WARNING... automated dispatch clearance is suspended; manual safety review required."*

### [2:30 – 2:50] AWS Architecture & Wrap-Up
- **Action:** Click **Settings & Data** (`/settings`) briefly to show configurable thresholds, JSON forecast import adapter, and AWS DynamoDB/S3 mode readiness.
- **Say:** "FogRoute runs serverlessly on AWS Amplify, API Gateway, Python Lambda, DynamoDB with optimistic locking, S3 snapshot archiving, and EventBridge. It turns raw winter fog warnings into safe, explainable dispatch decisions. Thank you!"
