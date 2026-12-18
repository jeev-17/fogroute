"""Transparent delivery-delay impact calculator."""

from __future__ import annotations

from datetime import datetime, timedelta
from app.models import DeadlineStatus, DelayImpact, Trip


def calculate_delay_impact(
    trip: Trip,
    recommended_departure: datetime | None = None,
    route_duration_override_minutes: int | None = None,
) -> DelayImpact:
    """Calculate transparent arrival and SLA deadline impact for a dispatch option."""
    original_dep = trip.planned_departure
    effective_dep = recommended_departure or trip.revised_departure or trip.planned_departure
    duration_min = route_duration_override_minutes or trip.estimated_duration_minutes

    original_arrival = original_dep + timedelta(minutes=trip.estimated_duration_minutes)
    projected_arrival = effective_dep + timedelta(minutes=duration_min)
    additional_delay = max(0, int((projected_arrival - original_arrival).total_seconds() // 60))
    slack_minutes = int((trip.delivery_deadline - projected_arrival).total_seconds() // 60)

    if slack_minutes < 0:
        deadline_status = DeadlineStatus.MISSED
        explanation = (
            f"Projected arrival is {abs(slack_minutes)} min past the delivery deadline "
            f"(+{additional_delay} min vs. original plan)."
        )
    elif slack_minutes <= 60:
        deadline_status = DeadlineStatus.AT_RISK
        explanation = (
            f"Only {slack_minutes} min of SLA buffer remains before deadline "
            f"(+{additional_delay} min vs. original plan)."
        )
    elif slack_minutes <= 120:
        deadline_status = DeadlineStatus.TIGHT
        explanation = (
            f"Delivery remains feasible with {slack_minutes} min buffer "
            f"(+{additional_delay} min vs. original plan)."
        )
    else:
        deadline_status = DeadlineStatus.ON_TIME
        explanation = (
            f"Projected arrival keeps {slack_minutes} min buffer ahead of deadline "
            f"(+{additional_delay} min vs. original plan)."
        )

    return DelayImpact(
        original_departure=original_dep,
        recommended_departure=recommended_departure,
        estimated_additional_delay_minutes=additional_delay,
        original_expected_arrival=original_arrival,
        projected_arrival=projected_arrival,
        delivery_deadline=trip.delivery_deadline,
        deadline_status=deadline_status,
        slack_minutes=slack_minutes,
        is_simulated_eta=trip.is_simulated,
        explanation=explanation,
    )
