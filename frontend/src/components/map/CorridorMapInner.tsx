"use client";

import React, { useEffect, useRef } from "react";
import L from "leaflet";
import { SEVERITY_HEX, formatVisibility } from "@/lib/format";
import type {
  ForecastSnapshot,
  HighwaySegment,
  LogisticsHub,
  TripWithAssessment,
} from "@/lib/types";

interface CorridorMapInnerProps {
  hubs: LogisticsHub[];
  segments: HighwaySegment[];
  forecasts: ForecastSnapshot[];
  trips: TripWithAssessment[];
  selectedSegmentId: string | null;
  onSelectSegment: (segmentId: string) => void;
  selectedTrip: TripWithAssessment | null;
}

function escapeHtml(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export default function CorridorMapInner({
  hubs,
  segments,
  forecasts,
  trips,
  selectedSegmentId,
  onSelectSegment,
  selectedTrip,
}: CorridorMapInnerProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);
  const onSelectRef = useRef(onSelectSegment);
  onSelectRef.current = onSelectSegment;

  // Initialize Leaflet map once per mounted DOM element, with strict cleanup for React 18 StrictMode & HMR
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const leafletEl = el as HTMLDivElement & { _leaflet_id?: number };
    if (leafletEl._leaflet_id) {
      delete leafletEl._leaflet_id;
    }

    const map = L.map(el, {
      center: [27.55, 78.75],
      zoom: 7,
      scrollWheelZoom: true,
    });

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);

    const layerGroup = L.layerGroup().addTo(map);
    mapRef.current = map;
    layerGroupRef.current = layerGroup;

    return () => {
      layerGroup.clearLayers();
      map.remove();
      mapRef.current = null;
      layerGroupRef.current = null;
      if (leafletEl._leaflet_id) {
        delete leafletEl._leaflet_id;
      }
    };
  }, []);

  // Re-render corridor segments, fog risk colors, and hub markers whenever telemetry or selection changes
  useEffect(() => {
    const layerGroup = layerGroupRef.current;
    if (!layerGroup) return;

    layerGroup.clearLayers();

    const worstForecastBySegment = new Map<string, ForecastSnapshot>();
    for (const fc of forecasts) {
      const cur = worstForecastBySegment.get(fc.segment_id);
      if (!cur || fc.visibility_m < cur.visibility_m) {
        worstForecastBySegment.set(fc.segment_id, fc);
      }
    }

    const selectedRouteIds = new Set(selectedTrip?.trip.segment_ids || []);

    for (const seg of segments) {
      const worst = worstForecastBySegment.get(seg.segment_id);
      const color = worst ? SEVERITY_HEX[worst.fog_severity] : "#64748B";
      const isSelectedSeg = seg.segment_id === selectedSegmentId;
      const isOnTrip = selectedRouteIds.has(seg.segment_id);
      const affectedCount = trips.filter((t) =>
        t.trip.segment_ids.includes(seg.segment_id)
      ).length;

      const latLngs = seg.coordinates.map(
        (c) => [c.lat, c.lng] as [number, number]
      );

      const polyline = L.polyline(latLngs, {
        color,
        weight: isSelectedSeg || isOnTrip ? 8 : seg.is_alternative ? 4 : 6,
        opacity: seg.is_alternative
          ? 0.75
          : isOnTrip || !selectedTrip
          ? 0.92
          : 0.45,
        dashArray: seg.is_alternative ? "8 6" : undefined,
      });

      const popupHtml = `
        <div style="min-width:220px;font-size:12px;line-height:1.45;">
          <p style="font-weight:700;color:#0f172a;margin:0 0 4px 0;">
            ${escapeHtml(seg.segment_id)}: ${escapeHtml(seg.name)}
          </p>
          <p style="color:#475569;margin:0 0 2px 0;">
            Worst forecast visibility: <strong>${escapeHtml(
              formatVisibility(worst?.visibility_m)
            )}</strong> (${escapeHtml(worst?.fog_severity ?? "UNKNOWN")})
          </p>
          <p style="color:#475569;margin:0 0 4px 0;">
            Trips traversing segment: <strong>${affectedCount}</strong>
          </p>
          <p style="color:#64748b;margin:0;">
            ${escapeHtml(worst?.advisory_text || "")}
          </p>
        </div>
      `;

      polyline.bindPopup(popupHtml);
      polyline.on("click", () => {
        onSelectRef.current(seg.segment_id);
      });
      polyline.addTo(layerGroup);
    }

    for (const hub of hubs) {
      const marker = L.circleMarker([hub.lat, hub.lng], {
        radius: 7,
        color: "#0F172A",
        weight: 2,
        fillColor: "#38BDF8",
        fillOpacity: 1,
      });

      marker.bindPopup(`
        <div style="font-size:12px;line-height:1.45;">
          <p style="font-weight:700;color:#0f172a;margin:0 0 2px 0;">${escapeHtml(
            hub.name
          )}</p>
          <p style="color:#475569;margin:0;">Code: ${escapeHtml(
            hub.code
          )} (${escapeHtml(hub.city)})</p>
        </div>
      `);
      marker.addTo(layerGroup);
    }
  }, [hubs, segments, forecasts, trips, selectedSegmentId, selectedTrip]);

  return (
    <div
      ref={containerRef}
      aria-label="Interactive NH19 corridor risk map"
      className="h-[460px] w-full rounded-xl border border-slate-200 sm:h-[540px]"
    />
  );
}
