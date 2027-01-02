import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import { integrationApi, publicApi } from "@/services/api";
import { Badge, Button, Card, Input, PageHeader } from "@/components/ui";

export function IntegrationsPage() {
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [connectorType, setConnectorType] = useState("webhook");
  const [endpointUrl, setEndpointUrl] = useState("");

  const { data: items = [] } = useQuery({ queryKey: ["integrations"], queryFn: integrationApi.list });
  const { data: health } = useQuery({
    queryKey: ["provider-health"],
    queryFn: publicApi.getProviderHealth,
  });
  const { data: telephony } = useQuery({
    queryKey: ["telephony-adapters"],
    queryFn: integrationApi.telephonyAdapters,
  });
  const {
    data: uptimeData,
    isLoading: uptimeLoading,
    isError: uptimeError,
  } = useQuery({
    queryKey: ["provider-uptime"],
    queryFn: publicApi.getProviderUptime,
    refetchInterval: 15000,
  });

  const createMut = useMutation({
    mutationFn: () =>
      integrationApi.create({
        name,
        connector_type: connectorType,
        config: endpointUrl ? { url: endpointUrl } : {},
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["integrations"] });
      setName("");
      setEndpointUrl("");
    },
  });

  const deleteMut = useMutation({
    mutationFn: integrationApi.remove,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["integrations"] }),
  });

  return (
    <div>
      <PageHeader
        title="Integrations & Providers"
        description="Inspect live AI provider health, optional telephony adapters, and encrypted connector credentials."
      />

      <Card className="mb-6 p-5">
        <h2 className="mb-4 text-sm font-semibold">Provider Uptime & Failover History</h2>
        {uptimeLoading ? (
          <p className="text-xs text-muted-foreground">Loading provider uptime metrics...</p>
        ) : uptimeError ? (
          <p className="text-xs text-destructive">Unable to load provider uptime metrics.</p>
        ) : (
          <div className="space-y-4">
            {(uptimeData?.circuits || []).length === 0 ? (
              <p className="text-xs text-muted-foreground">
                No live voice turns recorded yet. Uptime and circuit-breaker metrics appear here once calls run.
              </p>
            ) : (
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {uptimeData?.circuits.map((c) => (
                  <div
                    key={`${c.category}-${c.provider}`}
                    className="rounded-lg border border-border p-3 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold">
                        {c.category.toUpperCase()} · {c.provider}
                      </span>
                      <Badge
                        tone={
                          c.circuit_state === "closed"
                            ? "success"
                            : c.circuit_state === "half_open"
                              ? "warning"
                              : "default"
                        }
                      >
                        {c.circuit_state} ({c.uptime_pct}%)
                      </Badge>
                    </div>
                    <p className="mt-1 text-muted-foreground">
                      Attempts: {c.total_attempts} · Failures: {c.total_failures}
                      {c.last_latency_ms !== null ? ` · ${c.last_latency_ms} ms` : ""}
                    </p>
                  </div>
                ))}
              </div>
            )}

            {(uptimeData?.switch_logs || []).length > 0 && (
              <div className="overflow-x-auto rounded-lg border border-border">
                <table className="w-full text-left text-xs">
                  <thead className="bg-muted/50 text-muted-foreground">
                    <tr>
                      <th className="px-3 py-2">Category</th>
                      <th className="px-3 py-2">From</th>
                      <th className="px-3 py-2">To</th>
                      <th className="px-3 py-2">Reason</th>
                      <th className="px-3 py-2">Latency</th>
                    </tr>
                  </thead>
                  <tbody>
                    {uptimeData?.switch_logs.map((log) => (
                      <tr key={log.id} className="border-t border-border">
                        <td className="px-3 py-2 uppercase">{log.category}</td>
                        <td className="px-3 py-2">{log.from_provider}</td>
                        <td className="px-3 py-2 font-medium">{log.to_provider}</td>
                        <td className="px-3 py-2 text-muted-foreground">{log.reason}</td>
                        <td className="px-3 py-2">
                          {log.latency_ms !== null ? `${log.latency_ms} ms` : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </Card>

      <Card className="mb-6 p-5">
        <h2 className="mb-4 text-sm font-semibold">AI & Search Provider Status</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {(health?.providers || []).map((p) => (
            <div key={`${p.category}-${p.name}`} className="rounded-lg border border-border p-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-semibold">{p.name}</span>
                <Badge tone={p.healthy ? "success" : p.enabled ? "warning" : "default"}>
                  {p.healthy ? "Ready" : p.enabled ? "Unavailable" : "Disabled"}
                </Badge>
              </div>
              <div className="mt-1 text-muted-foreground">
                {p.category.toUpperCase()} · {p.is_paid ? "Optional Paid" : "Open Source"}
              </div>
              <p className="mt-1 text-muted-foreground">{p.message}</p>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <h2 className="mb-3 text-sm font-semibold">Custom Connectors</h2>
          <div className="mb-4 grid gap-2 sm:grid-cols-3">
            <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Name" />
            <Input
              value={connectorType}
              onChange={(e) => setConnectorType(e.target.value)}
              placeholder="webhook / crm"
            />
            <Input
              value={endpointUrl}
              onChange={(e) => setEndpointUrl(e.target.value)}
              placeholder="https://..."
            />
          </div>
          <Button size="sm" onClick={() => createMut.mutate()} disabled={!name.trim()}>
            <Plus className="h-4 w-4" /> Add Connector
          </Button>

          <div className="mt-4 space-y-2">
            {items.map((item) => (
              <div key={item.id} className="flex items-center justify-between rounded-lg border border-border p-3 text-sm">
                <div>
                  <div className="font-medium">{item.name}</div>
                  <div className="text-xs text-muted-foreground">
                    {item.connector_type} · {item.has_credentials ? "Credentials encrypted" : "No secrets stored"}
                  </div>
                </div>
                <Button size="sm" variant="ghost" className="text-destructive" onClick={() => deleteMut.mutate(item.id)}>
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="mb-3 text-sm font-semibold">Optional Telephony / SIP Adapters</h2>
          <div className="space-y-2">
            {(telephony?.adapters || []).map((a) => (
              <div key={a.provider} className="rounded-lg border border-border p-3 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold capitalize">{a.provider}</span>
                  <Badge tone={a.is_open_source ? "success" : "default"}>
                    {a.is_open_source ? "Open Source" : "Optional Paid"}
                  </Badge>
                </div>
                <p className="mt-1 text-muted-foreground">{a.notes}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
