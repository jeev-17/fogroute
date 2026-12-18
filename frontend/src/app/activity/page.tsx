"use client";

import React from "react";
import { Activity, Clock } from "lucide-react";
import { useFogRoute } from "@/context/FogRouteContext";
import { formatISTDateTime } from "@/lib/format";
import {
  Card,
  EmptyState,
  LoadingState,
  RecommendationBadge,
  StatusBadge,
} from "@/components/ui/Primitives";

export default function ActivityLogPage() {
  const { decisions, loading, setSelectedTripId } = useFogRoute();

  if (loading && decisions.length === 0) {
    return <LoadingState label="Loading dispatcher decision audit log..." />;
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Dispatch Activity Log
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Chronological audit trail of dispatcher reviews, schedule overrides, and operational notes.
        </p>
      </div>

      {decisions.length === 0 ? (
        <EmptyState
          title="No dispatch decisions recorded yet"
          description="Open any trip in Trip Management or Dispatch Actions and save a recommendation decision to populate the audit log."
        />
      ) : (
        <Card className="overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-4">
            <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
              <Activity className="h-4 w-4 text-sky-600" />
              Recorded Decisions ({decisions.length})
            </h2>
          </div>
          <div className="divide-y divide-slate-100">
            {decisions.map((dec) => (
              <div
                key={dec.decision_id}
                className="flex flex-col gap-3 p-5 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setSelectedTripId(dec.trip_id)}
                      className="font-mono text-sm font-bold text-sky-700 hover:underline"
                    >
                      {dec.trip_id}
                    </button>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-800">
                      {dec.dispatcher_action}
                    </span>
                    <StatusBadge status={dec.resulting_status} />
                    <RecommendationBadge action={dec.original_recommendation} />
                  </div>
                  <p className="text-xs text-slate-600">
                    Dispatcher: <strong>{dec.dispatcher_name}</strong>
                    {dec.revised_departure
                      ? ` • Revised departure: ${formatISTDateTime(dec.revised_departure)}`
                      : ""}
                  </p>
                  {dec.notes ? (
                    <p className="text-xs italic text-slate-700">“{dec.notes}”</p>
                  ) : null}
                </div>

                <div className="flex items-center gap-1.5 text-xs text-slate-500">
                  <Clock className="h-3.5 w-3.5" />
                  <span>{formatISTDateTime(dec.created_at)}</span>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
