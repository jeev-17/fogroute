"use client";

import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { RISK_HEX, formatISTTime } from "@/lib/format";
import type { ForecastSnapshot, RiskLevel } from "@/lib/types";

export function RiskDistributionChart({
  data,
}: {
  data: { level: RiskLevel; count: number }[];
}) {
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
          <XAxis
            dataKey="level"
            tick={{ fill: "#475569", fontSize: 12, fontWeight: 600 }}
            axisLine={{ stroke: "#CBD5E1" }}
            tickLine={false}
          />
          <YAxis
            allowDecimals={false}
            tick={{ fill: "#64748B", fontSize: 12 }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#0F172A",
              border: "none",
              borderRadius: "8px",
              color: "#F8FAFC",
              fontSize: "12px",
            }}
          />
          <Bar dataKey="count" name="Trips" radius={[6, 6, 0, 0]} maxBarSize={56}>
            {data.map((entry) => (
              <Cell key={entry.level} fill={RISK_HEX[entry.level]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function VisibilityTimelineChart({
  forecasts,
  safeThresholdM,
  denseThresholdM,
}: {
  forecasts: ForecastSnapshot[];
  safeThresholdM: number;
  denseThresholdM: number;
}) {
  // Pivot segment visibility across forecast start times for clean comparison
  const timeBuckets = new Map<string, Record<string, string | number>>();

  const sorted = [...forecasts].sort(
    (a, b) => new Date(a.forecast_start).getTime() - new Date(b.forecast_start).getTime()
  );

  for (const fc of sorted) {
    const key = formatISTTime(fc.forecast_start);
    const existing = timeBuckets.get(key) || { time: key };
    existing[fc.segment_id] = fc.visibility_m;
    timeBuckets.set(key, existing);
  }

  const chartData = Array.from(timeBuckets.values());
  const segmentLines = [
    { id: "SEG-01", color: "#0EA5E9" },
    { id: "SEG-02", color: "#F59E0B" },
    { id: "SEG-03", color: "#DC2626" },
    { id: "SEG-04", color: "#EA580C" },
    { id: "SEG-05", color: "#8B5CF6" },
    { id: "SEG-06", color: "#10B981" },
  ];

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
          <XAxis dataKey="time" tick={{ fill: "#475569", fontSize: 11 }} />
          <YAxis
            tick={{ fill: "#475569", fontSize: 11 }}
            label={{
              value: "Visibility (m)",
              angle: -90,
              position: "insideLeft",
              style: { fill: "#64748B", fontSize: 11 },
            }}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#0F172A",
              border: "none",
              borderRadius: "8px",
              color: "#F8FAFC",
              fontSize: "12px",
            }}
          />
          <Legend wrapperStyle={{ fontSize: "11px" }} />
          <ReferenceLine
            y={safeThresholdM}
            stroke="#D97706"
            strokeDasharray="4 4"
            label={{ value: `Safe (${safeThresholdM}m)`, fill: "#B45309", fontSize: 10 }}
          />
          <ReferenceLine
            y={denseThresholdM}
            stroke="#DC2626"
            strokeDasharray="4 4"
            label={{ value: `Dense (${denseThresholdM}m)`, fill: "#B91C1C", fontSize: 10 }}
          />
          {segmentLines.map((line) => (
            <Line
              key={line.id}
              type="monotone"
              dataKey={line.id}
              stroke={line.color}
              strokeWidth={2}
              dot={{ r: 3 }}
              connectNulls
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
