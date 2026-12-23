import type {
  ChatResponse,
  CombinedAnalyzeResponse,
  HealthResponse,
  LanguageOption,
  MessageAnalyzeResponse,
  Profile,
  ScanRecord,
  URLAnalyzeResponse,
} from "@/types";

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    cache: "no-store",
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) {
        detail = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
      }
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => request<HealthResponse>("/api/health"),

  analyzeMessage: (
    payload: { message: string; language: LanguageOption; store_history: boolean },
    token?: string | null
  ) =>
    request<MessageAnalyzeResponse>(
      "/api/analyze-message",
      { method: "POST", body: JSON.stringify(payload) },
      token
    ),

  analyzeUrl: (payload: { url: string; store_history: boolean }, token?: string | null) =>
    request<URLAnalyzeResponse>(
      "/api/analyze-url",
      { method: "POST", body: JSON.stringify(payload) },
      token
    ),

  analyzeCombined: (
    payload: {
      message: string;
      url?: string;
      language: LanguageOption;
      store_history: boolean;
    },
    token?: string | null
  ) =>
    request<CombinedAnalyzeResponse>(
      "/api/analyze-combined",
      { method: "POST", body: JSON.stringify(payload) },
      token
    ),

  chat: (
    payload: {
      message: string;
      language: LanguageOption;
      mode: "safety" | "link";
      scan_context?: Record<string, unknown> | null;
      session_id?: string | null;
    },
    token?: string | null
  ) =>
    request<ChatResponse>(
      "/api/chat",
      { method: "POST", body: JSON.stringify(payload) },
      token
    ),

  getHistory: (token: string, params?: { risk_level?: string; scan_type?: string }) => {
    const qs = new URLSearchParams();
    if (params?.risk_level && params.risk_level !== "ALL") qs.set("risk_level", params.risk_level);
    if (params?.scan_type && params.scan_type !== "ALL") qs.set("scan_type", params.scan_type);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<{ scans: ScanRecord[]; count: number }>(`/api/history${suffix}`, {}, token);
  },

  getScanDetail: (token: string, scanId: string) =>
    request<ScanRecord>(`/api/history/${scanId}`, {}, token),

  deleteScan: (token: string, scanId: string) =>
    request<{ deleted: boolean }>(`/api/history/${scanId}`, { method: "DELETE" }, token),

  deleteAllScans: (token: string) =>
    request<{ deleted_all: boolean }>("/api/history", { method: "DELETE" }, token),

  getProfile: (token: string) => request<Profile>("/api/profile", {}, token),

  updateProfile: (token: string, updates: Partial<Profile>) =>
    request<Profile>(
      "/api/profile",
      { method: "PUT", body: JSON.stringify(updates) },
      token
    ),

  getSavedReports: (token: string) =>
    request<{ reports: import("@/types").SavedReport[]; count: number }>("/api/saved-reports", {}, token),

  saveReport: (token: string, payload: { scan_id: string; report_title: string; notes?: string }) =>
    request<{ id: string }>("/api/saved-reports", { method: "POST", body: JSON.stringify(payload) }, token),

  deleteSavedReport: (token: string, reportId: string) =>
    request<{ deleted: boolean }>(`/api/saved-reports/${reportId}`, { method: "DELETE" }, token),

  getChatHistory: (token: string) =>
    request<{
      session_id: string | null;
      messages: { id: string; role: "user" | "assistant"; content: string; response_type?: string | null; created_at: string }[];
    }>("/api/chat-history", {}, token),

  clearChatHistory: (token: string) =>
    request<{ cleared: boolean }>("/api/chat-history", { method: "DELETE" }, token),

  authRegister: (payload: {
    full_name: string;
    email: string;
    password: string;
    preferred_language: LanguageOption;
    age_range?: string | null;
    occupation_category?: string | null;
  }) =>
    request<{
      access_token: string;
      user: { id: string; email: string; created_at: string };
      profile: Profile;
    }>("/api/auth/register", { method: "POST", body: JSON.stringify(payload) }),

  authLogin: (payload: { email: string; password: string }) =>
    request<{
      access_token: string;
      user: { id: string; email: string; created_at: string };
      profile: Profile;
    }>("/api/auth/login", { method: "POST", body: JSON.stringify(payload) }),

  authLogout: (token: string) =>
    request<{ logged_out: boolean }>("/api/auth/logout", { method: "POST" }, token),

  authMe: (token: string) =>
    request<{ user: { id: string; email: string; created_at: string }; profile: Profile | null }>(
      "/api/auth/me",
      {},
      token
    ),

  submitFeedback: (
    token: string,
    payload: {
      scan_id?: string | null;
      feedback_type: "false_positive" | "false_negative" | "helpful" | "issue" | "other";
      corrected_label?: "scam" | "suspicious" | "legitimate" | null;
      comment?: string;
    }
  ) =>
    request<{ id: string }>("/api/feedback", { method: "POST", body: JSON.stringify(payload) }, token),

  deleteAccount: (token: string) =>
    request<{ deleted: boolean }>("/api/account", { method: "DELETE" }, token),
};
