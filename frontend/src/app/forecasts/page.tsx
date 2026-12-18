"use client";

import React from "react";
import { CloudFog, Clock, Database } from "lucide-react";
import { useFogRoute } from "@/context/FogRouteContext";
import { formatISTDateTime, formatISTTime, formatVisibility } from "@/lib/format";
import { VisibilityTimelineChart } from "@/components/charts/DashboardCharts";
import { Card, LoadingState } from "@/components/ui/Primitives";

export default function ForecastsPage() {
  const { forecasts, overview, segments, loading } = useFogRoute();

  if (loading && forecasts.length === 0) {
    return <LoadingState label="Loading corridor visibility forecasts..." />;
  }

  const segNameMap = new Map(segments.map((s) => [s.segment_id, s.name]));
  const latestSource = forecasts[0]?.source || "No forecast source";
  const retrievedAt = forecasts[0]?.retrieved_at;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Visibility Forecasts & Warnings
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Segment-level forecast windows, source provenance, and freshness tracking across NH19.
        </p>
      </div>

      {/* Provenance & Freshness Strip */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <Card className="p-4">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
            <Database className="h-4 w-4 text-sky-600" />
            Data Source & Mode
          </div>
          <p className="mt-2 text-sm font-semibold text-slate-900">{latestSource}</p>
          <p className="mt-1 text-xs font-medium text-amber-700">
            {overview?.is_simulated
              ? "SIMULATED DATA — Demo dataset (not live IMD feed)"
              : "EXTERNAL / IMPORTED DATA"}
          </p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
            <Clock className="h-4 w-4 text-slate-700" />
            Retrieved At & Freshness
          </div>
          <p className="mt-2 text-sm font-semibold text-slate-900">
            {formatISTDateTime(retrievedAt)}
          </p>
          <p
            className={`mt-1 text-xs font-semibold ${
              overview?.is_stale ? "text-red-700" : "text-emerald-700"
            }`}
          >
            {overview?.is_stale
              ? `STALE (${overview.forecast_age_minutes}m old > ${overview.thresholds.stale_forecast_minutes}m limit)`
              : `FRESH (${overview?.forecast_age_minutes ?? 0}m old)`}
          </p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
            <CloudFog className="h-4 w-4 text-amber-600" />
            Configured Thresholds
          </div>
          <p className="mt-2 text-sm font-semibold text-slate-900">
            Safe ≥ {overview?.thresholds.safe_visibility_m ?? 500}m
          </p>
          <p className="mt-1 text-xs text-slate-600">
            Dense ≤ {overview?.thresholds.dense_visibility_m ?? 200}m • Very Dense ≤{" "}
            {overview?.thresholds.very_dense_visibility_m ?? 50}m
          </p>
        </Card>
      </div>

      {/* Visibility Timeline Chart */}
      <Card className="p-5">
        <h2 className="text-base font-semibold text-slate-900">
          Corridor Visibility Timeline (IST)
        </h2>
        <p className="text-xs text-slate-500">
          Minimum forecast visibility per NH19 segment over upcoming forecast windows
        </p>
        <div className="mt-4">
          <VisibilityTimelineChart
            forecasts={forecasts}
            safeThresholdM={overview?.thresholds.safe_visibility_m ?? 500}
            denseThresholdM={overview?.thresholds.dense_visibility_m ?? 200}
          />
        </div>
      </Card>

      {/* Forecast Windows Table */}
      <Card className="overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-4">
          <h2 className="text-base font-semibold text-slate-900">
            Segment Forecast Snapshots ({forecasts.length})
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-slate-600">
              <tr>
                <th className="px-4 py-3 font-semibold">Segment</th>
                <th className="px-4 py-3 font-semibold">Window (IST)</th>
                <th className="px-4 py-3 font-semibold">Visibility</th>
                <th className="px-4 py-3 font-semibold">Fog Severity</th>
                <th className="px-4 py-3 font-semibold">Advisory</th>
                <th className="px-4 py-3 font-semibold">Origin</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {forecasts.map((fc) => (
                <tr key={fc.forecast_id} className="hover:bg-slate-50">
                  <td className="px-4 py-3">
                    <span className="font-mono font-bold text-slate-900">{fc.segment_id}</span>
                    <span className="block text-[11px] text-slate-500">
                      {segNameMap.get(fc.segment_id) || fc.segment_id}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-700">
                    {formatISTTime(fc.forecast_start)} – {formatISTTime(fc.forecast_end)}
                  </td>
                  <td className="px-4 py-3 font-mono font-bold text-slate-900">
                    {formatVisibility(fc.visibility_m)}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex rounded-md border px-2 py-0.5 text-[11px] font-semibold ${
                        fc.fog_severity === "VERY_DENSE"
                          ? "border-red-300 bg-red-100 text-red-800"
                          : fc.fog_severity === "DENSE"
                          ? "border-orange-300 bg-orange-100 text-orange-800"
                          : fc.fog_severity === "MODERATE"
                          ? "border-amber-300 bg-amber-100 text-amber-800"
                          : "border-emerald-300 bg-emerald-50 text-emerald-800"
                      }`}
                    >
                      {fc.fog_severity}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{fc.advisory_text}</td>
                  <td className="px-4 py-3 text-slate-500">
                    {fc.is_simulated ? "Simulated" : "Imported/Live"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
