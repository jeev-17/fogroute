"use client";

import React, { useMemo, useState } from "react";
import { Check, Clock, Compass, Route, SlidersHorizontal } from "lucide-react";
import { useFogRoute } from "@/context/FogRouteContext";
import { formatISTTime } from "@/lib/format";
import {
  Card,
  ConfirmDialog,
  DataQualityBadge,
  DeadlineBadge,
  EmptyState,
  LoadingState,
  RecommendationBadge,
  RiskBadge,
  StatusBadge,
} from "@/components/ui/Primitives";
import type { TripWithAssessment } from "@/lib/types";

export default function RecommendationsPage() {
  const { trips, loading, setSelectedTripId, submitDecision, pushToast } = useFogRoute();
  const [filterAction, setFilterAction] = useState<string>("ACTIONABLE");
  const [confirmItem, setConfirmItem] = useState<TripWithAssessment | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const visibleTrips = useMemo(() => {
    const sorted = [...trips].sort(
      (a, b) => b.assessment.risk_score - a.assessment.risk_score
    );
    if (filterAction === "ACTIONABLE") {
      return sorted.filter(
        (t) => t.assessment.recommendation !== "DEPART AS SCHEDULED"
      );
    }
    if (filterAction) {
      return sorted.filter((t) => t.assessment.recommendation === filterAction);
    }
    return sorted;
  }, [trips, filterAction]);

  const handleQuickAccept = async (item: TripWithAssessment) => {
    setConfirmItem(null);
    setBusyId(item.trip.trip_id);
    try {
      await submitDecision(item.trip.trip_id, {
        dispatcher_action: "ACCEPT",
        revised_departure: item.assessment.delay_impact.recommended_departure || null,
        notes: `Accepted recommendation: ${item.assessment.recommendation}`,
        dispatcher_name: "On-Duty Dispatcher",
        expected_version: item.trip.version,
      });
    } catch (err) {
      pushToast({
        variant: "error",
        title: "Action failed",
        description: err instanceof Error ? err.message : "Could not save decision",
      });
    } finally {
      setBusyId(null);
    }
  };

  if (loading && trips.length === 0) {
    return <LoadingState label="Generating dispatch recommendations..." />;
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Smart Dispatch Recommendations
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Actionable safety recommendations with simulated ETA & SLA deadline consequences.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <label htmlFor="rec-filter" className="text-xs font-medium text-slate-600">
            View:
          </label>
          <select
            id="rec-filter"
            value={filterAction}
            onChange={(e) => setFilterAction(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800"
          >
            <option value="ACTIONABLE">Requiring Action / Flagged</option>
            <option value="">All Journeys</option>
            <option value="DELAY AND REASSESS">Delay & Reassess</option>
            <option value="CONSIDER ALTERNATIVE ROUTE">Consider Alternative Route</option>
            <option value="MANUAL SAFETY REVIEW REQUIRED">Manual Safety Review</option>
            <option value="DEPART AS SCHEDULED">Depart as Scheduled</option>
          </select>
        </div>
      </div>

      {visibleTrips.length === 0 ? (
        <EmptyState
          title="No recommendations in this filter"
          description="Switch the view filter to All Journeys or try another demo scenario from the header."
        />
      ) : (
        <div className="space-y-4">
          {visibleTrips.map((item) => {
            const { trip, assessment } = item;
            const { delay_impact } = assessment;
            return (
              <Card key={trip.trip_id} className="p-5">
                <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                  <div className="min-w-0 flex-1 space-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-base font-bold text-slate-900">
                        {trip.trip_id}
                      </span>
                      <RiskBadge level={assessment.risk_level} />
                      <StatusBadge status={trip.status} />
                      <RecommendationBadge action={assessment.recommendation} />
                      <DataQualityBadge quality={assessment.data_quality} />
                    </div>

                    <p className="text-xs text-slate-500">
                      {trip.origin} → {trip.destination} • Truck {trip.truck_id} •{" "}
                      {trip.cargo_type}
                    </p>

                    <p className="text-sm text-slate-800">{assessment.recommendation_reason}</p>

                    <p className="flex items-center gap-1.5 text-xs text-slate-500">
                      <Route className="h-3.5 w-3.5 shrink-0" />
                      {assessment.alternative_route_note}
                    </p>
                  </div>

                  {/* Delay Impact Mini-Panel */}
                  <div className="w-full shrink-0 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs lg:w-80">
                    <div className="flex items-center justify-between font-semibold text-slate-800">
                      <span className="flex items-center gap-1">
                        <Clock className="h-3.5 w-3.5" /> Delivery Impact (Simulated)
                      </span>
                      <DeadlineBadge status={delay_impact.deadline_status} />
                    </div>
                    <div className="mt-2.5 grid grid-cols-2 gap-y-1.5 text-slate-600">
                      <span>Original Dep:</span>
                      <span className="text-right font-semibold text-slate-900">
                        {formatISTTime(delay_impact.original_departure)}
                      </span>
                      <span>Recommended Dep:</span>
                      <span className="text-right font-semibold text-sky-700">
                        {formatISTTime(delay_impact.recommended_departure)}
                      </span>
                      <span>Addl. Delay:</span>
                      <span className="text-right font-semibold text-slate-900">
                        +{delay_impact.estimated_additional_delay_minutes} min
                      </span>
                      <span>Delivery Deadline:</span>
                      <span className="text-right font-semibold text-slate-900">
                        {formatISTTime(delay_impact.delivery_deadline)}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-end gap-2 border-t border-slate-100 pt-3">
                  <button
                    type="button"
                    onClick={() => setSelectedTripId(trip.trip_id)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-50"
                  >
                    <SlidersHorizontal className="h-3.5 w-3.5" />
                    Modify / Reject / Notes
                  </button>
                  <button
                    type="button"
                    disabled={busyId === trip.trip_id}
                    onClick={() => setConfirmItem(item)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
                  >
                    <Check className="h-3.5 w-3.5" />
                    Accept Recommendation
                  </button>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(confirmItem)}
        title={`Accept Recommendation for ${confirmItem?.trip.trip_id ?? ""}`}
        message={
          confirmItem
            ? `Accept "${confirmItem.assessment.recommendation}" for ${confirmItem.trip.trip_id}? This updates the trip status and logs an audit entry.`
            : ""
        }
        confirmLabel="Accept & Save"
        onConfirm={() => {
          if (confirmItem) void handleQuickAccept(confirmItem);
        }}
        onCancel={() => setConfirmItem(null)}
      />
    </div>
  );
}
