export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  is_email_verified: boolean;
  avatar_url?: string | null;
  created_at: string;
}

export interface AdminUserItem extends User {
  organization_id: string | null;
  organization_name: string | null;
  sessions_count: number;
  last_login_at: string | null;
  updated_at: string;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  is_active: boolean;
  settings: Record<string, unknown>;
  created_at: string;
}

export interface PublicConfig {
  app_name: string;
  company_name: string;
  version: string;
  payment_enabled: boolean;
  payment_provider: string | null;
  defaults: {
    llm_provider: string;
    stt_provider: string;
    tts_provider: string;
    search_provider: string;
    embedding_provider: string;
  };
  enabled_optional_providers: Record<string, boolean>;
}

export interface AgentConfiguration {
  system_prompt: string;
  welcome_message: string;
  conversation_rules: string;
  llm_provider: string;
  llm_model: string;
  stt_provider: string;
  tts_provider: string;
  stt_fallback_providers?: string[];
  llm_fallback_providers?: string[];
  tts_fallback_providers?: string[];
  provider_timeout_seconds?: number;
  voice_id: string;
  speech_speed: number;
  temperature: number;
  max_tokens: number;
  max_response_duration_seconds: number;
  interruption_enabled: boolean;
  silence_timeout_seconds: number;
  enable_web_search: boolean;
  enable_recording: boolean;
  knowledge_base_ids: string[];
  enabled_tool_ids: string[];
}

export interface Agent {
  id: string;
  organization_id: string;
  name: string;
  description: string;
  language: string;
  is_active: boolean;
  configuration: AgentConfiguration | null;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeBase {
  id: string;
  organization_id: string;
  agent_id: string | null;
  name: string;
  description: string;
  visibility: string;
  document_count: number;
  created_at: string;
}

export interface KBDocument {
  id: string;
  knowledge_base_id: string;
  filename: string;
  file_type: string;
  file_size_bytes: number;
  status: string;
  chunk_count: number;
  error_message: string | null;
  created_at: string;
}

export interface SearchCitation {
  chunk_id: string;
  document_id: string;
  filename: string;
  score: number;
  content: string;
}

export interface ConversationMessage {
  id: string;
  role: string;
  content: string;
  is_interrupted: boolean;
  stt_latency_ms: number | null;
  llm_ttft_ms: number | null;
  tts_ttfb_ms: number | null;
  total_latency_ms: number | null;
  citations: SearchCitation[];
  tool_calls: Record<string, unknown>[];
  created_at: string;
}

export interface Conversation {
  id: string;
  organization_id: string;
  agent_id: string | null;
  status: string;
  channel: string;
  started_at: string;
  ended_at: string | null;
  duration_seconds: number | null;
  llm_provider: string | null;
  stt_provider: string | null;
  tts_provider: string | null;
  avg_stt_latency_ms: number | null;
  avg_llm_ttft_ms: number | null;
  avg_tts_ttfb_ms: number | null;
  avg_total_latency_ms: number | null;
  tokens_used: number | null;
  recording_consent: boolean;
  error_message: string | null;
  messages?: ConversationMessage[];
}

export interface AnalyticsOverview {
  total_agents: number;
  active_agents: number;
  total_conversations: number;
  total_voice_minutes: number;
  avg_conversation_duration_seconds: number | null;
  avg_response_latency_ms: number | null;
  total_tokens_used: number;
  error_rate_percent: number;
  completion_rate_percent: number;
  recent_conversations: Conversation[];
}

export interface ApiKeyItem {
  id: string;
  name: string;
  key_prefix: string;
  scopes: string[];
  rate_limit_per_minute: number;
  usage_count: number;
  last_used_at: string | null;
  expires_at: string | null;
  revoked_at: string | null;
  created_at: string;
  api_key?: string;
}

export interface IntegrationItem {
  id: string;
  name: string;
  connector_type: string;
  is_enabled: boolean;
  config: Record<string, unknown>;
  has_credentials: boolean;
  created_at: string;
}

export interface ProviderHealth {
  name: string;
  category: string;
  enabled: boolean;
  healthy: boolean;
  is_paid: boolean;
  message: string;
}

export interface TeamMember {
  id: string;
  user_id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  joined_at: string;
}

export interface BillingPlan {
  code: string;
  name: string;
  amount_minor: number;
  currency: string;
  monthly_minute_limit: number;
  max_agents: number;
}
