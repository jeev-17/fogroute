"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type {
  DispatchDecision,
  DispatcherAction,
  ForecastSnapshot,
  HighwaySegment,
  LogisticsHub,
  OverviewResponse,
  SettingsResponse,
  TripWithAssessment,
} from "@/lib/types";

export interface ToastItem {
  id: string;
  title: string;
  description?: string;
  variant: "success" | "error" | "info" | "warning";
}

interface FogRouteContextValue {
  overview: OverviewResponse | null;
  hubs: LogisticsHub[];
  segments: HighwaySegment[];
  forecasts: ForecastSnapshot[];
  trips: TripWithAssessment[];
  decisions: DispatchDecision[];
  settings: SettingsResponse | null;
  loading: boolean;
  refreshing: boolean;
  error: string | null;
  selectedTripId: string | null;
  setSelectedTripId: (tripId: string | null) => void;
  refreshAll: () => Promise<void>;
  switchScenario: (scenarioId: string) => Promise<void>;
  submitDecision: (
    tripId: string,
    payload: {
      dispatcher_action: DispatcherAction;
      revised_departure?: string | null;
      notes: string;
      dispatcher_name: string;
      expected_version?: number;
    }
  ) => Promise<void>;
  toasts: ToastItem[];
  pushToast: (toast: Omit<ToastItem, "id">) => void;
  dismissToast: (id: string) => void;
}

const FogRouteContext = createContext<FogRouteContextValue | null>(null);

export function FogRouteProvider({ children }: { children: React.ReactNode }) {
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [hubs, setHubs] = useState<LogisticsHub[]>([]);
  const [segments, setSegments] = useState<HighwaySegment[]>([]);
  const [forecasts, setForecasts] = useState<ForecastSnapshot[]>([]);
  const [trips, setTrips] = useState<TripWithAssessment[]>([]);
  const [decisions, setDecisions] = useState<DispatchDecision[]>([]);
  const [settings, setSettings] = useState<SettingsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedTripId, setSelectedTripId] = useState<string | null>(null);
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const pushToast = useCallback(
    (toast: Omit<ToastItem, "id">) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setToasts((prev) => [...prev, { ...toast, id }]);
      setTimeout(() => {
        dismissToast(id);
      }, 5000);
    },
    [dismissToast]
  );

  const refreshAll = useCallback(async () => {
    setRefreshing(true);
    try {
      const [ov, cor, fc, tr, dec, st] = await Promise.all([
        api.getOverview(),
        api.getCorridor(),
        api.getForecasts(),
        api.getTrips(),
        api.getDecisions(),
        api.getSettings(),
      ]);
      setOverview(ov);
      setHubs(cor.hubs);
      setSegments(cor.segments);
      setForecasts(fc.forecasts);
      setTrips(tr.items);
      setDecisions(dec.decisions);
      setSettings(st);
      setError(null);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to load FogRoute data";
      setError(message);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  const switchScenario = useCallback(
    async (scenarioId: string) => {
      try {
        setRefreshing(true);
        const res = await api.switchScenario(scenarioId);
        await refreshAll();
        pushToast({
          variant: "info",
          title: `Switched to ${res.scenario.name}`,
          description: `Loaded ${res.forecasts_loaded} segment forecast windows and recalculated corridor risk.`,
        });
      } catch (err) {
        pushToast({
          variant: "error",
          title: "Scenario switch failed",
          description: err instanceof Error ? err.message : "Unexpected error",
        });
        setRefreshing(false);
      }
    },
    [pushToast, refreshAll]
  );

  const submitDecision = useCallback(
    async (
      tripId: string,
      payload: {
        dispatcher_action: DispatcherAction;
        revised_departure?: string | null;
        notes: string;
        dispatcher_name: string;
        expected_version?: number;
      }
    ) => {
      const res = await api.submitDecision(tripId, payload);
      await refreshAll();
      pushToast({
        variant: "success",
        title: `Dispatch decision saved for ${tripId}`,
        description: `Status updated to ${res.trip.status.replaceAll("_", " ")}. Risk score recalculated (${res.assessment.risk_score}/100).`,
      });
    },
    [pushToast, refreshAll]
  );

  return (
    <FogRouteContext.Provider
      value={{
        overview,
        hubs,
        segments,
        forecasts,
        trips,
        decisions,
        settings,
        loading,
        refreshing,
        error,
        selectedTripId,
        setSelectedTripId,
        refreshAll,
        switchScenario,
        submitDecision,
        toasts,
        pushToast,
        dismissToast,
      }}
    >
      {children}
    </FogRouteContext.Provider>
  );
}

export function useFogRoute() {
  const ctx = useContext(FogRouteContext);
  if (!ctx) throw new Error("useFogRoute must be used inside FogRouteProvider");
  return ctx;
}
