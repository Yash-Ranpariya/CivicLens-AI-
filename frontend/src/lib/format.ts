import type { ComplaintCategory, ComplaintStatus, PriorityLevel } from "../types/api";

export const CATEGORY_LABELS: Record<ComplaintCategory, string> = {
  road_damage: "Road Damage",
  garbage: "Solid Waste & Garbage",
  water_leakage: "Water Leakage",
  street_infrastructure: "Street Infrastructure",
  other: "General Civic Issue",
};

export const STATUS_LABELS: Record<ComplaintStatus, string> = {
  pending: "Pending Review",
  in_progress: "In Progress",
  resolved: "Resolved",
  rejected: "Closed / Rejected",
};

export const PRIORITY_ORDER: Record<PriorityLevel, number> = {
  Critical: 4,
  High: 3,
  Medium: 2,
  Low: 1,
};

export const MODEL_TASK_LABELS: Record<string, string> = {
  pothole: "Road Surface & Potholes (YOLOv11n)",
  garbage: "Municipal Waste & Litter (YOLOv11n)",
  water_leakage: "Water Pipe & Surface Leakage (YOLOv11n)",
};

export function formatDateTime(iso: string): string {
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(dt);
}

export function formatShortDate(iso: string): string {
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
  }).format(dt);
}

export function formatConfidence(conf?: number | null): string {
  if (conf === null || conf === undefined) return "—";
  return `${Math.round(conf * 1000) / 10}%`;
}

export function resolveUploadUrl(imagePath?: string | null): string | null {
  if (!imagePath) return null;
  const normalized = imagePath.replace(/\\/g, "/").replace(/^\/+/, "");
  const base = (import.meta.env.VITE_API_BASE_URL as string | undefined) || "";
  if (normalized.startsWith("http://") || normalized.startsWith("https://")) {
    return normalized;
  }
  return `${base}/${normalized}`;
}
