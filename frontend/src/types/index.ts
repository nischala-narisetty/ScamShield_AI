export type RiskLevel = "LOW RISK" | "SUSPICIOUS" | "HIGH RISK";
export type LanguageOption = "auto" | "en" | "te" | "roman-te" | "code-mixed";

export interface IndicatorEvidence {
  phrase: string;
  category: string;
  tactic: string;
  severity: "low" | "medium" | "high";
  reason: string;
  reason_te?: string | null;
}

export interface URLSummary {
  original_url: string;
  actual_domain: string;
  risk_level: RiskLevel;
  risk_score: number;
  reputation_status: string;
  suspicious_indicators: string[];
}

export interface MessageAnalyzeResponse {
  scan_id?: string | null;
  classification: string;
  risk_level: RiskLevel;
  risk_score: number;
  confidence?: number | null;
  detected_language: string;
  language_code: string;
  language_confidence: number;
  scam_category: string;
  detected_categories: string[];
  tactics: string[];
  indicators: IndicatorEvidence[];
  extracted_urls: URLSummary[];
  impersonated_brands: string[];
  explanation: string;
  explanation_te: string;
  recommended_action: string;
  recommended_action_te: string;
  model_version: string;
  analysis_mode: string;
  saved_to_history: boolean;
  disclaimer: string;
  metadata?: Record<string, unknown>;
}

export interface URLIndicator {
  code: string;
  label: string;
  severity: "low" | "medium" | "high";
  detail: string;
}

export interface URLAnalyzeResponse {
  scan_id?: string | null;
  original_url: string;
  normalized_url: string;
  scheme: string;
  hostname: string;
  subdomain: string;
  actual_domain: string;
  tld: string;
  port?: number | null;
  is_https: boolean;
  https_note: string;
  is_shortener: boolean;
  is_ip_address: boolean;
  risk_level: RiskLevel;
  risk_score: number;
  reputation_status: string;
  reputation_provider: string;
  reputation_details?: string | null;
  impersonated_brands: string[];
  suspicious_indicators: string[];
  indicator_details: URLIndicator[];
  explanation: string;
  explanation_te: string;
  recommended_action: string;
  recommended_action_te: string;
  saved_to_history: boolean;
  disclaimer: string;
  metadata?: Record<string, unknown>;
}

export interface CombinedAnalyzeResponse {
  scan_id?: string | null;
  overall_risk: RiskLevel;
  overall_score: number;
  message_analysis: MessageAnalyzeResponse;
  url_analysis?: URLAnalyzeResponse | null;
  combined_tactics: string[];
  evidence_summary: string[];
  explanation: string;
  explanation_te: string;
  recommended_action: string;
  recommended_action_te: string;
  high_risk_warning: boolean;
  saved_to_history: boolean;
  disclaimer: string;
}

export interface ChatResponse {
  assistant_response: string;
  language: string;
  response_type: "llm" | "local-safety-fallback" | string;
  model_used: string;
  session_id?: string | null;
  structured_link_report?: URLAnalyzeResponse | null;
  safety_tips: string[];
  disclaimer: string;
}

export interface Profile {
  id: string;
  email?: string | null;
  full_name: string;
  avatar_url?: string | null;
  preferred_language: LanguageOption;
  age_range?: string | null;
  occupation_category?: string | null;
  theme: "dark" | "light" | "system";
  store_raw_messages: boolean;
  email_notifications: boolean;
  safety_alerts: boolean;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface ScanRecord {
  id: string;
  user_id: string;
  scan_type: "message" | "url" | "combined";
  message_text?: string | null;
  url?: string | null;
  raw_content_stored: boolean;
  detected_language: string;
  classification: string;
  risk_level: RiskLevel;
  risk_score: number;
  model_confidence?: number | null;
  scam_category: string;
  detected_tactics: string[];
  indicators: IndicatorEvidence[];
  explanation: string;
  explanation_te?: string | null;
  recommended_action: string;
  recommended_action_te?: string | null;
  model_version: string;
  metadata?: Record<string, unknown>;
  created_at: string;
}

export interface SavedReport {
  id: string;
  user_id: string;
  scan_id: string;
  report_title: string;
  notes?: string | null;
  created_at: string;
  scans?: ScanRecord | null;
}

export interface ChatSession {
  id: string;
  user_id: string;
  title: string;
  mode: "safety" | "link";
  created_at: string;
  updated_at: string;
}

export interface ChatMessageRecord {
  id: string;
  session_id: string;
  user_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  response_type?: string | null;
  created_at: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  ml_model_available: boolean;
  model_version: string;
  analysis_mode: string;
  model_metadata?: Record<string, unknown> | null;
  integrations: {
    supabase_configured: boolean;
    google_safe_browsing_configured: boolean;
    llm_configured: boolean;
    transformer_enabled: boolean;
  };
}
