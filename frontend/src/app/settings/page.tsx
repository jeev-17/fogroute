"use client";

import React, { useEffect, useState } from "react";
import { Cloud, Database, RefreshCw, Sliders, Upload } from "lucide-react";
import { useFogRoute } from "@/context/FogRouteContext";
import { api } from "@/lib/api";
import { Card, LoadingState } from "@/components/ui/Primitives";

const SAMPLE_IMPORT_JSON = JSON.stringify(
  {
    is_simulated: false,
    forecasts: [
      {
        segment_id: "SEG-03",
        visibility_m: 45,
        forecast_start: new Date().toISOString(),
        forecast_end: new Date(Date.now() + 4 * 3600 * 1000).toISOString(),
        source: "IMD Station Manual Export (Sample Schema)",
        advisory_text: "Manual import: Very dense fog reported near Mathura-Agra stretch.",
      },
    ],
  },
  null,
  2
);

export default function SettingsPage() {
  const { settings, overview, loading, switchScenario, refreshAll, pushToast } = useFogRoute();

  const [safeVis, setSafeVis] = useState(500);
  const [denseVis, setDenseVis] = useState(200);
  const [veryDenseVis, setVeryDenseVis] = useState(50);
  const [staleMins, setStaleMins] = useState(180);
  const [savingThresholds, setSavingThresholds] = useState(false);

  const [importJson, setImportJson] = useState(SAMPLE_IMPORT_JSON);
  const [importing, setImporting] = useState(false);
  const [fetchingLive, setFetchingLive] = useState(false);

  useEffect(() => {
    if (!settings) return;
    setSafeVis(settings.thresholds.safe_visibility_m);
    setDenseVis(settings.thresholds.dense_visibility_m);
    setVeryDenseVis(settings.thresholds.very_dense_visibility_m);
    setStaleMins(settings.thresholds.stale_forecast_minutes);
  }, [settings]);

  if (loading && !settings) {
    return <LoadingState label="Loading system configuration..." />;
  }

  const handleSaveThresholds = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingThresholds(true);
    try {
      const res = await api.updateThresholds({
        safe_visibility_m: Number(safeVis),
        dense_visibility_m: Number(denseVis),
        very_dense_visibility_m: Number(veryDenseVis),
        stale_forecast_minutes: Number(staleMins),
      });
      await refreshAll();
      pushToast({
        variant: "success",
        title: "Risk thresholds updated",
        description: `Recalculated ${res.assessments_recalculated} corridor trip assessments.`,
      });
    } catch (err) {
      pushToast({
        variant: "error",
        title: "Threshold update failed",
        description: err instanceof Error ? err.message : "Invalid threshold values",
      });
    } finally {
      setSavingThresholds(false);
    }
  };

  const handleImportJson = async () => {
    setImporting(true);
    try {
      const parsed = JSON.parse(importJson);
      const res = await api.importForecasts(parsed);
      await refreshAll();
      pushToast({
        variant: "success",
        title: "Forecast JSON imported",
        description: `Loaded ${res.forecasts_loaded} forecast windows and updated ${res.assessments_computed} trip assessments.`,
      });
    } catch (err) {
      pushToast({
        variant: "error",
        title: "Forecast import failed",
        description: err instanceof Error ? err.message : "Invalid JSON payload",
      });
    } finally {
      setImporting(false);
    }
  };

  const handleRefreshLive = async () => {
    setFetchingLive(true);
    try {
      const res = await api.refreshLiveForecasts();
      await refreshAll();
      pushToast({
        variant: "success",
        title: "Live Open-Meteo forecasts refreshed",
        description: `Loaded ${res.forecasts_loaded} hourly blocks from ${res.source}.`,
      });
    } catch (err) {
      pushToast({
        variant: "warning",
        title: "Live Open-Meteo fetch unavailable",
        description: err instanceof Error ? err.message : "Could not reach Open-Meteo",
      });
    } finally {
      setFetchingLive(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Settings & Data Sources
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Manage demo scenarios, configurable fog risk thresholds, forecast ingestion, and AWS
          backend status.
        </p>
      </div>

      {/* System & AWS Status */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="p-5">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <Database className="h-4 w-4 text-sky-600" />
            Runtime & Storage Mode
          </h2>
          <dl className="mt-3 space-y-2 text-xs">
            <div className="flex justify-between">
              <dt className="text-slate-500">Active Data Mode:</dt>
              <dd className="font-mono font-bold text-slate-900">
                {settings?.data_mode ?? "simulated"}
              </dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">API Endpoint:</dt>
              <dd className="font-mono text-slate-800">{api.getBaseUrl()}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">AWS Region:</dt>
              <dd className="font-mono text-slate-800">{settings?.aws.region}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">S3 Forecast Archive Bucket:</dt>
              <dd className="font-medium text-slate-800">
                {settings?.aws.s3_bucket_configured ? "Configured" : "Local fallback (not deployed)"}
              </dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Simulated Data Active:</dt>
              <dd className="font-bold text-amber-700">
                {overview?.is_simulated ? "YES (SIMULATED)" : "NO"}
              </dd>
            </div>
          </dl>
        </Card>

        {/* Demo Scenario Selector */}
        <Card className="p-5">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <Cloud className="h-4 w-4 text-sky-600" />
            One-Click Demo Scenarios (A–D)
          </h2>
          <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
            {(settings?.scenarios || []).map((sc) => {
              const active = settings?.active_scenario === sc.id;
              return (
                <button
                  key={sc.id}
                  type="button"
                  onClick={() => void switchScenario(sc.id)}
                  className={`rounded-lg border p-3 text-left text-xs transition ${
                    active
                      ? "border-slate-900 bg-slate-900 text-white"
                      : "border-slate-200 bg-slate-50 text-slate-800 hover:bg-white"
                  }`}
                >
                  <p className="font-semibold">{sc.short_label}</p>
                  <p
                    className={`mt-1 line-clamp-2 text-[11px] ${
                      active ? "text-slate-300" : "text-slate-500"
                    }`}
                  >
                    {sc.description}
                  </p>
                </button>
              );
            })}
          </div>
        </Card>
      </div>

      {/* Risk Threshold Configuration */}
      <Card className="p-5">
        <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
          <Sliders className="h-4 w-4 text-slate-700" />
          Configurable Risk & Freshness Thresholds
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          Adjusting thresholds immediately recalculates all NH19 trip risk assessments.
        </p>

        <form onSubmit={handleSaveThresholds} className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-4">
          <div>
            <label htmlFor="th-safe" className="block text-xs font-medium text-slate-700">
              Safe Visibility Min (m)
            </label>
            <input
              id="th-safe"
              type="number"
              min={100}
              max={5000}
              value={safeVis}
              onChange={(e) => setSafeVis(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
          </div>
          <div>
            <label htmlFor="th-dense" className="block text-xs font-medium text-slate-700">
              Dense Fog Max (m)
            </label>
            <input
              id="th-dense"
              type="number"
              min={50}
              max={1000}
              value={denseVis}
              onChange={(e) => setDenseVis(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
          </div>
          <div>
            <label htmlFor="th-vdense" className="block text-xs font-medium text-slate-700">
              Very Dense Fog Max (m)
            </label>
            <input
              id="th-vdense"
              type="number"
              min={10}
              max={200}
              value={veryDenseVis}
              onChange={(e) => setVeryDenseVis(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
          </div>
          <div>
            <label htmlFor="th-stale" className="block text-xs font-medium text-slate-700">
              Stale Limit (minutes)
            </label>
            <input
              id="th-stale"
              type="number"
              min={15}
              max={1440}
              value={staleMins}
              onChange={(e) => setStaleMins(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
          </div>
          <div className="sm:col-span-4 flex justify-end">
            <button
              type="submit"
              disabled={savingThresholds}
              className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
            >
              {savingThresholds ? "Recalculating..." : "Save Thresholds & Recalculate"}
            </button>
          </div>
        </form>
      </Card>

      {/* Forecast Import & Optional Live Adapter */}
      <Card className="p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
              <Upload className="h-4 w-4 text-slate-700" />
              Weather Ingestion Adapter (JSON Import / Optional Open-Meteo)
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              Import validated IMD-style forecast JSON snapshots or fetch public Open-Meteo
              forecasts when enabled in environment variables.
            </p>
          </div>
          <button
            type="button"
            disabled={fetchingLive}
            onClick={() => void handleRefreshLive()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${fetchingLive ? "animate-spin" : ""}`} />
            Fetch Live Open-Meteo
          </button>
        </div>

        <textarea
          aria-label="Forecast import JSON payload"
          rows={7}
          value={importJson}
          onChange={(e) => setImportJson(e.target.value)}
          className="mt-4 w-full rounded-lg border border-slate-300 bg-slate-50 p-3 font-mono text-xs text-slate-900"
        />

        <div className="mt-3 flex justify-end">
          <button
            type="button"
            disabled={importing}
            onClick={() => void handleImportJson()}
            className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
          >
            {importing ? "Validating & Importing..." : "Validate & Import Forecast JSON"}
          </button>
        </div>
      </Card>
    </div>
  );
}
