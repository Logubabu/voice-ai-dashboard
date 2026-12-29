import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Trash2 } from "lucide-react";
import { conversationApi } from "@/services/api";
import { formatDate, formatDuration, formatLatency } from "@/utils";
import { Badge, Button, Card, EmptyState, PageHeader } from "@/components/ui";

export function ConversationsPage() {
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const { data: items = [], isLoading } = useQuery({
    queryKey: ["conversations"],
    queryFn: () => conversationApi.list(),
  });
  const { data: detail } = useQuery({
    queryKey: ["conversation", selectedId],
    queryFn: () => conversationApi.detail(selectedId!),
    enabled: Boolean(selectedId),
  });

  const deleteMut = useMutation({
    mutationFn: conversationApi.remove,
    onSuccess: () => {
      setSelectedId(null);
      qc.invalidateQueries({ queryKey: ["conversations"] });
    },
  });

  const downloadExport = async (id: string, format: "txt" | "json") => {
    const blob = await conversationApi.exportTranscript(id, format);
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `transcript-${id}.${format}`;
    anchor.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div>
      <PageHeader
        title="Conversations"
        description="Searchable, tenant-isolated call and playground transcript history."
      />

      {isLoading ? (
        <div className="text-sm text-muted-foreground">Loading conversations...</div>
      ) : items.length === 0 ? (
        <EmptyState
          title="No conversations recorded"
          description="Completed playground and voice sessions appear here automatically."
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="divide-y divide-border overflow-hidden">
            {items.map((c) => (
              <button
                key={c.id}
                onClick={() => setSelectedId(c.id)}
                className={`w-full p-4 text-left text-sm transition hover:bg-secondary ${
                  selectedId === c.id ? "bg-primary/10" : ""
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs">{c.id.slice(0, 8)}</span>
                  <Badge tone={c.status === "completed" ? "success" : "info"}>{c.status}</Badge>
                </div>
                <div className="mt-1 text-xs text-muted-foreground">
                  {formatDate(c.started_at)} · {formatDuration(c.duration_seconds)}
                </div>
              </button>
            ))}
          </Card>

          <Card className="p-5 lg:col-span-2">
            {!detail ? (
              <p className="text-sm text-muted-foreground">Select a conversation to inspect transcript details.</p>
            ) : (
              <div>
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-border pb-3">
                  <div>
                    <div className="font-mono text-xs text-muted-foreground">{detail.id}</div>
                    <div className="text-xs text-muted-foreground">
                      Avg latency: {formatLatency(detail.avg_total_latency_ms)} · LLM:{" "}
                      {detail.llm_provider || "—"}
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <Button size="sm" variant="outline" onClick={() => void downloadExport(detail.id, "txt")}>
                      <Download className="h-3.5 w-3.5" /> TXT
                    </Button>
                    <Button size="sm" variant="outline" onClick={() => void downloadExport(detail.id, "json")}>
                      <Download className="h-3.5 w-3.5" /> JSON
                    </Button>
                    <Button size="sm" variant="destructive" onClick={() => deleteMut.mutate(detail.id)}>
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </div>
                <div className="space-y-3">
                  {(detail.messages || []).map((m) => (
                    <div key={m.id} className="rounded-lg border border-border p-3 text-sm">
                      <div className="mb-1 flex items-center justify-between text-xs text-muted-foreground">
                        <span className="font-semibold uppercase">{m.role}</span>
                        <span>{formatLatency(m.total_latency_ms)}</span>
                      </div>
                      <p>{m.content}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
