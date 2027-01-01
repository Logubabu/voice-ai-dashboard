import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Globe, Pencil, Play, ShieldAlert, X } from "lucide-react";
import { http } from "@/services/api";

interface MonitoredService {
  id: string;
  name: string;
  service_type: string;
  target_url: string;
  expected_status: number;
  interval_seconds: number;
  is_active: boolean;
  last_status: string;
  uptime_percentage: number;
}

interface UptimeDashboard {
  total_websites: number;
  total_apis: number;
  healthy_services: number;
  failed_services: number;
  active_incidents: number;
  availability_percentage: number;
}

export function UptimePage() {
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [url, setUrl] = useState("");
  const [serviceType, setServiceType] = useState<"website" | "api">("website");

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [editUrl, setEditUrl] = useState("");
  const [editExpected, setEditExpected] = useState(200);
  const [editInterval, setEditInterval] = useState(60);

  const { data: summary } = useQuery({
    queryKey: ["uptime-dashboard"],
    queryFn: async () => (await http.get<UptimeDashboard>("/uptime/dashboard")).data,
  });

  const { data: services = [] } = useQuery({
    queryKey: ["uptime-services"],
    queryFn: async () => (await http.get<MonitoredService[]>("/uptime/services")).data,
  });

  const addMutation = useMutation({
    mutationFn: async () =>
      (
        await http.post("/uptime/services", {
          name,
          service_type: serviceType,
          target_url: url,
        })
      ).data,
    onSuccess: () => {
      setName("");
      setUrl("");
      void qc.invalidateQueries({ queryKey: ["uptime-services"] });
      void qc.invalidateQueries({ queryKey: ["uptime-dashboard"] });
    },
  });

  const editMutation = useMutation({
    mutationFn: async (s: {
      id: string;
      name: string;
      target_url: string;
      expected_status: number;
      interval_seconds: number;
    }) =>
      (
        await http.patch(`/uptime/services/${s.id}`, {
          name: s.name,
          target_url: s.target_url,
          expected_status: s.expected_status,
          interval_seconds: s.interval_seconds,
        })
      ).data,
    onSuccess: () => {
      setEditingId(null);
      void qc.invalidateQueries({ queryKey: ["uptime-services"] });
    },
  });

  const probeMutation = useMutation({
    mutationFn: async (id: string) => (await http.post(`/uptime/services/${id}/check`)).data,
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["uptime-services"] });
      void qc.invalidateQueries({ queryKey: ["uptime-dashboard"] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Uptime Intelligence</h1>
        <p className="text-sm text-muted-foreground">
          Monitor websites & APIs with SSRF protection, SSL checks, incident detection, and public
          status pages.
        </p>
      </div>

      {summary && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <div className="rounded-xl border border-border bg-card p-4">
            <div className="text-xs text-muted-foreground">Websites / APIs</div>
            <div className="mt-1 text-2xl font-semibold">
              {summary.total_websites} / {summary.total_apis}
            </div>
          </div>
          <div className="rounded-xl border border-border bg-card p-4">
            <div className="text-xs text-muted-foreground">Healthy</div>
            <div className="mt-1 text-2xl font-semibold text-emerald-500">
              {summary.healthy_services}
            </div>
          </div>
          <div className="rounded-xl border border-border bg-card p-4">
            <div className="text-xs text-muted-foreground">Failed</div>
            <div className="mt-1 text-2xl font-semibold text-rose-500">
              {summary.failed_services}
            </div>
          </div>
          <div className="rounded-xl border border-border bg-card p-4">
            <div className="text-xs text-muted-foreground">Active Incidents</div>
            <div className="mt-1 text-2xl font-semibold">{summary.active_incidents}</div>
          </div>
          <div className="rounded-xl border border-border bg-card p-4">
            <div className="text-xs text-muted-foreground">Availability</div>
            <div className="mt-1 text-2xl font-semibold">{summary.availability_percentage}%</div>
          </div>
        </div>
      )}

      <div className="rounded-xl border border-border bg-card p-4">
        <div className="mb-3 flex flex-wrap gap-2">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Service name..."
            className="rounded-lg border border-border bg-background px-3 py-2 text-sm"
          />
          <input
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://example.com/health"
            className="min-w-[260px] rounded-lg border border-border bg-background px-3 py-2 text-sm"
          />
          <select
            value={serviceType}
            onChange={(e) => setServiceType(e.target.value as "website" | "api")}
            className="rounded-lg border border-border bg-background px-3 py-2 text-sm"
          >
            <option value="website">Website</option>
            <option value="api">API Endpoint</option>
          </select>
          <button
            type="button"
            disabled={!name.trim() || !url.trim() || addMutation.isPending}
            onClick={() => addMutation.mutate()}
            className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"
          >
            Add Monitor
          </button>
        </div>

        {addMutation.isError && (
          <div className="mb-3 flex items-center gap-2 text-xs text-rose-500">
            <ShieldAlert className="h-4 w-4" />
            {(addMutation.error as Error).message}
          </div>
        )}

        <div className="space-y-2 text-sm">
          {services.map((s) => (
            <div key={s.id} className="rounded-lg border border-border p-3">
              {editingId === s.id ? (
                <div className="flex flex-wrap items-center gap-2">
                  <input
                    value={editName}
                    onChange={(e) => setEditName(e.target.value)}
                    className="rounded border border-border bg-background px-2 py-1 text-sm"
                  />
                  <input
                    value={editUrl}
                    onChange={(e) => setEditUrl(e.target.value)}
                    className="min-w-[220px] rounded border border-border bg-background px-2 py-1 text-sm"
                  />
                  <input
                    type="number"
                    value={editExpected}
                    onChange={(e) => setEditExpected(Number(e.target.value))}
                    className="w-20 rounded border border-border bg-background px-2 py-1 text-xs"
                  />
                  <input
                    type="number"
                    value={editInterval}
                    onChange={(e) => setEditInterval(Number(e.target.value))}
                    className="w-20 rounded border border-border bg-background px-2 py-1 text-xs"
                  />
                  <button
                    type="button"
                    onClick={() =>
                      editMutation.mutate({
                        id: s.id,
                        name: editName,
                        target_url: editUrl,
                        expected_status: editExpected,
                        interval_seconds: editInterval,
                      })
                    }
                    className="rounded bg-primary p-1.5 text-primary-foreground"
                    aria-label="Save monitor"
                  >
                    <Check className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setEditingId(null)}
                    className="rounded border border-border p-1.5"
                    aria-label="Cancel edit"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </div>
              ) : (
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <Globe className="h-4 w-4 text-primary" />
                    <div>
                      <div className="font-medium">
                        {s.name} ({s.service_type.toUpperCase()})
                      </div>
                      <div className="text-xs text-muted-foreground">{s.target_url}</div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-muted px-2 py-0.5 text-xs capitalize">
                      {s.last_status}
                    </span>
                    <button
                      type="button"
                      onClick={() => probeMutation.mutate(s.id)}
                      className="inline-flex items-center gap-1 rounded-md border border-border px-2.5 py-1 text-xs hover:bg-muted"
                    >
                      <Play className="h-3 w-3" /> Check Now
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setEditingId(s.id);
                        setEditName(s.name);
                        setEditUrl(s.target_url);
                        setEditExpected(s.expected_status);
                        setEditInterval(s.interval_seconds);
                      }}
                      className="rounded border border-border p-1 hover:bg-muted"
                      aria-label={`Edit ${s.name}`}
                    >
                      <Pencil className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
