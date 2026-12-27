import type {
  AIDetectResponse,
  AIModelsStatusResponse,
  AssistantLanguage,
  ChatMessageRecord,
  ComplaintCategory,
  ComplaintDraftResponse,
  ComplaintListResponse,
  ComplaintResponse,
  ComplaintStatus,
  GenAIChatResponse,
  GenAIStatusResponse,
  HealthResponse,
  LocationSchema,
  NearbyComplaintsResponse,
  NotificationResponse,
  PriorityLevel,
  PriorityPredictResponse,
  PublicStatsResponse,
  TokenResponse,
  UserResponse,
  UserRole,
} from "../types/api";

const TOKEN_KEY = "civiclens_access_token";
const API_BASE = ((import.meta.env.VITE_API_BASE_URL as string | undefined) || "").replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}, auth = true): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (auth) {
    const token = getStoredToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const resp = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!resp.ok) {
    let detail = `Request failed (${resp.status})`;
    try {
      const payload = (await resp.json()) as { detail?: string | Array<{ msg?: string }> };
      if (typeof payload.detail === "string") {
        detail = payload.detail;
      } else if (Array.isArray(payload.detail) && payload.detail[0]?.msg) {
        detail = payload.detail[0].msg;
      }
    } catch {
      // Fallback to status text
    }
    throw new ApiError(detail, resp.status);
  }

  return (await resp.json()) as T;
}

export const api = {
  getHealth: () => request<HealthResponse>("/health", {}, false),
  getPublicStats: () => request<PublicStatsResponse>("/api/public/stats", {}, false),

  register: (payload: {
    email: string;
    full_name: string;
    password: string;
    role: UserRole;
    admin_invite_code?: string;
  }) =>
    request<TokenResponse>(
      "/api/auth/register",
      { method: "POST", body: JSON.stringify(payload) },
      false
    ),

  login: (payload: { email: string; password: string }) =>
    request<TokenResponse>(
      "/api/auth/login",
      { method: "POST", body: JSON.stringify(payload) },
      false
    ),

  getMe: () => request<UserResponse>("/api/auth/me"),

  updateProfile: (payload: { full_name: string }) =>
    request<UserResponse>("/api/auth/me", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  createComplaint: (payload: {
    title: string;
    description: string;
    category: ComplaintCategory;
    location: LocationSchema;
  }) =>
    request<ComplaintResponse>("/api/complaints", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  uploadComplaintImage: (complaintId: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<ComplaintResponse>(`/api/complaints/${complaintId}/image`, {
      method: "POST",
      body: fd,
    });
  },

  listComplaints: (params?: {
    category?: ComplaintCategory;
    status?: ComplaintStatus;
    priority?: PriorityLevel;
    mine_only?: boolean;
    skip?: number;
    limit?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params?.category) qs.set("category", params.category);
    if (params?.status) qs.set("status", params.status);
    if (params?.priority) qs.set("priority", params.priority);
    if (params?.mine_only) qs.set("mine_only", "true");
    if (params?.skip !== undefined) qs.set("skip", String(params.skip));
    if (params?.limit !== undefined) qs.set("limit", String(params.limit));
    const q = qs.toString();
    return request<ComplaintListResponse>(`/api/complaints${q ? `?${q}` : ""}`);
  },

  getComplaint: (id: string) => request<ComplaintResponse>(`/api/complaints/${id}`),

  listNearbyComplaints: (params: {
    latitude: number;
    longitude: number;
    category?: ComplaintCategory;
    radius_km?: number;
  }) => {
    const qs = new URLSearchParams({
      latitude: String(params.latitude),
      longitude: String(params.longitude),
    });
    if (params.category) qs.set("category", params.category);
    if (params.radius_km !== undefined) qs.set("radius_km", String(params.radius_km));
    return request<NearbyComplaintsResponse>(`/api/complaints/nearby?${qs.toString()}`);
  },

  updateComplaintStatus: (
    id: string,
    payload: { status: ComplaintStatus; resolution_note?: string }
  ) =>
    request<ComplaintResponse>(`/api/complaints/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deleteComplaint: (id: string) =>
    request<{ deleted: boolean; id: string }>(`/api/complaints/${id}`, {
      method: "DELETE",
    }),

  getAiModels: () => request<AIModelsStatusResponse>("/api/ai/models"),

  detectImage: (
    file: File,
    opts?: { tasks?: string; conf?: number; complaint_id?: string }
  ) => {
    const fd = new FormData();
    fd.append("file", file);
    const qs = new URLSearchParams();
    if (opts?.tasks) qs.set("tasks", opts.tasks);
    if (opts?.conf !== undefined) qs.set("conf", String(opts.conf));
    if (opts?.complaint_id) qs.set("complaint_id", opts.complaint_id);
    const q = qs.toString();
    return request<AIDetectResponse>(`/api/ai/detect${q ? `?${q}` : ""}`, {
      method: "POST",
      body: fd,
    });
  },

  getPredictionById: (predictionId: string) =>
    request<AIDetectResponse>(`/api/ai/predictions/${predictionId}`),

  predictPriority: (payload: {
    title: string;
    description: string;
    category: ComplaintCategory;
    detected_labels?: string[];
    detection_count?: number;
    top_confidence?: number;
  }) =>
    request<PriorityPredictResponse>("/api/ai/priority", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listNotifications: (unreadOnly = false) =>
    request<NotificationResponse[]>(
      `/api/notifications?unread_only=${unreadOnly ? "true" : "false"}&limit=50`
    ),

  markNotificationRead: (id: string) =>
    request<NotificationResponse>(`/api/notifications/${id}/read`, {
      method: "PATCH",
    }),

  getGenAiStatus: () => request<GenAIStatusResponse>("/api/genai/status", {}, false),

  getGenAiHistory: () => request<ChatMessageRecord[]>("/api/genai/history"),

  clearGenAiHistory: () =>
    request<{ cleared: number }>("/api/genai/history", { method: "DELETE" }),

  genaiChat: (payload: { message: string; language: AssistantLanguage }) =>
    request<GenAIChatResponse>("/api/genai/chat", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  genaiDraftComplaint: (payload: {
    raw_description: string;
    language: AssistantLanguage;
    location_hint?: string;
    category_hint?: ComplaintCategory;
  }) =>
    request<ComplaintDraftResponse>("/api/genai/draft-complaint", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
