"use client";

import React from "react";
import { Info, ShieldAlert } from "lucide-react";
import { useFogRoute } from "@/context/FogRouteContext";
import { formatVisibility } from "@/lib/format";
import {
  Card,
  DataQualityBadge,
  LoadingState,
  RiskBadge,
} from "@/components/ui/Primitives";

export default function RiskAnalysisPage() {
  const { trips, loading, setSelectedTripId } = useFogRoute();

  if (loading && trips.length === 0) {
    return <LoadingState label="Computing deterministic risk breakdowns..." />;
  }

  const sorted = [...trips].sort(
    (a, b) => b.assessment.risk_score - a.assessment.risk_score
  );

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Explainable Fog Risk Analysis
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Transparent 0–100 scoring across visibility severity (45 pts), exposure duration (25 pts),
          night-fog vulnerability (15 pts), and SLA deadline tightness (15 pts).
        </p>
      </div>

      <Card className="border-sky-200 bg-sky-50/70 p-4 text-xs text-sky-950">
        <p className="flex items-center gap-1.5 font-semibold">
          <Info className="h-4 w-4 text-sky-700" />
          Methodology & Limitations
        </p>
        <p className="mt-1 leading-relaxed text-sky-900">
          FogRoute scores are deterministic operational risk indicators derived from configured
          visibility thresholds and schedule overlap. They do not represent statistically validated
          accident probabilities and serve strictly as dispatcher decision support.
        </p>
      </Card>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {sorted.map(({ trip, assessment }) => (
          <Card key={trip.trip_id} className="p-5">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-base font-bold text-slate-900">
                    {trip.trip_id}
                  </span>
                  <RiskBadge level={assessment.risk_level} />
                  <DataQualityBadge quality={assessment.data_quality} />
                </div>
                <p className="mt-0.5 text-xs text-slate-500">
                  {trip.origin} → {trip.destination} • {trip.truck_id}
                </p>
              </div>
              <div className="text-right">
                <span className="font-mono text-2xl font-bold text-slate-900">
                  {assessment.risk_score}
                </span>
                <span className="text-xs text-slate-500">/100</span>
              </div>
            </div>

            <div className="mt-4 space-y-2">
              {assessment.score_breakdown.map((factor) => {
                const pct = Math.round((factor.points / factor.max_points) * 100);
                return (
                  <div key={factor.factor}>
                    <div className="flex justify-between text-xs">
                      <span className="font-medium text-slate-700">{factor.factor}</span>
                      <span className="font-mono text-slate-600">
                        {factor.points}/{factor.max_points}
                      </span>
                    </div>
                    <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className="h-full rounded-full bg-slate-800"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="mt-4 border-t border-slate-100 pt-3">
              <p className="flex items-center gap-1 text-xs font-semibold text-slate-800">
                <ShieldAlert className="h-3.5 w-3.5 text-amber-600" />
                Affected Segments & Reasons
              </p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {assessment.affected_segments.map((seg) => (
                  <span
                    key={seg.segment_id}
                    className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-[11px] font-medium text-slate-700"
                  >
                    {seg.segment_id}: {formatVisibility(seg.visibility_m)}
                  </span>
                ))}
              </div>
              <ul className="mt-2 space-y-1 text-xs text-slate-600">
                {assessment.reasons.slice(0, 2).map((r, i) => (
                  <li key={i}>• {r}</li>
                ))}
              </ul>
            </div>

            <div className="mt-4 flex justify-end">
              <button
                type="button"
                onClick={() => setSelectedTripId(trip.trip_id)}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-900 hover:text-white"
              >
                Open Decision Panel
              </button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
