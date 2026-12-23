export type UserRole = "citizen" | "admin";

export type ComplaintCategory =
  | "road_damage"
  | "garbage"
  | "water_leakage"
  | "street_infrastructure"
  | "other";

export type ComplaintStatus = "pending" | "in_progress" | "resolved" | "rejected";

export type PriorityLevel = "Low" | "Medium" | "High" | "Critical";

export interface UserResponse {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserResponse;
}

export interface LocationSchema {
  address?: string | null;
  ward?: string | null;
  city: string;
  latitude?: number | null;
  longitude?: number | null;
}

export interface AISummary {
  detected_category?: ComplaintCategory | null;
  top_confidence?: number | null;
  detection_count: number;
  labels: string[];
  skipped_tasks: Record<string, string>;
}

export interface ComplaintResponse {
  id: string;
  user_id: string;
  title: string;
  description: string;
  category: ComplaintCategory;
  status: ComplaintStatus;
  priority: PriorityLevel;
  priority_source: string;
  priority_reasons: string[];
  location: LocationSchema;
  image_path?: string | null;
  ai_prediction_id?: string | null;
  ai_summary?: AISummary | null;
  resolution_note?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ComplaintListResponse {
  total: number;
  skip: intNumber;
  limit: number;
  items: ComplaintResponse[];
}

type intNumber = number;

export interface DetectionBox {
  task: string;
  civic_category: ComplaintCategory;
  class_id: number;
  class_name: string;
  display_label: string;
  confidence: number;
  bbox_xyxy: [number, number, number, number];
  bbox_xywh_norm: [number, number, number, number];
}

export interface AIDetectResponse {
  ok: boolean;
  prediction_id?: string | null;
  image_size?: { width: number; height: number } | null;
  detected_category?: ComplaintCategory | null;
  top_confidence?: number | null;
  detection_count: number;
  detections: DetectionBox[];
  available_models: string[];
  skipped_tasks: Record<string, string>;
  created_at?: string | null;
}

export interface AIModelsStatusResponse {
  device: string;
  loaded_models: Record<string, { path: string; classes: string[] }>;
  unavailable_models: Record<string, string>;
}

export interface PriorityPredictResponse {
  priority: PriorityLevel;
  score: number;
  mode: "ml_model" | "rule_based_fallback";
  reasons: string[];
}

export interface NotificationResponse {
  id: string;
  user_id: string;
  complaint_id?: string | null;
  type: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface PublicStatsResponse {
  total_complaints: number;
  pending_count: number;
  in_progress_count: number;
  resolved_count: number;
  rejected_count: number;
  category_counts: Record<ComplaintCategory, number>;
  total_ai_predictions: number;
  loaded_models: string[];
  unavailable_models: Record<string, string>;
  priority_mode: string;
}

export interface HealthResponse {
  status: string;
  mongodb_connected: boolean;
  loaded_models: string[];
  unavailable_models: Record<string, string>;
  priority_mode: string;
}
