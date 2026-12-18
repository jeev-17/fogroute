"use client";

import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  Clock,
  Route,
  ShieldAlert,
  Truck,
  X,
} from "lucide-react";
import { useFogRoute } from "@/context/FogRouteContext";
import {
  formatDuration,
  formatISTDateTime,
  formatISTTime,
  formatVisibility,
  toISTInputValue,
} from "@/lib/format";
import type { DispatcherAction } from "@/lib/types";
import {
  ConfirmDialog,
  DataQualityBadge,
  DeadlineBadge,
  RecommendationBadge,
  RiskBadge,
  StatusBadge,
} from "@/components/ui/Primitives";

export function TripDetailDrawer() {
  const {
    selectedTripId,
    setSelectedTripId,
    trips,
    decisions,
    submitDecision,
    pushToast,
  } = useFogRoute();

  const item = trips.find((t) => t.trip.trip_id === selectedTripId) || null;
  const tripDecisions = decisions.filter((d) => d.trip_id === selectedTripId);

  const [action, setAction] = useState<DispatcherAction>("ACCEPT");
  const [revisedDepInput, setRevisedDepInput] = useState("");
  const [notes, setNotes] = useState("");
  const [dispatcherName, setDispatcherName] = useState("On-Duty Dispatcher");
  const [submitting, setSubmitting] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);

  useEffect(() => {
    if (!item) return;
    setAction("ACCEPT");
    const suggested =
      item.assessment.delay_impact.recommended_departure ||
      item.trip.revised_departure ||
      item.trip.planned_departure;
    setRevisedDepInput(toISTInputValue(suggested));
    setNotes("");
  }, [item?.trip.trip_id]);

  if (!item) return null;
  const { trip, assessment } = item;

  const handleConfirmSubmit = async () => {
    setConfirmOpen(false);
    setSubmitting(true);
    try {
      const revisedIso =
        action === "MODIFY_DEPARTURE" ||
        (action === "ACCEPT" && assessment.recommendation === "DELAY AND REASSESS")
          ? revisedDepInput
            ? `${revisedDepInput}:00+05:30`
            : null
          : null;

      await submitDecision(trip.trip_id, {
        dispatcher_action: action,
        revised_departure: revisedIso,
        notes,
        dispatcher_name: dispatcherName,
        expected_version: trip.version,
      });
    } catch (err) {
      pushToast({
        variant: "error",
        title: "Failed to save dispatch decision",
        description: err instanceof Error ? err.message : "Unknown error",
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-40 flex justify-end bg-slate-950/50"
      role="dialog"
      aria-modal="true"
      aria-label={`Trip details for ${trip.trip_id}`}
    >
      <div className="flex h-full w-full max-w-2xl flex-col bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between border-b border-slate-200 px-6 py-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-lg font-bold text-slate-900">{trip.trip_id}</h2>
              <RiskBadge level={assessment.risk_level} />
              <StatusBadge status={trip.status} />
              <DataQualityBadge quality={assessment.data_quality} />
            </div>
            <p className="mt-1 text-xs text-slate-500">
              Truck <span className="font-mono font-medium text-slate-700">{trip.truck_id}</span>{" "}
              • {trip.cargo_type} • {trip.origin} → {trip.destination}
            </p>
          </div>
          <button
            type="button"
            aria-label="Close trip inspector"
            onClick={() => setSelectedTripId(null)}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Scrollable Body */}
        <div className="flex-1 space-y-5 overflow-y-auto px-6 py-5">
          {/* Schedule & Delay Impact */}
          <div className="grid grid-cols-2 gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs sm:grid-cols-4">
            <div>
              <span className="text-slate-500">Planned Departure</span>
              <p className="mt-0.5 font-semibold text-slate-900">
                {formatISTTime(trip.planned_departure)}
              </p>
            </div>
            <div>
              <span className="text-slate-500">Revised / Rec. Dep.</span>
              <p className="mt-0.5 font-semibold text-sky-700">
                {formatISTTime(
                  trip.revised_departure || assessment.delay_impact.recommended_departure
                )}
              </p>
            </div>
            <div>
              <span className="text-slate-500">Est. Duration</span>
              <p className="mt-0.5 font-semibold text-slate-900">
                {formatDuration(trip.estimated_duration_minutes)}
              </p>
            </div>
            <div>
              <span className="text-slate-500">Delivery Deadline</span>
              <p className="mt-0.5 font-semibold text-slate-900">
                {formatISTTime(trip.delivery_deadline)}
              </p>
            </div>
          </div>

          {/* Recommendation & Delay Card */}
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Smart Dispatch Recommendation
              </span>
              <RecommendationBadge action={assessment.recommendation} />
            </div>
            <p className="mt-2 text-sm text-slate-800">{assessment.recommendation_reason}</p>

            <div className="mt-3 grid grid-cols-1 gap-2 rounded-lg bg-slate-50 p-3 text-xs sm:grid-cols-3">
              <div>
                <span className="text-slate-500">Additional Delay (Est.)</span>
                <p className="font-semibold text-slate-900">
                  +{assessment.delay_impact.estimated_additional_delay_minutes} min
                </p>
              </div>
              <div>
                <span className="text-slate-500">Projected Arrival</span>
                <p className="font-semibold text-slate-900">
                  {formatISTDateTime(assessment.delay_impact.projected_arrival)}
                </p>
              </div>
              <div>
                <span className="text-slate-500">Deadline Status</span>
                <div className="mt-0.5">
                  <DeadlineBadge status={assessment.delay_impact.deadline_status} />
                </div>
              </div>
            </div>
            <p className="mt-2 text-xs text-slate-600">{assessment.delay_impact.explanation}</p>
            <p className="mt-1.5 text-[11px] text-slate-500">
              <Route className="mr-1 inline h-3.5 w-3.5" />
              {assessment.alternative_route_note}
            </p>
          </div>

          {/* Explainable Risk Score Breakdown */}
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                <ShieldAlert className="h-4 w-4 text-slate-700" />
                Explainable Risk Score Breakdown
              </h3>
              <span className="font-mono text-sm font-bold text-slate-900">
                {assessment.risk_score} / 100
              </span>
            </div>

            <div className="mt-3 space-y-2.5">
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
                    <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className="h-full rounded-full bg-slate-800"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                    <p className="mt-0.5 text-[11px] text-slate-500">{factor.detail}</p>
                  </div>
                );
              })}
            </div>

            <ul className="mt-3 space-y-1 border-t border-slate-100 pt-3 text-xs text-slate-700">
              {assessment.reasons.map((r, i) => (
                <li key={i} className="flex items-start gap-1.5">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Segment Exposure Table */}
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <h3 className="text-sm font-semibold text-slate-900">
              Corridor Segment Exposure
            </h3>
            <div className="mt-2 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500">
                    <th className="py-2 pr-2 font-medium">Segment</th>
                    <th className="py-2 pr-2 font-medium">Window</th>
                    <th className="py-2 pr-2 font-medium">Visibility</th>
                    <th className="py-2 font-medium">Severity</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {assessment.affected_segments.map((seg) => (
                    <tr key={seg.segment_id}>
                      <td className="py-2 pr-2 font-medium text-slate-800">
                        {seg.segment_id}
                        <span className="block text-[11px] font-normal text-slate-500">
                          {seg.segment_name}
                        </span>
                      </td>
                      <td className="py-2 pr-2 text-slate-600">
                        {formatISTTime(seg.entry_time)}–{formatISTTime(seg.exit_time)}
                      </td>
                      <td className="py-2 pr-2 font-mono font-semibold text-slate-900">
                        {formatVisibility(seg.visibility_m)}
                      </td>
                      <td className="py-2 text-slate-700">
                        {seg.is_missing
                          ? "MISSING"
                          : seg.is_stale
                          ? `${seg.fog_severity} (STALE)`
                          : seg.fog_severity ?? "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Dispatcher Decision Form */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setConfirmOpen(true);
            }}
            className="rounded-xl border border-slate-300 bg-slate-50 p-4"
          >
            <h3 className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
              <Truck className="h-4 w-4 text-slate-700" />
              Record Dispatch Decision
            </h3>
            <p className="mt-0.5 text-[11px] text-slate-500">
              Decision support only. Verify official road & IMD advisories before releasing high-risk
              vehicles.
            </p>

            <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="dispatcher-action-select"
                  className="block text-xs font-medium text-slate-700"
                >
                  Action
                </label>
                <select
                  id="dispatcher-action-select"
                  value={action}
                  onChange={(e) => setAction(e.target.value as DispatcherAction)}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
                >
                  <option value="ACCEPT">Accept Recommendation ({assessment.recommendation})</option>
                  <option value="MODIFY_DEPARTURE">Set Custom Revised Departure</option>
                  <option value="REJECT">Reject Recommendation (Hold for Manual Review)</option>
                  <option value="ESCALATE_REVIEW">Escalate to Safety Supervisor</option>
                </select>
              </div>

              <div>
                <label
                  htmlFor="dispatcher-name-input"
                  className="block text-xs font-medium text-slate-700"
                >
                  Dispatcher Name
                </label>
                <input
                  id="dispatcher-name-input"
                  type="text"
                  value={dispatcherName}
                  onChange={(e) => setDispatcherName(e.target.value)}
                  required
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
                />
              </div>
            </div>

            {action === "MODIFY_DEPARTURE" ||
            (action === "ACCEPT" && assessment.recommendation === "DELAY AND REASSESS") ? (
              <div className="mt-3">
                <label
                  htmlFor="revised-dep-input"
                  className="block text-xs font-medium text-slate-700"
                >
                  Revised Departure Time (IST)
                </label>
                <input
                  id="revised-dep-input"
                  type="datetime-local"
                  value={revisedDepInput}
                  onChange={(e) => setRevisedDepInput(e.target.value)}
                  required
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
                />
              </div>
            ) : null}

            <div className="mt-3">
              <label
                htmlFor="dispatcher-notes-input"
                className="block text-xs font-medium text-slate-700"
              >
                Operational Notes
              </label>
              <textarea
                id="dispatcher-notes-input"
                rows={2}
                placeholder="Reason for schedule adjustment, hub hold instruction, or safety check..."
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
              />
            </div>

            <div className="mt-3 flex justify-end">
              <button
                type="submit"
                disabled={submitting}
                className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
              >
                {submitting ? "Saving..." : "Save Dispatch Decision"}
              </button>
            </div>
          </form>

          {/* Decision Audit History for this Trip */}
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <h3 className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
              <Clock className="h-4 w-4 text-slate-600" />
              Decision History ({tripDecisions.length})
            </h3>
            {tripDecisions.length === 0 ? (
              <p className="mt-2 text-xs text-slate-500">
                No dispatcher decisions recorded for {trip.trip_id} yet.
              </p>
            ) : (
              <ul className="mt-2 space-y-2">
                {tripDecisions.map((d) => (
                  <li
                    key={d.decision_id}
                    className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs"
                  >
                    <div className="flex items-center justify-between font-semibold text-slate-800">
                      <span>
                        {d.dispatcher_action} → {d.resulting_status}
                      </span>
                      <span className="text-[11px] font-normal text-slate-500">
                        {formatISTDateTime(d.created_at)}
                      </span>
                    </div>
                    <p className="mt-1 text-slate-600">
                      By {d.dispatcher_name}
                      {d.revised_departure
                        ? ` • Revised departure: ${formatISTDateTime(d.revised_departure)}`
                        : ""}
                    </p>
                    {d.notes ? <p className="mt-1 italic text-slate-600">“{d.notes}”</p> : null}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>

      <ConfirmDialog
        open={confirmOpen}
        title={`Confirm Dispatch Decision for ${trip.trip_id}`}
        message={`Apply "${action}" to ${trip.trip_id} (${trip.origin} → ${trip.destination})? This will update the active schedule, recalculate risk scores, and log an audit entry.`}
        confirmLabel="Confirm & Save"
        onConfirm={() => void handleConfirmSubmit()}
        onCancel={() => setConfirmOpen(false)}
      />
    </div>
  );
}
