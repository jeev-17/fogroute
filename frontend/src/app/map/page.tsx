"use client";

import React, { useMemo, useState } from "react";
import { Info, MapPin, Navigation, ShieldAlert } from "lucide-react";
import { useFogRoute } from "@/context/FogRouteContext";
import { formatISTTime, formatVisibility } from "@/lib/format";
import { CorridorMap } from "@/components/map/CorridorMap";
import {
  Card,
  LoadingState,
  RecommendationBadge,
  RiskBadge,
} from "@/components/ui/Primitives";

export default function LiveMapPage() {
  const { hubs, segments, forecasts, trips, loading, overview, setSelectedTripId } =
    useFogRoute();
  const [selectedSegmentId, setSelectedSegmentId] = useState<string | null>("SEG-03");
  const [mapTripId, setMapTripId] = useState<string>("");

  const selectedSegment = segments.find((s) => s.segment_id === selectedSegmentId) || segments[0];
  const selectedTrip = useMemo(
    () => trips.find((t) => t.trip.trip_id === mapTripId) || null,
    [trips, mapTripId]
  );

  const segForecasts = useMemo(
    () =>
      forecasts
        .filter((f) => f.segment_id === selectedSegment?.segment_id)
        .sort(
          (a, b) =>
            new Date(a.forecast_start).getTime() - new Date(b.forecast_start).getTime()
        ),
    [forecasts, selectedSegment]
  );

  const worstSegForecast = useMemo(() => {
    if (segForecasts.length === 0) return null;
    return segForecasts.reduce((min, cur) =>
      cur.visibility_m < min.visibility_m ? cur : min
    );
  }, [segForecasts]);

  const affectedTrips = useMemo(() => {
    if (!selectedSegment) return [];
    return trips.filter((t) => t.trip.segment_ids.includes(selectedSegment.segment_id));
  }, [trips, selectedSegment]);

  if (loading && segments.length === 0) {
    return <LoadingState label="Loading NH19 geospatial corridor..." />;
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Live NH19 Corridor Risk Map
          </h1>
          <p className="mt-1 text-xs text-slate-600">
            Preconfigured NH19 corridor geometry (OpenStreetMap reference coordinates) •{" "}
            {overview?.is_simulated ? "SIMULATED FORECAST OVERLAY" : "LIVE/IMPORTED OVERLAY"}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label htmlFor="map-trip-highlight" className="text-xs font-medium text-slate-600">
            Highlight Trip Route:
          </label>
          <select
            id="map-trip-highlight"
            value={mapTripId}
            onChange={(e) => setMapTripId(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800"
          >
            <option value="">All Corridor Segments</option>
            {trips.map((t) => (
              <option key={t.trip.trip_id} value={t.trip.trip_id}>
                {t.trip.trip_id}: {t.trip.origin} → {t.trip.destination} ({t.assessment.risk_level})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Legend */}
      <Card className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-xs">
        <div className="flex flex-wrap items-center gap-4">
          <span className="font-semibold text-slate-700">Segment Fog Risk:</span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-5 rounded bg-red-600" /> Very Dense (≤50m)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-5 rounded bg-orange-600" /> Dense (≤200m)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-5 rounded bg-amber-600" /> Moderate (≤500m)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-5 rounded bg-sky-500" /> Shallow (≤1000m)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-5 rounded bg-emerald-500" /> Clear (&gt;1000m)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-0.5 w-5 border-t-2 border-dashed border-slate-600" /> Parallel Alt
            Link
          </span>
        </div>
        <span className="text-[11px] text-slate-500">
          Click any highway polyline or hub marker for segment telemetry
        </span>
      </Card>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="xl:col-span-8">
          <CorridorMap
            hubs={hubs}
            segments={segments}
            forecasts={forecasts}
            trips={trips}
            selectedSegmentId={selectedSegment?.segment_id || null}
            onSelectSegment={(id) => setSelectedSegmentId(id)}
            selectedTrip={selectedTrip}
          />
          {selectedTrip ? (
            <Card className="mt-4 flex flex-wrap items-center justify-between gap-3 p-4">
              <div>
                <div className="flex items-center gap-2">
                  <Navigation className="h-4 w-4 text-sky-600" />
                  <span className="font-mono text-sm font-bold text-slate-900">
                    {selectedTrip.trip.trip_id}
                  </span>
                  <RiskBadge level={selectedTrip.assessment.risk_level} />
                  <RecommendationBadge action={selectedTrip.assessment.recommendation} />
                </div>
                <p className="mt-1 text-xs text-slate-600">
                  {selectedTrip.trip.origin} → {selectedTrip.trip.destination} • Segments:{" "}
                  {selectedTrip.trip.segment_ids.join(" → ")}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedTripId(selectedTrip.trip.trip_id)}
                className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
              >
                Inspect & Decide
              </button>
            </Card>
          ) : null}
        </div>

        {/* Segment Inspector Side Panel */}
        <div className="space-y-4 xl:col-span-4">
          <Card className="p-5">
            <div className="flex items-center justify-between">
              <h2 className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                <MapPin className="h-4 w-4 text-sky-600" />
                Segment Telemetry
              </h2>
              <select
                aria-label="Select corridor segment"
                value={selectedSegment?.segment_id || ""}
                onChange={(e) => setSelectedSegmentId(e.target.value)}
                className="rounded-md border border-slate-300 px-2 py-1 text-xs text-slate-800"
              >
                {segments.map((s) => (
                  <option key={s.segment_id} value={s.segment_id}>
                    {s.segment_id}
                  </option>
                ))}
              </select>
            </div>

            {selectedSegment ? (
              <div className="mt-3 space-y-3 text-xs">
                <div>
                  <p className="text-sm font-bold text-slate-900">{selectedSegment.name}</p>
                  <p className="text-slate-500">
                    Approx. {selectedSegment.approximate_length_km} km • Typical traversal{" "}
                    {selectedSegment.typical_travel_minutes} min
                  </p>
                </div>

                {worstSegForecast ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 space-y-1.5">
                    <div className="flex justify-between">
                      <span className="text-slate-500">Peak Fog Warning</span>
                      <span className="font-bold text-slate-900">
                        {worstSegForecast.fog_severity}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">Lowest Forecast Visibility</span>
                      <span className="font-mono font-bold text-slate-900">
                        {formatVisibility(worstSegForecast.visibility_m)}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">Forecast Period</span>
                      <span className="font-medium text-slate-800">
                        {formatISTTime(worstSegForecast.forecast_start)} –{" "}
                        {formatISTTime(worstSegForecast.forecast_end)}
                      </span>
                    </div>
                    <p className="border-t border-slate-200 pt-1.5 text-slate-700">
                      <Info className="mr-1 inline h-3.5 w-3.5 text-slate-500" />
                      {worstSegForecast.advisory_text}
                    </p>
                  </div>
                ) : null}

                <div>
                  <p className="font-semibold text-slate-800">
                    Affected Journeys ({affectedTrips.length})
                  </p>
                  <div className="mt-2 max-h-64 space-y-1.5 overflow-y-auto pr-1">
                    {affectedTrips.map((item) => (
                      <button
                        key={item.trip.trip_id}
                        type="button"
                        onClick={() => setSelectedTripId(item.trip.trip_id)}
                        className="flex w-full items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-left hover:bg-slate-50"
                      >
                        <div>
                          <span className="font-mono font-bold text-slate-900">
                            {item.trip.trip_id}
                          </span>
                          <span className="ml-2 text-slate-500">
                            Dep {formatISTTime(item.trip.revised_departure || item.trip.planned_departure)}
                          </span>
                        </div>
                        <RiskBadge level={item.assessment.risk_level} />
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            ) : null}
          </Card>

          <Card className="p-4 text-xs text-slate-600">
            <p className="flex items-center gap-1.5 font-semibold text-slate-800">
              <ShieldAlert className="h-4 w-4 text-amber-600" />
              Geometry & Live Feed Disclaimer
            </p>
            <p className="mt-1 leading-relaxed">
              Corridor polylines use preconfigured OpenStreetMap reference coordinates along NH19
              and Yamuna Expressway. FogRoute does not invent live highway traffic feeds.
            </p>
          </Card>
        </div>
      </div>
    </div>
  );
}
