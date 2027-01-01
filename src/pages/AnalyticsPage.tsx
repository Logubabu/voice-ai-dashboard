import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { analyticsApi } from "@/services/api";
import { formatLatency } from "@/utils";
import { Card, EmptyState, PageHeader } from "@/components/ui";

export function AnalyticsPage() {
  const { data: overview } = useQuery({
    queryKey: ["analytics", "overview"],
    queryFn: analyticsApi.overview,
  });
  const { data: trends } = useQuery({
    queryKey: ["analytics", "trends"],
    queryFn: () => analyticsApi.trends(14),
  });
  const { data: providers } = useQuery({
    queryKey: ["analytics", "providers"],
    queryFn: analyticsApi.providers,
  });

  return (
    <div>
      <PageHeader
        title="Analytics"
        description="Real usage trends, provider distribution, and measured response latencies."
      />

      <div className="mb-6 grid gap-4 sm:grid-cols-4">
        <Card className="p-4">
          <div className="text-xs text-muted-foreground">Completion Rate</div>
          <div className="mt-1 text-2xl font-bold">{overview?.completion_rate_percent ?? 0}%</div>
        </Card>
        <Card className="p-4">
          <div className="text-xs text-muted-foreground">Error Rate</div>
          <div className="mt-1 text-2xl font-bold">{overview?.error_rate_percent ?? 0}%</div>
        </Card>
        <Card className="p-4">
          <div className="text-xs text-muted-foreground">Avg Latency</div>
          <div className="mt-1 text-2xl font-bold">
            {formatLatency(overview?.avg_response_latency_ms)}
          </div>
        </Card>
        <Card className="p-4">
          <div className="text-xs text-muted-foreground">Total Voice Minutes</div>
          <div className="mt-1 text-2xl font-bold">{overview?.total_voice_minutes ?? 0}</div>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="p-5 lg:col-span-2">
          <h2 className="mb-4 text-sm font-semibold">Daily Conversations (Last 14 Days)</h2>
          {!trends || trends.series.length === 0 ? (
            <EmptyState
              title="No trend data yet"
              description="Metrics populate automatically as real conversations complete."
            />
          ) : (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={trends.series}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="date" stroke="hsl(var(--muted-foreground))" fontSize={12} />
                  <YAxis stroke="hsl(var(--muted-foreground))" fontSize={12} />
                  <Tooltip />
                  <Bar dataKey="conversations" fill="hsl(var(--primary))" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-5">
          <h2 className="mb-4 text-sm font-semibold">Provider Distribution</h2>
          {!providers || providers.llm_usage.length === 0 ? (
            <p className="text-sm text-muted-foreground">No provider usage recorded yet.</p>
          ) : (
            <div className="space-y-3">
              {providers.llm_usage.map((row) => (
                <div key={row.provider} className="flex items-center justify-between text-sm">
                  <span className="capitalize">{row.provider}</span>
                  <span className="font-mono font-semibold">{row.conversations}</span>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
