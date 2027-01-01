import { useQuery } from "@tanstack/react-query";
import { ShieldCheck } from "lucide-react";
import { http } from "@/services/api";

interface UsageBucket {
  category: string;
  total_quantity: number;
  total_requests: number;
  failed_requests: number;
  total_input_tokens: number;
  total_output_tokens: number;
  total_characters: number;
  total_duration_seconds: number;
  quota: number | null;
  remaining: number | null;
}

interface UsageDashboard {
  period_key: string;
  categories: UsageBucket[];
}

interface Subscription {
  plan_code: string;
  plan_type: string;
  billing_cycle: string;
  status: string;
  included_categories: string[];
  current_period_end: string | null;
}

export function SubscriptionsPage() {
  const { data: usage } = useQuery({
    queryKey: ["usage-dashboard"],
    queryFn: async () => (await http.get<UsageDashboard>("/usage/dashboard")).data,
  });

  const { data: sub } = useQuery({
    queryKey: ["current-subscription"],
    queryFn: async () => (await http.get<Subscription | null>("/subscriptions/current")).data,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Subscriptions, Entitlements & 4-Category Usage</h1>
        <p className="text-sm text-muted-foreground">
          Independent tracking for Telecalling, Voice-to-Text, Embedding, LLM, and Text-to-Voice.
        </p>
      </div>

      <div className="rounded-xl border border-border bg-card p-4">
        <div className="mb-2 flex items-center gap-2 text-sm font-medium">
          <ShieldCheck className="h-4 w-4 text-primary" /> Active Organization Subscription
        </div>
        {sub ? (
          <div className="flex flex-wrap gap-4 text-sm">
            <span>Plan: <strong>{sub.plan_code}</strong> ({sub.plan_type})</span>
            <span>Status: <strong className="uppercase">{sub.status}</strong></span>
            <span>Cycle: {sub.billing_cycle}</span>
            <span>Categories: {sub.included_categories.join(", ") || "All"}</span>
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">Default Free / Manual Mode active.</p>
        )}
      </div>

      {usage && (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {usage.categories.map((cat) => (
            <div key={cat.category} className="rounded-xl border border-border bg-card p-4">
              <div className="text-xs font-medium uppercase text-muted-foreground">
                {cat.category.replace(/_/g, " ")} ({usage.period_key})
              </div>
              <div className="mt-2 text-2xl font-semibold">{cat.total_quantity}</div>
              <div className="mt-1 text-xs text-muted-foreground">
                Requests: {cat.total_requests} · Failed: {cat.failed_requests}
              </div>
              <div className="mt-1 text-xs text-muted-foreground">
                {cat.quota !== null
                  ? `Quota: ${cat.quota} · Remaining: ${cat.remaining}`
                  : "Unlimited / Manual"}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
