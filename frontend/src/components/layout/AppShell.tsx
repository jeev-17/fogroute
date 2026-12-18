"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  AlertTriangle,
  CloudFog,
  Compass,
  LayoutDashboard,
  Map as MapIcon,
  Menu,
  RefreshCw,
  Settings,
  ShieldAlert,
  Truck,
  X,
} from "lucide-react";
import { useFogRoute } from "@/context/FogRouteContext";
import { formatISTTime } from "@/lib/format";
import { ErrorBanner, ToastContainer } from "@/components/ui/Primitives";
import { TripDetailDrawer } from "@/components/dispatch/TripDetailDrawer";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/map", label: "Live Corridor Map", icon: MapIcon },
  { href: "/trips", label: "Trip Management", icon: Truck },
  { href: "/risk", label: "Risk Analysis", icon: ShieldAlert },
  { href: "/recommendations", label: "Dispatch Actions", icon: Compass },
  { href: "/forecasts", label: "Forecasts", icon: CloudFog },
  { href: "/activity", label: "Activity Log", icon: Activity },
  { href: "/settings", label: "Settings & Data", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const {
    overview,
    refreshing,
    error,
    refreshAll,
    switchScenario,
    toasts,
    dismissToast,
  } = useFogRoute();

  const sidebarContent = (
    <div className="flex h-full flex-col bg-[#0F172A] text-slate-100">
      <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
        <Link href="/" className="flex items-center gap-2.5" onClick={() => setMobileOpen(false)}>
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-sky-500/20 text-sky-400 ring-1 ring-sky-400/30">
            <CloudFog className="h-5 w-5" />
          </div>
          <div>
            <span className="block text-base font-bold tracking-tight text-white">FogRoute</span>
            <span className="block text-[11px] font-medium text-slate-400">
              NH19 Dispatch Control
            </span>
          </div>
        </Link>
        <button
          type="button"
          aria-label="Close navigation menu"
          onClick={() => setMobileOpen(false)}
          className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav aria-label="Primary Navigation" className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                active
                  ? "bg-sky-500/15 text-sky-300 ring-1 ring-sky-500/30"
                  : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
              }`}
            >
              <Icon className={`h-4 w-4 shrink-0 ${active ? "text-sky-400" : "text-slate-400"}`} />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-slate-800 p-4 text-xs text-slate-400">
        <div className="rounded-lg bg-slate-900/90 p-3 ring-1 ring-slate-800">
          <p className="font-semibold text-slate-200">Prototype Advisory</p>
          <p className="mt-1 leading-relaxed text-slate-400">
            Decision-support prototype for NH19 Delhi–Agra–Kanpur. Not an official Amazon system.
          </p>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F4F6F9]">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

      {/* Mobile Sidebar Overlay */}
      {mobileOpen ? (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/60"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <div className="relative z-50 w-64 max-w-[80vw]">{sidebarContent}</div>
        </div>
      ) : null}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Command Header */}
        <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
          <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
            <div className="flex items-center gap-3">
              <button
                type="button"
                aria-label="Open navigation menu"
                onClick={() => setMobileOpen(true)}
                className="rounded-lg border border-slate-200 p-2 text-slate-700 hover:bg-slate-50 lg:hidden"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-sm font-semibold text-slate-900">
                    {overview?.corridor_name || "NH19 Delhi - Agra - Kanpur Freight Corridor"}
                  </span>
                  {overview?.is_simulated ? (
                    <span className="inline-flex items-center rounded-md border border-amber-300 bg-amber-50 px-2 py-0.5 text-[11px] font-bold uppercase tracking-wider text-amber-800">
                      Simulated Data
                    </span>
                  ) : (
                    <span className="inline-flex items-center rounded-md border border-emerald-300 bg-emerald-50 px-2 py-0.5 text-[11px] font-bold uppercase tracking-wider text-emerald-800">
                      {overview?.data_mode === "aws" ? "AWS Live Mode" : "Imported / Public Feed"}
                    </span>
                  )}
                  <span className="hidden rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-[11px] font-medium text-slate-600 sm:inline-flex">
                    Mode: {overview?.data_mode || "simulated"}
                  </span>
                </div>
                <p className="text-xs text-slate-500">
                  Last forecast update: {formatISTTime(overview?.last_forecast_update)}{" "}
                  {overview?.forecast_age_minutes !== null &&
                  overview?.forecast_age_minutes !== undefined
                    ? `(${overview.forecast_age_minutes}m ago)`
                    : ""}
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {overview?.scenarios ? (
                <div className="flex items-center gap-1.5">
                  <label htmlFor="demo-scenario-select" className="sr-only">
                    Demo Scenario
                  </label>
                  <select
                    id="demo-scenario-select"
                    value={overview.active_scenario.id}
                    onChange={(e) => void switchScenario(e.target.value)}
                    disabled={refreshing}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-800 shadow-sm focus:border-slate-900 focus:outline-none"
                  >
                    {overview.scenarios.map((sc) => (
                      <option key={sc.id} value={sc.id}>
                        {sc.name}
                      </option>
                    ))}
                  </select>
                </div>
              ) : null}

              <button
                type="button"
                onClick={() => void refreshAll()}
                disabled={refreshing}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50 disabled:opacity-50"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`} />
                <span className="hidden sm:inline">Refresh</span>
              </button>
            </div>
          </div>

          {overview?.is_stale ? (
            <div
              role="alert"
              className="flex items-center gap-2 border-t border-red-200 bg-red-50 px-4 py-2 text-xs font-medium text-red-900 sm:px-6"
            >
              <AlertTriangle className="h-4 w-4 shrink-0 text-red-600" />
              <span>
                STALE FORECAST WARNING: Active weather data is{" "}
                {overview.forecast_age_minutes ?? "—"} minutes old (exceeds{" "}
                {overview.thresholds.stale_forecast_minutes}m freshness limit). Automated dispatch
                clearance is suspended; manual safety review required.
              </span>
            </div>
          ) : null}
        </header>

        <main className="mx-auto w-full max-w-[1440px] flex-1 p-4 sm:p-6">
          {error ? (
            <div className="mb-4">
              <ErrorBanner message={error} onRetry={() => void refreshAll()} />
            </div>
          ) : null}
          {children}
        </main>
      </div>

      <TripDetailDrawer />
      <ToastContainer toasts={toasts} onDismiss={dismissToast} />
    </div>
  );
}
