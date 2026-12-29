import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Activity, Bot, Clock, MessageSquare, Mic, Zap } from "lucide-react";
import { analyticsApi } from "@/services/api";
import { formatDate, formatDuration, formatLatency } from "@/utils";
import { Badge, Button, Card, EmptyState, PageHeader } from "@/components/ui";

export function OverviewPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["analytics", "overview"],
    queryFn: analyticsApi.overview,
  });

  if (isLoading) {
    return <div className="text-sm text-muted-foreground">Loading live workspace metrics...</div>;
  }
  if (isError || !data) {
    return (
      <EmptyState
        title="Unable to load overview"
        description="Verify the backend API is running and try refreshing."
      />
    );
  }

  const stats = [
    { label: "Total Agents", value: data.total_agents, sub: `${data.active_agents} active`, icon: Bot },
    { label: "Conversations", value: data.total_conversations, sub: `${data.completion_rate_percent}% completed`, icon: MessageSquare },
    { label: "Voice Minutes", value: data.total_voice_minutes, sub: `Avg ${formatDuration(data.avg_conversation_duration_seconds)}`, icon: Clock },
    { label: "Avg Response Latency", value: formatLatency(data.avg_response_latency_ms), sub: "Measured real E2E", icon: Zap },
    { label: "Tokens Used", value: data.total_tokens_used, sub: `${data.error_rate_percent}% error rate`, icon: Activity },
  ];

  return (
    <div>
      <PageHeader
        title="Overview"
        description="Live operational metrics sourced directly from PostgreSQL."
        actions={
          <Link to="/playground">
            <Button>
              <Mic className="h-4 w-4" /> Open Playground
            </Button>
          </Link>
        }
      />

      <div className="mb-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {stats.map((s) => {
          const Icon = s.icon;
          return (
            <Card key={s.label} className="p-5">
              <div className="flex items-center justify-between text-muted-foreground">
                <span className="text-xs font-medium">{s.label}</span>
                <Icon className="h-4 w-4 text-primary" />
              </div>
              <div className="mt-2 text-2xl font-bold">{s.value}</div>
              <div className="mt-1 text-xs text-muted-foreground">{s.sub}</div>
            </Card>
          );
        })}
      </div>

      <Card className="p-5">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-base font-semibold">Recent Conversations</h2>
          <Link to="/conversations" className="text-xs font-medium text-primary hover:underline">
            View all
          </Link>
        </div>
        {data.recent_conversations.length === 0 ? (
          <EmptyState
            title="No conversations yet"
            description="Create a voice agent and start a session in the Playground to see live transcripts and real latency telemetry."
            action={
              <Link to="/agents">
                <Button size="sm">Create Voice Agent</Button>
              </Link>
            }
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-border text-xs text-muted-foreground">
                <tr>
                  <th className="py-2 pr-4">Session</th>
                  <th className="py-2 pr-4">Channel</th>
                  <th className="py-2 pr-4">Status</th>
                  <th className="py-2 pr-4">Duration</th>
                  <th className="py-2 pr-4">Latency</th>
                  <th className="py-2">Started</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {data.recent_conversations.map((c) => (
                  <tr key={c.id}>
                    <td className="py-3 pr-4 font-mono text-xs">{c.id.slice(0, 8)}</td>
                    <td className="py-3 pr-4 capitalize">{c.channel}</td>
                    <td className="py-3 pr-4">
                      <Badge
                        tone={
                          c.status === "completed"
                            ? "success"
                            : c.status === "failed"
                              ? "destructive"
                              : "info"
                        }
                      >
                        {c.status}
                      </Badge>
                    </td>
                    <td className="py-3 pr-4">{formatDuration(c.duration_seconds)}</td>
                    <td className="py-3 pr-4">{formatLatency(c.avg_total_latency_ms)}</td>
                    <td className="py-3 text-xs text-muted-foreground">{formatDate(c.started_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
