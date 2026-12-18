import type {
  DeadlineStatus,
  FogSeverity,
  RecommendationAction,
  RiskLevel,
  TripStatus,
} from "./types";

export function formatISTTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleTimeString("en-IN", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  });
}

export function formatISTDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return (
    d.toLocaleString("en-IN", {
      timeZone: "Asia/Kolkata",
      day: "2-digit",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
      hour12: true,
    }) + " IST"
  );
}

export function toISTInputValue(iso: string | null | undefined): string {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(d);
  const get = (type: string) => parts.find((p) => p.type === type)?.value ?? "00";
  const hr = get("hour") === "24" ? "00" : get("hour");
  return `${get("year")}-${get("month")}-${get("day")}T${hr}:${get("minute")}`;
}

export function formatDuration(minutes: number): string {
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  if (h === 0) return `${m}m`;
  if (m === 0) return `${h}h`;
  return `${h}h ${m}m`;
}

export function formatVisibility(meters: number | null | undefined): string {
  if (meters === null || meters === undefined) return "Unavailable";
  if (meters >= 1000) return `${(meters / 1000).toFixed(1)} km`;
  return `${meters} m`;
}

export const RISK_BADGE_STYLES: Record<RiskLevel, string> = {
  CRITICAL: "bg-red-100 text-red-800 border-red-300",
  HIGH: "bg-orange-100 text-orange-800 border-orange-300",
  MODERATE: "bg-amber-100 text-amber-800 border-amber-300",
  LOW: "bg-emerald-100 text-emerald-800 border-emerald-300",
};

export const RISK_HEX: Record<RiskLevel, string> = {
  CRITICAL: "#DC2626",
  HIGH: "#EA580C",
  MODERATE: "#D97706",
  LOW: "#059669",
};

export const SEVERITY_HEX: Record<FogSeverity, string> = {
  VERY_DENSE: "#DC2626",
  DENSE: "#EA580C",
  MODERATE: "#D97706",
  SHALLOW: "#0EA5E9",
  NONE: "#10B981",
};

export const STATUS_LABELS: Record<TripStatus, string> = {
  PLANNED: "Planned",
  FLAGGED: "Flagged",
  APPROVED_TO_DEPART: "Cleared",
  DELAYED: "Delayed",
  ALTERNATIVE_ASSIGNED: "Alt Route",
  MANUAL_REVIEW: "Manual Review",
};

export const STATUS_STYLES: Record<TripStatus, string> = {
  PLANNED: "bg-slate-100 text-slate-700 border-slate-300",
  FLAGGED: "bg-orange-50 text-orange-800 border-orange-300",
  APPROVED_TO_DEPART: "bg-emerald-50 text-emerald-800 border-emerald-300",
  DELAYED: "bg-amber-50 text-amber-800 border-amber-300",
  ALTERNATIVE_ASSIGNED: "bg-sky-50 text-sky-800 border-sky-300",
  MANUAL_REVIEW: "bg-red-50 text-red-800 border-red-300",
};

export const DEADLINE_STYLES: Record<DeadlineStatus, string> = {
  ON_TIME: "bg-emerald-50 text-emerald-700 border-emerald-200",
  TIGHT: "bg-amber-50 text-amber-700 border-amber-200",
  AT_RISK: "bg-orange-100 text-orange-800 border-orange-300",
  MISSED: "bg-red-100 text-red-800 border-red-300",
};

export const RECOMMENDATION_STYLES: Record<RecommendationAction, string> = {
  "DEPART AS SCHEDULED": "bg-emerald-50 text-emerald-800 border-emerald-300",
  "DELAY AND REASSESS": "bg-amber-50 text-amber-800 border-amber-300",
  "CONSIDER ALTERNATIVE ROUTE": "bg-sky-50 text-sky-800 border-sky-300",
  "MANUAL SAFETY REVIEW REQUIRED": "bg-red-50 text-red-800 border-red-300",
};
