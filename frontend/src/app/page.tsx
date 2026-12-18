"use client";

import React from "react";
import Link from "next/link";
import {
  AlertOctagon,
  ArrowRight,
  Clock,
  CloudFog,
  Compass,
  ShieldAlert,
  Truck,
} from "lucide-react";
import { useFogRoute } from "@/context/FogRouteContext";
import { formatISTDateTime, formatISTTime } from "@/lib/format";
import {
  Card,
  DeadlineBadge,
  EmptyState,
  LoadingState,
  RecommendationBadge,
  RiskBadge,
} from "@/components/ui/Primitives";
import { RiskDistributionChart } from "@/components/charts/DashboardCharts";

export default function OverviewPage() {
  const { overview, trips, loading, setSelectedTripId } = useFogRoute();

  if (loading && !overview) {
    return <LoadingState label="Loading NH19 command overview..." />;
  }

  if (!overview) {
    return (
      <EmptyState
        title="Overview data unavailable"
        description="Start the FogRoute Python backend on port 8000 and refresh to load corridor telemetry."
      />
    );
  }

  const { kpis } = overview;
  const tripLookup = new Map(trips.map((t) => [t.trip.trip_id, t.trip]));

  const statCards = [
    {
      label: "Total Planned Trips",
      value: kpis.total_trips,
      sub: `${kpis.active_segments} NH19 segments monitored`,
      icon: Truck,
      accent: "text-slate-800 bg-slate-100",
    },
    {
      label: "Critical / High Risk",
      value: kpis.critical_risk_trips + kpis.high_risk_trips,
      sub: `${kpis.critical_risk_trips} critical • ${kpis.high_risk_trips} high`,
      icon: AlertOctagon,
      accent: "text-red-700 bg-red-50",
    },
    {
      label: "Moderate / Low Risk",
      value: kpis.moderate_risk_trips + kpis.low_risk_trips,
      sub: `${kpis.moderate_risk_trips} moderate • ${kpis.low_risk_trips} low`,
      icon: ShieldAlert,
      accent: "text-amber-700 bg-amber-50",
    },
    {
      label: "Requiring Decision",
      value: kpis.trips_requiring_decision,
      sub: `${kpis.potentially_delayed_deliveries} potentially delayed SLAs`,
      icon: Compass,
      accent: "text-sky-700 bg-sky-50",
    },
  ];

  return (
    <div className="space-y-6">
      {/* Page Title & Active Scenario Banner */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Corridor Dispatch Overview
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            {overview.active_scenario.description}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            href="/map"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 shadow-sm hover:bg-slate-50"
          >
            Open Corridor Map
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
          <Link
            href="/recommendations"
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-slate-800"
          >
            Review Dispatch Queue
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {statCards.map((card) => {
          const Icon = card.icon;
          return (
            <Card key={card.label} className="p-5">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                    {card.label}
                  </p>
                  <p className="mt-2 text-3xl font-bold tracking-tight text-slate-900">
                    {card.value}
                  </p>
                </div>
                <div className={`rounded-lg p-2.5 ${card.accent}`}>
                  <Icon className="h-5 w-5" />
                </div>
              </div>
              <p className="mt-3 text-xs text-slate-500">{card.sub}</p>
            </Card>
          );
        })}
      </div>

      {/* Corridor Weather Strip */}
      <Card className="p-4 sm:p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <div className="rounded-lg bg-slate-900 p-2.5 text-sky-400">
              <CloudFog className="h-5 w-5" />
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Current Corridor Weather Status
              </p>
              <p className="text-sm font-semibold text-slate-900">
                {overview.corridor_weather_status}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-4 text-xs text-slate-600">
            <span>
              Updated:{" "}
              <strong className="text-slate-900">
                {formatISTDateTime(overview.last_forecast_update)}
              </strong>
            </span>
            <span>
              Safe threshold:{" "}
              <strong className="text-slate-900">
                {overview.thresholds.safe_visibility_m}m
              </strong>
            </span>
            <Link href="/forecasts" className="font-semibold text-sky-700 hover:underline">
              View Forecast Timeline →
            </Link>
          </div>
        </div>
      </Card>

      {/* Main Analytics + Priority Alerts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <Card className="p-5 lg:col-span-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-900">
                Trip Risk Distribution
              </h2>
              <p className="text-xs text-slate-500">
                Deterministic risk categories across all {kpis.total_trips} corridor trips
              </p>
            </div>
          </div>
          <div className="mt-4">
            <RiskDistributionChart data={overview.risk_distribution} />
          </div>
          <div className="mt-3 grid grid-cols-4 gap-2 border-t border-slate-100 pt-3 text-center text-xs">
            {overview.risk_distribution.map((r) => (
              <div key={r.level}>
                <span className="block font-bold text-slate-900">{r.count}</span>
                <span className="text-[11px] text-slate-500">{r.level}</span>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5 lg:col-span-7">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-900">
                High-Priority Operational Alerts
              </h2>
              <p className="text-xs text-slate-500">
                Click any flagged journey to inspect segment exposure and record a dispatch decision
              </p>
            </div>
            <Link href="/trips" className="text-xs font-semibold text-sky-700 hover:underline">
              All trips →
            </Link>
          </div>

          <div className="mt-4 space-y-2.5">
            {overview.priority_alerts.length === 0 ? (
              <EmptyState
                title="No high-priority fog alerts"
                description="All planned NH19 journeys currently fall within low or moderate risk thresholds."
              />
            ) : (
              overview.priority_alerts.map((alert) => {
                const trip = tripLookup.get(alert.trip_id);
                return (
                  <button
                    key={alert.assessment_id}
                    type="button"
                    onClick={() => setSelectedTripId(alert.trip_id)}
                    className="flex w-full flex-col gap-2 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 text-left transition hover:border-slate-300 hover:bg-white sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-sm font-bold text-slate-900">
                          {alert.trip_id}
                        </span>
                        <RiskBadge level={alert.risk_level} />
                        <span className="text-xs font-medium text-slate-600">
                          Score {alert.risk_score}/100
                        </span>
                        {trip ? (
                          <span className="text-xs text-slate-500">
                            {trip.origin} → {trip.destination} (Dep{" "}
                            {formatISTTime(trip.revised_departure || trip.planned_departure)})
                          </span>
                        ) : null}
                      </div>
                      <p className="mt-1 truncate text-xs text-slate-700">
                        {alert.reasons[0]}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <DeadlineBadge status={alert.delay_impact.deadline_status} />
                      <RecommendationBadge action={alert.recommendation} />
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </Card>
      </div>

      {/* Recent Dispatch Activity */}
      <Card className="p-5">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Recent Dispatch Activity</h2>
            <p className="text-xs text-slate-500">
              Audit trail of accepted, modified, or escalated dispatch recommendations
            </p>
          </div>
          <Link href="/activity" className="text-xs font-semibold text-sky-700 hover:underline">
            Full activity log →
          </Link>
        </div>

        {overview.recent_decisions.length === 0 ? (
          <div className="mt-4 rounded-lg border border-dashed border-slate-200 bg-slate-50 p-6 text-center text-xs text-slate-500">
            No dispatcher decisions recorded yet in this session. Select any flagged trip above to
            accept, delay, or escalate a recommendation.
          </div>
        ) : (
          <div className="mt-4 divide-y divide-slate-100">
            {overview.recent_decisions.map((dec) => (
              <div
                key={dec.decision_id}
                className="flex flex-col gap-1 py-3 text-xs sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <Clock className="h-3.5 w-3.5 text-slate-400" />
                  <button
                    type="button"
                    onClick={() => setSelectedTripId(dec.trip_id)}
                    className="font-mono font-bold text-sky-700 hover:underline"
                  >
                    {dec.trip_id}
                  </button>
                  <span className="font-semibold text-slate-800">
                    {dec.dispatcher_action} → {dec.resulting_status}
                  </span>
                  {dec.notes ? <span className="text-slate-600">— “{dec.notes}”</span> : null}
                </div>
                <span className="text-slate-500">
                  {dec.dispatcher_name} • {formatISTDateTime(dec.created_at)}
                </span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
