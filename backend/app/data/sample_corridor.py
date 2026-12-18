"""Preconfigured NH19 (Delhi-Agra-Kanpur) corridor, sample trips, and demo scenarios.

All coordinates are real reference coordinates along the NH19 / Delhi-Agra-Kanpur
freight corridor for prototype visualization. Trips and demo forecasts are
explicitly marked ``is_simulated=True``.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from app.models import (
    Coordinate,
    FogSeverity,
    ForecastSnapshot,
    HighwaySegment,
    LogisticsHub,
    Trip,
    TripStatus,
)

IST = timezone(timedelta(hours=5, minutes=30))

SCENARIOS = {
    "SCENARIO_A_NORMAL": {
        "id": "SCENARIO_A_NORMAL",
        "name": "Scenario A: Normal Corridor Conditions",
        "short_label": "Normal Conditions",
        "description": "Clear winter daytime/evening visibility across NH19. Low-risk trips cleared for scheduled departure.",
    },
    "SCENARIO_B_SEVERE_FOG": {
        "id": "SCENARIO_B_SEVERE_FOG",
        "name": "Scenario B: Severe NH19 Winter Fog",
        "short_label": "Severe Fog",
        "description": "Dense radiation fog (35m-140m visibility) on Mathura-Agra and Agra-Shikohabad stretches during 01:00-08:30 IST.",
    },
    "SCENARIO_C_DEADLINE_CONFLICT": {
        "id": "SCENARIO_C_DEADLINE_CONFLICT",
        "name": "Scenario C: Delivery Deadline Conflict",
        "short_label": "Deadline Conflict",
        "description": "Severe fog coincides with tight SLA delivery deadlines, exposing safety vs. on-time trade-offs.",
    },
    "SCENARIO_D_STALE_FORECAST": {
        "id": "SCENARIO_D_STALE_FORECAST",
        "name": "Scenario D: Stale Forecast Warning",
        "short_label": "Stale Data",
        "description": "Forecast feed has not refreshed in 5+ hours. FogRoute blocks confident clearance and mandates manual safety review.",
    },
}


def get_corridor_hubs() -> list[LogisticsHub]:
    return [
        LogisticsHub(
            hub_id="DEL-HUB",
            name="Delhi NCR Freight Terminal (Badarpur)",
            city="New Delhi",
            code="DEL",
            lat=28.5045,
            lng=77.2915,
        ),
        LogisticsHub(
            hub_id="FBD-HUB",
            name="Faridabad-Palwal Logistics Park",
            city="Palwal",
            code="FBD",
            lat=28.1487,
            lng=77.3320,
        ),
        LogisticsHub(
            hub_id="MTR-HUB",
            name="Mathura Freight & Refinery Yard",
            city="Mathura",
            code="MTR",
            lat=27.4924,
            lng=77.6737,
        ),
        LogisticsHub(
            hub_id="AGR-HUB",
            name="Agra Transport Nagar Hub",
            city="Agra",
            code="AGR",
            lat=27.1767,
            lng=78.0081,
        ),
        LogisticsHub(
            hub_id="KNP-HUB",
            name="Kanpur Panki Logistics Terminal",
            city="Kanpur",
            code="KNP",
            lat=26.4499,
            lng=80.2319,
        ),
    ]


def get_highway_segments() -> list[HighwaySegment]:
    return [
        HighwaySegment(
            segment_id="SEG-01",
            name="NH19 Delhi NCR - Palwal Bypass",
            corridor_id="NH19-DEL-KNP",
            from_hub="DEL-HUB",
            to_hub="FBD-HUB",
            approximate_length_km=45.0,
            typical_travel_minutes=55,
            coordinates=[
                Coordinate(lat=28.5045, lng=77.2915),
                Coordinate(lat=28.4089, lng=77.3178),
                Coordinate(lat=28.2740, lng=77.3195),
                Coordinate(lat=28.1487, lng=77.3320),
            ],
        ),
        HighwaySegment(
            segment_id="SEG-02",
            name="NH19 Palwal - Mathura Industrial Stretch",
            corridor_id="NH19-DEL-KNP",
            from_hub="FBD-HUB",
            to_hub="MTR-HUB",
            approximate_length_km=85.0,
            typical_travel_minutes=95,
            coordinates=[
                Coordinate(lat=28.1487, lng=77.3320),
                Coordinate(lat=27.8920, lng=77.4510),
                Coordinate(lat=27.6750, lng=77.5612),
                Coordinate(lat=27.4924, lng=77.6737),
            ],
        ),
        HighwaySegment(
            segment_id="SEG-03",
            name="NH19 Mathura - Agra Yamuna Floodplain",
            corridor_id="NH19-DEL-KNP",
            from_hub="MTR-HUB",
            to_hub="AGR-HUB",
            approximate_length_km=58.0,
            typical_travel_minutes=70,
            coordinates=[
                Coordinate(lat=27.4924, lng=77.6737),
                Coordinate(lat=27.3810, lng=77.7810),
                Coordinate(lat=27.2790, lng=77.8950),
                Coordinate(lat=27.1767, lng=78.0081),
            ],
        ),
        HighwaySegment(
            segment_id="SEG-04",
            name="NH19 Agra - Firozabad - Shikohabad",
            corridor_id="NH19-DEL-KNP",
            from_hub="AGR-HUB",
            to_hub="SKB-WP",
            approximate_length_km=65.0,
            typical_travel_minutes=75,
            coordinates=[
                Coordinate(lat=27.1767, lng=78.0081),
                Coordinate(lat=27.1591, lng=78.3957),
                Coordinate(lat=27.1086, lng=78.5966),
            ],
        ),
        HighwaySegment(
            segment_id="SEG-05",
            name="NH19 Shikohabad - Etawah Highway",
            corridor_id="NH19-DEL-KNP",
            from_hub="SKB-WP",
            to_hub="ETW-WP",
            approximate_length_km=62.0,
            typical_travel_minutes=70,
            coordinates=[
                Coordinate(lat=27.1086, lng=78.5966),
                Coordinate(lat=26.9410, lng=78.8120),
                Coordinate(lat=26.7855, lng=79.0215),
            ],
        ),
        HighwaySegment(
            segment_id="SEG-06",
            name="NH19 Etawah - Kanpur Panki Approach",
            corridor_id="NH19-DEL-KNP",
            from_hub="ETW-WP",
            to_hub="KNP-HUB",
            approximate_length_km=155.0,
            typical_travel_minutes=165,
            coordinates=[
                Coordinate(lat=26.7855, lng=79.0215),
                Coordinate(lat=26.6450, lng=79.4850),
                Coordinate(lat=26.5350, lng=79.8820),
                Coordinate(lat=26.4499, lng=80.2319),
            ],
        ),
        HighwaySegment(
            segment_id="ALT-YEW-01",
            name="Yamuna Expressway Parallel Link (Jewar - Agra)",
            corridor_id="NH19-DEL-KNP",
            from_hub="DEL-HUB",
            to_hub="AGR-HUB",
            approximate_length_km=195.0,
            typical_travel_minutes=185,
            is_alternative=True,
            alternative_for_segment_ids=["SEG-02", "SEG-03"],
            geometry_note="Preconfigured parallel alternative geometry for Delhi-Agra corridor only",
            coordinates=[
                Coordinate(lat=28.5045, lng=77.2915),
                Coordinate(lat=28.2210, lng=77.5620),
                Coordinate(lat=27.7520, lng=77.7750),
                Coordinate(lat=27.1767, lng=78.0081),
            ],
        ),
    ]


def _day_anchor(now: datetime | None = None) -> datetime:
    """Return 00:00 IST for the active reference date so demo windows stay relevant."""
    ref = (now or datetime.now(IST)).astimezone(IST)
    return ref.replace(hour=0, minute=0, second=0, microsecond=0)


def build_sample_trips(now: datetime | None = None) -> list[Trip]:
    """Generate 20 realistic simulated NH19 truck journeys across departure windows."""
    day = _day_anchor(now)

    def at(hour: int, minute: int = 0, day_offset: int = 0) -> datetime:
        return day + timedelta(days=day_offset, hours=hour, minutes=minute)

    specs = [
        # (id, truck, cargo, origin, dest, segments, dep_h, dep_m, dur_min, dl_h, dl_m, dl_day)
        ("FR-101", "HR-55-AT-4102", "E-Commerce Parcels", "DEL-HUB", "AGR-HUB", ["SEG-01", "SEG-02", "SEG-03"], 11, 30, 220, 17, 30, 0),
        ("FR-102", "DL-1G-B-8821", "Medical Cold-Chain", "DEL-HUB", "KNP-HUB", ["SEG-01", "SEG-02", "SEG-03", "SEG-04", "SEG-05", "SEG-06"], 1, 30, 530, 13, 30, 0),
        ("FR-103", "UP-78-DN-3094", "Automotive Spares", "FBD-HUB", "AGR-HUB", ["SEG-02", "SEG-03"], 2, 0, 165, 6, 30, 0),
        ("FR-104", "UP-80-CT-7712", "Consumer Electronics", "MTR-HUB", "KNP-HUB", ["SEG-03", "SEG-04", "SEG-05", "SEG-06"], 3, 15, 380, 12, 30, 0),
        ("FR-105", "DL-1L-AA-5520", "Packaged FMCG", "DEL-HUB", "AGR-HUB", ["SEG-01", "SEG-02", "SEG-03"], 10, 30, 220, 16, 0, 0),
        ("FR-106", "HR-38-V-9104", "Industrial Valves", "FBD-HUB", "KNP-HUB", ["SEG-02", "SEG-03", "SEG-04", "SEG-05", "SEG-06"], 4, 0, 475, 14, 0, 0),
        ("FR-107", "UP-75-BN-1289", "Textiles & Yarn", "AGR-HUB", "KNP-HUB", ["SEG-04", "SEG-05", "SEG-06"], 2, 30, 310, 9, 30, 0),
        ("FR-108", "DL-1G-C-6433", "Perishable Dairy", "DEL-HUB", "AGR-HUB", ["SEG-01", "SEG-02", "SEG-03"], 2, 45, 220, 7, 15, 0),
        ("FR-109", "UP-85-AK-2041", "Refinery Lubricants", "MTR-HUB", "AGR-HUB", ["SEG-03"], 5, 0, 70, 9, 0, 0),
        ("FR-110", "HR-55-BT-7390", "Retail Apparel", "DEL-HUB", "MTR-HUB", ["SEG-01", "SEG-02"], 13, 0, 150, 17, 30, 0),
        ("FR-111", "UP-78-FP-4418", "Pharmaceuticals", "AGR-HUB", "KNP-HUB", ["SEG-04", "SEG-05", "SEG-06"], 4, 30, 310, 10, 30, 0),
        ("FR-112", "DL-1L-Z-1187", "Steel Fasteners", "FBD-HUB", "MTR-HUB", ["SEG-02"], 6, 30, 95, 10, 30, 0),
        ("FR-113", "UP-80-BT-9902", "Leather Goods", "AGR-HUB", "KNP-HUB", ["SEG-04", "SEG-05", "SEG-06"], 12, 0, 310, 19, 0, 0),
        ("FR-114", "HR-38-W-3315", "Solar Inverter Units", "DEL-HUB", "KNP-HUB", ["SEG-01", "SEG-02", "SEG-03", "SEG-04", "SEG-05", "SEG-06"], 23, 30, 530, 11, 30, 1),
        ("FR-115", "UP-78-CR-8105", "Paper & Packaging", "MTR-HUB", "KNP-HUB", ["SEG-03", "SEG-04", "SEG-05", "SEG-06"], 9, 30, 380, 18, 0, 0),
        ("FR-116", "DL-1G-D-4709", "Express Courier", "DEL-HUB", "FBD-HUB", ["SEG-01"], 7, 15, 55, 10, 0, 0),
        ("FR-117", "UP-85-BM-6122", "Agricultural Seed", "MTR-HUB", "AGR-HUB", ["SEG-03"], 14, 30, 70, 17, 30, 0),
        ("FR-118", "HR-55-AK-5088", "Hardware & Tools", "FBD-HUB", "AGR-HUB", ["SEG-02", "SEG-03"], 1, 0, 165, 8, 0, 0),
        ("FR-119", "UP-75-CP-2765", "Footwear Cartons", "AGR-HUB", "KNP-HUB", ["SEG-04", "SEG-05", "SEG-06"], 7, 0, 310, 14, 30, 0),
        ("FR-120", "DL-1L-BB-9034", "Dry Groceries", "DEL-HUB", "KNP-HUB", ["SEG-01", "SEG-02", "SEG-03", "SEG-04", "SEG-05", "SEG-06"], 11, 0, 530, 22, 0, 0),
    ]

    trips: list[Trip] = []
    for trip_id, truck_id, cargo, origin, dest, segs, dh, dm, dur, dlh, dlm, dld in specs:
        trips.append(
            Trip(
                trip_id=trip_id,
                truck_id=truck_id,
                cargo_type=cargo,
                origin=origin,
                destination=dest,
                segment_ids=segs,
                planned_departure=at(dh, dm, 0),
                estimated_duration_minutes=dur,
                delivery_deadline=at(dlh, dlm, dld),
                status=TripStatus.PLANNED,
                is_simulated=True,
                version=1,
            )
        )
    return trips


def build_scenario_forecasts(scenario_id: str, now: datetime | None = None) -> list[ForecastSnapshot]:
    """Build deterministic simulated forecast windows for the chosen demo scenario."""
    ref_now = (now or datetime.now(IST)).astimezone(IST)
    day = _day_anchor(ref_now)

    def win(h1: int, m1: int, h2: int, m2: int, d1: int = 0, d2: int = 0) -> tuple[datetime, datetime]:
        return (
            day + timedelta(days=d1, hours=h1, minutes=m1),
            day + timedelta(days=d2, hours=h2, minutes=m2),
        )

    retrieved = ref_now - timedelta(minutes=16)
    source = f"Simulated NH19 Winter Fog Dataset ({scenario_id})"

    if scenario_id == "SCENARIO_D_STALE_FORECAST":
        retrieved = ref_now - timedelta(minutes=340)  # > 5.5 hours old -> stale!
        source = "Simulated NH19 Feed (Stale Snapshot - Delayed Update)"

    # Early morning fog window: 00:00-08:30, Morning clearing: 08:30-12:00, Day/Evening: 12:00-22:00, Night: 22:00-06:00+1
    if scenario_id == "SCENARIO_A_NORMAL":
        windows = {
            "SEG-01": [(0, 0, 8, 30, 0, 0, 950, FogSeverity.SHALLOW), (8, 30, 22, 0, 0, 0, 3500, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 1400, FogSeverity.NONE)],
            "SEG-02": [(0, 0, 8, 30, 0, 0, 800, FogSeverity.SHALLOW), (8, 30, 22, 0, 0, 0, 3200, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 1100, FogSeverity.NONE)],
            "SEG-03": [(0, 0, 8, 30, 0, 0, 650, FogSeverity.SHALLOW), (8, 30, 22, 0, 0, 0, 2800, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 900, FogSeverity.SHALLOW)],
            "SEG-04": [(0, 0, 8, 30, 0, 0, 850, FogSeverity.SHALLOW), (8, 30, 22, 0, 0, 0, 3100, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 1200, FogSeverity.NONE)],
            "SEG-05": [(0, 0, 8, 30, 0, 0, 900, FogSeverity.SHALLOW), (8, 30, 22, 0, 0, 0, 3400, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 1500, FogSeverity.NONE)],
            "SEG-06": [(0, 0, 8, 30, 0, 0, 1100, FogSeverity.NONE), (8, 30, 22, 0, 0, 0, 4000, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 1600, FogSeverity.NONE)],
            "ALT-YEW-01": [(0, 0, 8, 30, 0, 0, 1200, FogSeverity.NONE), (8, 30, 22, 0, 0, 0, 4200, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 1500, FogSeverity.NONE)],
        }
    elif scenario_id == "SCENARIO_C_DEADLINE_CONFLICT":
        windows = {
            "SEG-01": [(0, 0, 8, 30, 0, 0, 280, FogSeverity.MODERATE), (8, 30, 22, 0, 0, 0, 2400, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 320, FogSeverity.MODERATE)],
            "SEG-02": [(0, 0, 8, 30, 0, 0, 130, FogSeverity.DENSE), (8, 30, 22, 0, 0, 0, 2200, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 180, FogSeverity.DENSE)],
            "SEG-03": [(0, 0, 9, 0, 0, 0, 40, FogSeverity.VERY_DENSE), (9, 0, 22, 0, 0, 0, 1900, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 60, FogSeverity.DENSE)],
            "SEG-04": [(0, 0, 8, 30, 0, 0, 90, FogSeverity.DENSE), (8, 30, 22, 0, 0, 0, 2100, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 110, FogSeverity.DENSE)],
            "SEG-05": [(0, 0, 8, 0, 0, 0, 260, FogSeverity.MODERATE), (8, 0, 22, 0, 0, 0, 2500, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 290, FogSeverity.MODERATE)],
            "SEG-06": [(0, 0, 8, 0, 0, 0, 420, FogSeverity.MODERATE), (8, 0, 22, 0, 0, 0, 2700, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 450, FogSeverity.MODERATE)],
            # In Scenario C, Yamuna Expressway also has dense fog so no easy detour exists!
            "ALT-YEW-01": [(0, 0, 8, 30, 0, 0, 140, FogSeverity.DENSE), (8, 30, 22, 0, 0, 0, 2300, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 160, FogSeverity.DENSE)],
        }
    else:
        # Default: SCENARIO_B_SEVERE_FOG (and SCENARIO_D_STALE_FORECAST uses same weather values with stale timestamp)
        windows = {
            "SEG-01": [(0, 0, 8, 0, 0, 0, 380, FogSeverity.MODERATE), (8, 0, 22, 0, 0, 0, 2600, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 410, FogSeverity.MODERATE)],
            "SEG-02": [(0, 0, 8, 30, 0, 0, 160, FogSeverity.DENSE), (8, 30, 22, 0, 0, 0, 2200, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 190, FogSeverity.DENSE)],
            "SEG-03": [(0, 0, 8, 30, 0, 0, 35, FogSeverity.VERY_DENSE), (8, 30, 22, 0, 0, 0, 1800, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 45, FogSeverity.VERY_DENSE)],
            "SEG-04": [(0, 0, 8, 30, 0, 0, 110, FogSeverity.DENSE), (8, 30, 22, 0, 0, 0, 2100, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 130, FogSeverity.DENSE)],
            "SEG-05": [(0, 0, 8, 0, 0, 0, 340, FogSeverity.MODERATE), (8, 0, 22, 0, 0, 0, 2500, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 360, FogSeverity.MODERATE)],
            "SEG-06": [(0, 0, 8, 0, 0, 0, 620, FogSeverity.SHALLOW), (8, 0, 22, 0, 0, 0, 3000, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 680, FogSeverity.SHALLOW)],
            # Alternative Yamuna Expressway link is clearer in Scenario B (~820m visibility) so Delhi-Agra trips have a verified alternative option!
            "ALT-YEW-01": [(0, 0, 8, 30, 0, 0, 820, FogSeverity.SHALLOW), (8, 30, 22, 0, 0, 0, 3100, FogSeverity.NONE), (22, 0, 8, 0, 0, 1, 850, FogSeverity.SHALLOW)],
        }

    forecasts: list[ForecastSnapshot] = []
    idx = 1
    for seg_id, seg_windows in windows.items():
        for h1, m1, h2, m2, d1, d2, vis, sev in seg_windows:
            f_start, f_end = win(h1, m1, h2, m2, d1, d2)
            advisory = (
                "Very dense fog warning: visibility under 50m."
                if sev == FogSeverity.VERY_DENSE
                else "Dense fog warning: hazardous highway visibility."
                if sev == FogSeverity.DENSE
                else "Moderate fog patch advisory."
                if sev == FogSeverity.MODERATE
                else "Light mist / shallow fog."
                if sev == FogSeverity.SHALLOW
                else "Clear visibility along highway stretch."
            )
            forecasts.append(
                ForecastSnapshot(
                    forecast_id=f"FC-{scenario_id[:10]}-{idx:03d}",
                    segment_id=seg_id,
                    visibility_m=vis,
                    fog_severity=sev,
                    forecast_start=f_start,
                    forecast_end=f_end,
                    source=source,
                    retrieved_at=retrieved,
                    is_simulated=True,
                    temperature_c=7.5 if sev in (FogSeverity.VERY_DENSE, FogSeverity.DENSE) else 15.0,
                    humidity_pct=96 if sev in (FogSeverity.VERY_DENSE, FogSeverity.DENSE) else 72,
                    advisory_text=advisory,
                )
            )
            idx += 1

    return forecasts
