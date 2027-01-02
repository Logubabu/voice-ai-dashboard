import axios from "axios";
import { apiConfig } from "@/config/api.config";
import type {
  AdminUserItem,
  Agent,
  AnalyticsOverview,
  ApiKeyItem,
  BillingPlan,
  Conversation,
  IntegrationItem,
  KBDocument,
  KnowledgeBase,
  Organization,
  ProviderHealth,
  PublicConfig,
  SearchCitation,
  TeamMember,
  User,
} from "@/types";

let inMemoryAccessToken: string | null = null;

export function getInMemoryAccessToken(): string | null {
  return inMemoryAccessToken;
}

export function setInMemoryAccessToken(token: string | null): void {
  inMemoryAccessToken = token;
}

export const http = axios.create({
  baseURL: apiConfig.baseUrl,
  timeout: apiConfig.timeoutMs,
  withCredentials: true,
});

http.interceptors.request.use((config) => {
  if (inMemoryAccessToken) {
    config.headers.Authorization = `Bearer ${inMemoryAccessToken}`;
  }
  return config;
});

let refreshPromise: Promise<string | null> | null = null;
http.interceptors.response.use(
  (res) => res,
  async (err) => {
    const original = err.config as (typeof err.config & { _retry?: boolean }) | undefined;
    if (err.response?.status === 401 && original && !original._retry && !String(original.url).includes("/auth/")) {
      original._retry = true;
      try {
        if (!refreshPromise) {
          refreshPromise = http
            .post<{ access_token: string }>("/auth/refresh", {})
            .then((r) => {
              setInMemoryAccessToken(r.data.access_token);
              return r.data.access_token;
            })
            .catch(() => null)
            .finally(() => {
              refreshPromise = null;
            });
        }
        const nextToken = await refreshPromise;
        if (nextToken) {
          original.headers.Authorization = `Bearer ${nextToken}`;
          return http(original);
        }
      } catch {
        // fall through
      }
    }
    return Promise.reject(err);
  }
);

export const publicApi = {
  getConfig: async (): Promise<PublicConfig> => (await http.get("/config/public")).data,
  getProviderHealth: async (): Promise<{ providers: ProviderHealth[] }> =>
    (await http.get("/health/providers")).data,
  getProviderUptime: async (): Promise<{
    circuits: Array<{
      category: string;
      provider: string;
      circuit_state: string;
      uptime_pct: number;
      total_attempts: number;
      total_failures: number;
      last_latency_ms: number | null;
      last_error: string | null;
    }>;
    switch_logs: Array<{
      id: string;
      category: string;
      from_provider: string;
      to_provider: string;
      reason: string;
      latency_ms: number | null;
      created_at: string;
    }>;
  }> => (await http.get("/health/providers/uptime")).data,
};

export const authApi = {
  register: async (payload: {
    email: string;
    full_name: string;
    password: string;
    organization_name: string;
  }) => (await http.post("/auth/register", payload)).data,
  login: async (payload: { email: string; password: string }) =>
    (await http.post("/auth/login", payload)).data,
  logout: async () => (await http.post("/auth/logout")).data,
  me: async (): Promise<{ user: User; organization: Organization; role: string }> =>
    (await http.get("/auth/me")).data,
  sessions: async () => (await http.get("/auth/sessions")).data,
  revokeSession: async (id: string) => (await http.delete(`/auth/sessions/${id}`)).data,
};

export const agentApi = {
  list: async (): Promise<Agent[]> => (await http.get("/agents/")).data,
  create: async (payload: Partial<Agent> & { name: string }): Promise<Agent> =>
    (await http.post("/agents/", payload)).data,
  update: async (id: string, payload: Partial<Agent>): Promise<Agent> =>
    (await http.patch(`/agents/${id}`, payload)).data,
  duplicate: async (id: string): Promise<Agent> =>
    (await http.post(`/agents/${id}/duplicate`)).data,
  toggle: async (id: string): Promise<Agent> => (await http.post(`/agents/${id}/toggle`)).data,
  remove: async (id: string) => (await http.delete(`/agents/${id}`)).data,
};

export const kbApi = {
  list: async (): Promise<KnowledgeBase[]> => (await http.get("/knowledge-bases/")).data,
  create: async (payload: { name: string; description: string }): Promise<KnowledgeBase> =>
    (await http.post("/knowledge-bases/", payload)).data,
  remove: async (id: string) => (await http.delete(`/knowledge-bases/${id}`)).data,
  listDocuments: async (kbId: string): Promise<KBDocument[]> =>
    (await http.get(`/knowledge-bases/${kbId}/documents`)).data,
  uploadDocument: async (kbId: string, file: File): Promise<KBDocument> => {
    const form = new FormData();
    form.append("file", file);
    return (await http.post(`/knowledge-bases/${kbId}/documents`, form)).data;
  },
  reprocessDocument: async (kbId: string, docId: string) =>
    (await http.post(`/knowledge-bases/${kbId}/documents/${docId}/reprocess`)).data,
  deleteDocument: async (kbId: string, docId: string) =>
    (await http.delete(`/knowledge-bases/${kbId}/documents/${docId}`)).data,
  search: async (kbId: string, query: string): Promise<SearchCitation[]> =>
    (await http.post(`/knowledge-bases/${kbId}/search`, { query, top_k: 5 })).data,
};

export const voiceApi = {
  createSession: async (agentId: string, recordingConsent = false): Promise<Conversation> =>
    (
      await http.post("/voice/sessions", {
        agent_id: agentId,
        channel: "playground",
        recording_consent: recordingConsent,
      })
    ).data,
  endSession: async (sessionId: string): Promise<Conversation> =>
    (await http.post(`/voice/sessions/${sessionId}/end`)).data,
  interrupt: async (sessionId: string) =>
    (await http.post(`/voice/sessions/${sessionId}/interrupt`)).data,
};

export const conversationApi = {
  list: async (params?: { agent_id?: string; status?: string }): Promise<Conversation[]> =>
    (await http.get("/conversations/", { params })).data,
  detail: async (id: string): Promise<Conversation> => (await http.get(`/conversations/${id}`)).data,
  exportTranscript: async (id: string, format: "txt" | "json"): Promise<Blob> =>
    (await http.get(`/conversations/${id}/export`, { params: { format }, responseType: "blob" }))
      .data,
  remove: async (id: string) => (await http.delete(`/conversations/${id}`)).data,
};

export const analyticsApi = {
  overview: async (): Promise<AnalyticsOverview> => (await http.get("/analytics/overview")).data,
  trends: async (
    days = 14,
  ): Promise<{ days: number; series: { date: string; conversations: number; voice_minutes: number }[] }> =>
    (await http.get("/analytics/trends", { params: { days } })).data,
  providers: async (): Promise<{ llm_usage: { provider: string; conversations: number }[] }> =>
    (await http.get("/analytics/providers")).data,
};

export const apiKeyApi = {
  list: async (): Promise<ApiKeyItem[]> => (await http.get("/api-keys/")).data,
  create: async (payload: { name: string; expires_in_days?: number }): Promise<ApiKeyItem> =>
    (await http.post("/api-keys/", payload)).data,
  revoke: async (id: string) => (await http.delete(`/api-keys/${id}`)).data,
};

export const integrationApi = {
  list: async (): Promise<IntegrationItem[]> => (await http.get("/integrations/")).data,
  create: async (payload: {
    name: string;
    connector_type: string;
    config?: Record<string, unknown>;
    credentials?: Record<string, unknown>;
  }): Promise<IntegrationItem> => (await http.post("/integrations/", payload)).data,
  remove: async (id: string) => (await http.delete(`/integrations/${id}`)).data,
  telephonyAdapters: async (): Promise<{
    adapters: { provider: string; is_open_source: boolean; configured: boolean; notes: string }[];
  }> => (await http.get("/integrations/telephony-adapters")).data,
};

export const teamApi = {
  members: async (): Promise<TeamMember[]> => (await http.get("/organizations/members")).data,
  invite: async (payload: { email: string; role: string }) =>
    (await http.post("/organizations/invites", payload)).data,
  updateRole: async (id: string, role: string) =>
    (await http.patch(`/organizations/members/${id}`, { role })).data,
  removeMember: async (id: string) => (await http.delete(`/organizations/members/${id}`)).data,
  updateOrg: async (payload: { name: string }) =>
    (await http.patch("/organizations/current", payload)).data,
  auditLogs: async () => (await http.get("/organizations/audit-logs")).data,
};

export const userApi = {
  updateProfile: async (payload: { full_name: string }): Promise<User> =>
    (await http.patch("/users/me", payload)).data,
  list: async (params?: {
    search?: string;
    role?: string;
    is_active?: boolean;
  }): Promise<AdminUserItem[]> => (await http.get("/users/", { params })).data,
  create: async (payload: {
    email: string;
    full_name: string;
    password: string;
    role: string;
  }): Promise<AdminUserItem> => (await http.post("/users/", payload)).data,
  setStatus: async (userId: string, is_active: boolean): Promise<User> =>
    (await http.patch(`/users/${userId}/status`, { is_active })).data,
  setRole: async (userId: string, role: string): Promise<User> =>
    (await http.patch(`/users/${userId}/role`, { role })).data,
  getAgents: async (userId: string): Promise<{ agent_ids: string[] }> =>
    (await http.get(`/users/${userId}/agents`)).data,
  setAgents: async (userId: string, agentIds: string[]): Promise<{ agent_ids: string[] }> =>
    (await http.put(`/users/${userId}/agents`, { agent_ids: agentIds })).data,
};

export const billingApi = {
  plans: async (): Promise<{ plans: BillingPlan[] }> => (await http.get("/billing/plans")).data,
  subscription: async () => (await http.get("/billing/subscription")).data,
  payments: async () => (await http.get("/billing/payments")).data,
  checkout: async (planCode: string) =>
    (
      await http.post("/billing/checkout", {
        plan_code: planCode,
        idempotency_key: `chk_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`,
      })
    ).data,
  cancel: async () => (await http.post("/billing/cancel")).data,
};
