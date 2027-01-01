import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pencil, ShieldCheck } from "lucide-react";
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

const CATEGORIES = ["telecalling", "voice_to_text", "embedding", "llm", "text_to_voice"];

export function SubscriptionsPage() {
  const qc = useQueryClient();
  const [editing, setEditing] = useState(false);
  const [planCode, setPlanCode] = useState("custom");
  const [planType, setPlanType] = useState("custom");
  const [validityDays, setValidityDays] = useState(30);
  const [selectedCats, setSelectedCats] = useState<string[]>(CATEGORIES);

  const { data: usage } = useQuery({
    queryKey: ["usage-dashboard"],
    queryFn: async () => (await http.get<UsageDashboard>("/usage/dashboard")).data,
  });

  const { data: sub } = useQuery({
    queryKey: ["current-subscription"],
    queryFn: async () => (await http.get<Subscription | null>("/subscriptions/current")).data,
  });

  const assignMutation = useMutation({
    mutationFn: async () =>
      (
        await http.post("/subscriptions/assign", {
          plan_code: planCode,
          plan_type: planType,
          validity_days: validityDays,
          included_categories: selectedCats,
        })
      ).data,
    onSuccess: () => {
      setEditing(false);
      void qc.invalidateQueries({ queryKey: ["current-subscription"] });
      void qc.invalidateQueries({ queryKey: ["usage-dashboard"] });
    },
  });

  const toggleCat = (cat: string) => {
    setSelectedCats((prev) =>
      prev.includes(cat) ? prev.filter((c) => c !== cat) : [...prev, cat]
    );
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Subscriptions, Entitlements & 4-Category Usage</h1>
        <p className="text-sm text-muted-foreground">
          Independent tracking for Telecalling, Voice-to-Text, Embedding, LLM, and Text-to-Voice.
        </p>
      </div>

      <div className="rounded-xl border border-border bg-card p-4">
        <div className="mb-2 flex items-center justify-between text-sm font-medium">
          <span className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-primary" /> Active Organization Subscription
          </span>
          <button
            type="button"
            onClick={() => {
              if (sub) {
                setPlanCode(sub.plan_code);
                setPlanType(sub.plan_type);
                setSelectedCats(sub.included_categories.length ? sub.included_categories : CATEGORIES);
              }
              setEditing(!editing);
            }}
            className="inline-flex items-center gap-1 rounded border border-border px-2.5 py-1 text-xs hover:bg-muted"
          >
            <Pencil className="h-3 w-3" /> {editing ? "Close" : "Edit Subscription"}
          </button>
        </div>

        {sub ? (
          <div className="flex flex-wrap gap-4 text-sm">
            <span>
              Plan: <strong>{sub.plan_code}</strong> ({sub.plan_type})
            </span>
            <span>
              Status: <strong className="uppercase">{sub.status}</strong>
            </span>
            <span>Cycle: {sub.billing_cycle}</span>
            <span>Categories: {sub.included_categories.join(", ") || "All"}</span>
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">Default Free / Manual Mode active.</p>
        )}

        {editing && (
          <div className="mt-4 space-y-3 border-t border-border pt-4 text-sm">
            <div className="flex flex-wrap gap-3">
              <input
                value={planCode}
                onChange={(e) => setPlanCode(e.target.value)}
                placeholder="Plan code"
                className="rounded border border-border bg-background px-3 py-1.5"
              />
              <select
                value={planType}
                onChange={(e) => setPlanType(e.target.value)}
                className="rounded border border-border bg-background px-3 py-1.5"
              >
                <option value="free">free</option>
                <option value="trial">trial</option>
                <option value="custom">custom</option>
                <option value="paid">paid</option>
              </select>
              <input
                type="number"
                value={validityDays}
                onChange={(e) => setValidityDays(Number(e.target.value))}
                className="w-28 rounded border border-border bg-background px-3 py-1.5"
              />
            </div>
            <div className="flex flex-wrap gap-3 text-xs">
              {CATEGORIES.map((c) => (
                <label key={c} className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={selectedCats.includes(c)}
                    onChange={() => toggleCat(c)}
                  />
                  {c}
                </label>
              ))}
            </div>
            <button
              type="button"
              onClick={() => assignMutation.mutate()}
              className="rounded-lg bg-primary px-4 py-1.5 text-sm font-medium text-primary-foreground"
            >
              Save Subscription
            </button>
          </div>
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
