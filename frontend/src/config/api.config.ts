const rawApiBase = import.meta.env.VITE_API_BASE_URL || "/api/v1";

function deriveWsBase(apiBase: string): string {
  if (import.meta.env.VITE_WS_BASE_URL) {
    return String(import.meta.env.VITE_WS_BASE_URL).replace(/\/$/, "");
  }
  if (apiBase.startsWith("http")) {
    return apiBase.replace(/^http/, "ws").replace(/\/$/, "");
  }
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${protocol}//${window.location.host}${apiBase}`;
}

export const apiConfig = {
  baseUrl: rawApiBase.replace(/\/$/, ""),
  wsBaseUrl: deriveWsBase(rawApiBase),
  timeoutMs: 30_000,
} as const;
