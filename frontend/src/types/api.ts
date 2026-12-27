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
  image_sha256?: string | null;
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
  needs_human_confirmation?: boolean;
  confirmation_reason?: string | null;
  inference_ms?: number | null;
  exif_gps?: { latitude: number; longitude: number } | null;
  created_at?: string | null;
}

export interface NearbyComplaintSummary {
  id: string;
  category: ComplaintCategory;
  status: ComplaintStatus;
  priority: PriorityLevel;
  distance_m: number;
  ward?: string | null;
  city: string;
  created_at: string;
}

export interface NearbyComplaintsResponse {
  radius_km: number;
  nearby_open_count: number;
  same_category_open_count: number;
  items: NearbyComplaintSummary[];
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

export type AssistantLanguage = "en" | "gu" | "hi";

export interface GenAISourceRef {
  source_file: string;
  section_title: string;
  score: number;
  excerpt: string;
}

export interface TrackedComplaintCard {
  id: string;
  title: string;
  category: ComplaintCategory;
  status: ComplaintStatus;
  priority: PriorityLevel;
  ward?: string | null;
  city: string;
  resolution_note?: string | null;
  officially_resolved: boolean;
  updated_at?: string | null;
}

export interface GenAIChatResponse {
  answer: string;
  language: AssistantLanguage;
  provider: string;
  model: string;
  information_available: boolean;
  sources: GenAISourceRef[];
  tracked_complaints: TrackedComplaintCard[];
  privacy_blocked: boolean;
  created_at: string;
}

export interface ComplaintDraftResponse {
  title: string;
  description: string;
  category: ComplaintCategory;
  location_hint?: string | null;
  evidence_tips: string[];
  language: AssistantLanguage;
  provider: string;
  model: string;
  sources: GenAISourceRef[];
}

export interface ChatMessageRecord {
  id: string;
  role: "user" | "assistant";
  content: string;
  language: AssistantLanguage;
  sources: GenAISourceRef[];
  tracked_complaints: TrackedComplaintCard[];
  created_at: string;
}

export interface GenAIStatusResponse {
  llm_configured: boolean;
  llm_provider?: string | null;
  llm_model?: string | null;
  status_message: string;
  rag_ready: boolean;
  rag_index_type?: string | null;
  rag_embedding_mode?: string | null;
  chunk_count: number;
  knowledge_sources: string[];
}
