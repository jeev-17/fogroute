"use client";

import React, { useMemo, useState } from "react";
import { Filter, Search } from "lucide-react";
import { useFogRoute } from "@/context/FogRouteContext";
import { formatDuration, formatISTTime } from "@/lib/format";
import {
  Card,
  DeadlineBadge,
  EmptyState,
  LoadingState,
  RecommendationBadge,
  RiskBadge,
  StatusBadge,
} from "@/components/ui/Primitives";

export default function TripsPage() {
  const { trips, hubs, loading, setSelectedTripId } = useFogRoute();
  const [search, setSearch] = useState("");
  const [riskFilter, setRiskFilter] = useState("");
  const [originFilter, setOriginFilter] = useState("");
  const [destFilter, setDestFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [windowFilter, setWindowFilter] = useState("");

  const filteredTrips = useMemo(() => {
    return trips.filter(({ trip, assessment }) => {
      if (riskFilter && assessment.risk_level !== riskFilter) return false;
      if (originFilter && trip.origin !== originFilter) return false;
      if (destFilter && trip.destination !== destFilter) return false;
      if (statusFilter && trip.status !== statusFilter) return false;
      if (windowFilter) {
        const dt = new Date(trip.revised_departure || trip.planned_departure);
        const hr = Number(
          dt.toLocaleString("en-IN", {
            timeZone: "Asia/Kolkata",
            hour: "2-digit",
            hour12: false,
          })
        );
        if (windowFilter === "NIGHT_FOG" && !(hr >= 22 || hr < 6)) return false;
        if (windowFilter === "EARLY_MORNING" && !(hr >= 6 && hr < 10)) return false;
        if (windowFilter === "DAYTIME" && !(hr >= 10 && hr < 18)) return false;
        if (windowFilter === "EVENING" && !(hr >= 18 && hr < 22)) return false;
      }
      if (search.trim()) {
        const q = search.toLowerCase();
        const hay = `${trip.trip_id} ${trip.truck_id} ${trip.cargo_type} ${trip.origin} ${trip.destination}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [trips, riskFilter, originFilter, destFilter, statusFilter, windowFilter, search]);

  const resetFilters = () => {
    setSearch("");
    setRiskFilter("");
    setOriginFilter("");
    setDestFilter("");
    setStatusFilter("");
    setWindowFilter("");
  };

  if (loading && trips.length === 0) {
    return <LoadingState label="Loading NH19 truck journeys..." />;
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Truck Journey Management
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Filter planned NH19 freight movements by fog risk, hub pair, departure window, or
          dispatch status.
        </p>
      </div>

      {/* Filters */}
      <Card className="p-4">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <div className="relative lg:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              aria-label="Search trips"
              placeholder="Search Trip ID, Truck ID, cargo..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-xs text-slate-900 focus:border-slate-900 focus:outline-none"
            />
          </div>

          <select
            aria-label="Filter by risk level"
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
          >
            <option value="">All Risk Levels</option>
            <option value="CRITICAL">Critical</option>
            <option value="HIGH">High</option>
            <option value="MODERATE">Moderate</option>
            <option value="LOW">Low</option>
          </select>

          <select
            aria-label="Filter by origin hub"
            value={originFilter}
            onChange={(e) => setOriginFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
          >
            <option value="">All Origins</option>
            {hubs.map((h) => (
              <option key={h.hub_id} value={h.hub_id}>
                {h.hub_id} ({h.city})
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by destination hub"
            value={destFilter}
            onChange={(e) => setDestFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
          >
            <option value="">All Destinations</option>
            {hubs.map((h) => (
              <option key={h.hub_id} value={h.hub_id}>
                {h.hub_id} ({h.city})
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by departure window"
            value={windowFilter}
            onChange={(e) => setWindowFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
          >
            <option value="">All Departure Windows</option>
            <option value="NIGHT_FOG">Night Fog (22:00–06:00)</option>
            <option value="EARLY_MORNING">Early Morning (06:00–10:00)</option>
            <option value="DAYTIME">Daytime (10:00–18:00)</option>
            <option value="EVENING">Evening (18:00–22:00)</option>
          </select>
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
          <div className="flex flex-wrap items-center gap-2">
            <Filter className="h-3.5 w-3.5" />
            <span>
              Showing <strong className="text-slate-900">{filteredTrips.length}</strong> of{" "}
              {trips.length} journeys
            </span>
            <select
              aria-label="Filter by dispatch status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-md border border-slate-300 bg-white px-2 py-1 text-xs text-slate-800"
            >
              <option value="">All Statuses</option>
              <option value="PLANNED">Planned</option>
              <option value="FLAGGED">Flagged</option>
              <option value="APPROVED_TO_DEPART">Cleared</option>
              <option value="DELAYED">Delayed</option>
              <option value="ALTERNATIVE_ASSIGNED">Alt Route</option>
              <option value="MANUAL_REVIEW">Manual Review</option>
            </select>
          </div>
          <button
            type="button"
            onClick={resetFilters}
            className="font-semibold text-sky-700 hover:underline"
          >
            Reset filters
          </button>
        </div>
      </Card>

      {/* Trips Table */}
      {filteredTrips.length === 0 ? (
        <EmptyState
          title="No matching truck journeys"
          description="Try broadening your search or clearing one of the active corridor filters."
          action={
            <button
              type="button"
              onClick={resetFilters}
              className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white"
            >
              Clear Filters
            </button>
          }
        />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-4 py-3 font-semibold">Trip / Truck</th>
                  <th className="px-4 py-3 font-semibold">Route</th>
                  <th className="px-4 py-3 font-semibold">Departure</th>
                  <th className="px-4 py-3 font-semibold">Deadline</th>
                  <th className="px-4 py-3 font-semibold">Risk</th>
                  <th className="px-4 py-3 font-semibold">Recommendation</th>
                  <th className="px-4 py-3 font-semibold">Status</th>
                  <th className="px-4 py-3 text-right font-semibold">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredTrips.map(({ trip, assessment }) => (
                  <tr key={trip.trip_id} className="hover:bg-slate-50/80">
                    <td className="px-4 py-3">
                      <span className="font-mono text-sm font-bold text-slate-900">
                        {trip.trip_id}
                      </span>
                      <span className="block text-[11px] text-slate-500">
                        {trip.truck_id} • {trip.cargo_type}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-700">
                      <span className="font-medium">
                        {trip.origin} → {trip.destination}
                      </span>
                      <span className="block text-[11px] text-slate-500">
                        {trip.segment_ids.length} segments •{" "}
                        {formatDuration(trip.estimated_duration_minutes)}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-700">
                      <span className="font-medium">
                        {formatISTTime(trip.revised_departure || trip.planned_departure)}
                      </span>
                      {trip.revised_departure ? (
                        <span className="block text-[11px] text-sky-700">
                          Orig: {formatISTTime(trip.planned_departure)}
                        </span>
                      ) : null}
                    </td>
                    <td className="px-4 py-3">
                      <span className="block font-medium text-slate-800">
                        {formatISTTime(trip.delivery_deadline)}
                      </span>
                      <div className="mt-0.5">
                        <DeadlineBadge status={assessment.delay_impact.deadline_status} />
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1.5">
                        <RiskBadge level={assessment.risk_level} />
                        <span className="font-mono font-semibold text-slate-700">
                          {assessment.risk_score}
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <RecommendationBadge action={assessment.recommendation} />
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={trip.status} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => setSelectedTripId(trip.trip_id)}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-semibold text-slate-800 hover:bg-slate-900 hover:text-white"
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
