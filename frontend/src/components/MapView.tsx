import { useEffect, useRef } from "react";
import L from "leaflet";
import type { ClusterSummary } from "../types";

const STATUS_COLOR: Record<string, string> = {
  Corroborated: "#34D399",
  Unverified: "#FBBF24",
  Conflicting: "#F43F5E",
  Outdated: "#8B5CF6",
};

export function MapView({
  clusters,
  onSelectCluster,
}: {
  clusters: ClusterSummary[];
  onSelectCluster: (id: number) => void;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current, {
      center: [13.02, 80.2],
      zoom: 11,
      zoomControl: true,
    });
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 18,
    }).addTo(map);
    layerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      layerRef.current = null;
    };
  }, []);

  useEffect(() => {
    const group = layerRef.current;
    if (!group) return;
    group.clearLayers();

    clusters.forEach((c) => {
      if (c.primary_lat == null || c.primary_lon == null) return;
      const color = STATUS_COLOR[c.status] ?? "#22D3EE";
      const radius = Math.min(18, 7 + Math.sqrt(c.total_reports) * 1.6);

      const marker = L.circleMarker([c.primary_lat, c.primary_lon], {
        radius,
        color,
        weight: 2,
        fillColor: color,
        fillOpacity: 0.45,
      });

      const popupDiv = document.createElement("div");
      popupDiv.className = "space-y-1 text-xs";
      popupDiv.innerHTML = `
        <div style="font-weight:600;color:#fff;margin-bottom:2px;">${c.title}</div>
        <div style="color:#22D3EE;font-family:monospace;">${c.dna_fingerprint}</div>
        <div style="color:rgba(255,255,255,0.85);">Status: <b>${c.status}</b> &bull; Signal: <b>${c.action_signal}</b></div>
        <div style="color:rgba(255,255,255,0.7);">${c.total_reports} report(s) &rarr; ${c.independent_sources} source(s)</div>
      `;
      const btn = document.createElement("button");
      btn.textContent = "Open details →";
      btn.style.cssText =
        "margin-top:6px;background:#FF7A1A;color:#0B1B3A;border:none;border-radius:6px;padding:4px 8px;font-weight:600;cursor:pointer;";
      btn.onclick = () => onSelectCluster(c.id);
      popupDiv.appendChild(btn);

      marker.bindPopup(popupDiv);
      marker.addTo(group);
    });
  }, [clusters, onSelectCluster]);

  return (
    <div className="overflow-hidden rounded-2xl border border-white/10 bg-[#152C57]">
      <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-white/80">
          Geospatial Verification Map
        </h2>
        <span className="text-[11px] text-white/55">OpenStreetMap &bull; Circle size = report volume</span>
      </div>
      <div ref={containerRef} className="h-72 w-full sm:h-80" />
    </div>
  );
}
