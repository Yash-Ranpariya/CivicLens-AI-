import { useEffect, useRef } from "react";
import L from "leaflet";
import type { ComplaintResponse, ComplaintStatus } from "../../types/api";
import { CATEGORY_LABELS, STATUS_LABELS } from "../../lib/format";

const DEFAULT_CENTER: [number, number] = [18.5204, 73.8567]; // Pune reference center when no marker bounds exist

const STATUS_HEX: Record<ComplaintStatus, string> = {
  pending: "#C28A32",
  in_progress: "#53665A",
  resolved: "#477B5C",
  rejected: "#B94B43",
};

export function ComplaintMap({
  complaints,
  selectedId,
  onSelectComplaint,
  pickLocation,
  onPickLocation,
  heightClass = "h-[360px] sm:h-[460px]",
}: {
  complaints?: ComplaintResponse[];
  selectedId?: string | null;
  onSelectComplaint?: (complaint: ComplaintResponse) => void;
  pickLocation?: { lat: number; lng: number } | null;
  onPickLocation?: (coords: { lat: number; lng: number }) => void;
  heightClass?: string;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: DEFAULT_CENTER,
      zoom: 12,
      scrollWheelZoom: true,
    });

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);

    const group = L.layerGroup().addTo(map);
    mapRef.current = map;
    layerRef.current = group;

    const timer = setTimeout(() => {
      map.invalidateSize();
    }, 150);

    return () => {
      clearTimeout(timer);
      map.remove();
      mapRef.current = null;
      layerRef.current = null;
    };
  }, []);

  // Optional location picker click handler
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !onPickLocation) return;

    const handler = (e: L.LeafletMouseEvent) => {
      onPickLocation({
        lat: Number(e.latlng.lat.toFixed(6)),
        lng: Number(e.latlng.lng.toFixed(6)),
      });
    };
    map.on("click", handler);
    return () => {
      map.off("click", handler);
    };
  }, [onPickLocation]);

  // Render markers from REAL complaints or picked coordinates
  useEffect(() => {
    const map = mapRef.current;
    const group = layerRef.current;
    if (!map || !group) return;

    group.clearLayers();
    const bounds: [number, number][] = [];

    if (pickLocation) {
      const marker = L.circleMarker([pickLocation.lat, pickLocation.lng], {
        radius: 9,
        color: "#202A27",
        weight: 2,
        fillColor: "#D9A441",
        fillOpacity: 0.95,
      });
      marker.bindTooltip("Selected issue location", { direction: "top" });
      marker.addTo(group);
      map.setView([pickLocation.lat, pickLocation.lng], Math.max(map.getZoom(), 14));
      return;
    }

    const withCoords = (complaints || []).filter(
      (c) =>
        typeof c.location?.latitude === "number" &&
        typeof c.location?.longitude === "number"
    );

    for (const c of withCoords) {
      const lat = c.location.latitude as number;
      const lng = c.location.longitude as number;
      bounds.push([lat, lng]);
      const isSelected = c.id === selectedId;
      const marker = L.circleMarker([lat, lng], {
        radius: isSelected ? 10 : 7,
        color: isSelected ? "#202A27" : "#FFFFFF",
        weight: isSelected ? 2.5 : 1.5,
        fillColor: STATUS_HEX[c.status],
        fillOpacity: 0.92,
      });

      marker.bindTooltip(
        `<div style="font-family:Inter,sans-serif;font-size:12px;">
          <strong>${c.title.replace(/</g, "&lt;")}</strong><br/>
          ${CATEGORY_LABELS[c.category]} · ${STATUS_LABELS[c.status]}
        </div>`,
        { direction: "top" }
      );

      if (onSelectComplaint) {
        marker.on("click", () => onSelectComplaint(c));
      }
      marker.addTo(group);
    }

    if (bounds.length === 1) {
      map.setView(bounds[0], 14);
    } else if (bounds.length > 1 && !selectedId) {
      map.fitBounds(bounds, { padding: [36, 36], maxZoom: 15 });
    }
  }, [complaints, selectedId, pickLocation, onSelectComplaint]);

  return (
    <div className={`w-full ${heightClass} rounded-lg border border-[#E5E5DF] overflow-hidden relative`}>
      <div ref={containerRef} className="w-full h-full" />
    </div>
  );
}
