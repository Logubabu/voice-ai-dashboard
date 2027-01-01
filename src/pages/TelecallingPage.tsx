import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PhoneCall, Plus } from "lucide-react";
import { http } from "@/services/api";

interface CallRecord {
  id: string;
  direction: string;
  status: string;
  caller_number: string;
  callee_number: string;
  billable_minutes: number;
  lead_status: string;
  outcome: string | null;
}

interface Campaign {
  id: string;
  name: string;
  status: string;
  agent_id: string;
}

export function TelecallingPage() {
  const qc = useQueryClient();
  const [callee, setCallee] = useState("");
  const [consent, setConsent] = useState(true);

  const { data: calls = [] } = useQuery({
    queryKey: ["telecalling-calls"],
    queryFn: async () => (await http.get<CallRecord[]>("/telecalling/calls")).data,
  });

  const { data: campaigns = [] } = useQuery({
    queryKey: ["telecalling-campaigns"],
    queryFn: async () => (await http.get<Campaign[]>("/telecalling/campaigns")).data,
  });

  const outgoingMutation = useMutation({
    mutationFn: async () =>
      (
        await http.post("/telecalling/outgoing", {
          callee_number: callee,
          consent_verified: consent,
        })
      ).data,
    onSuccess: () => {
      setCallee("");
      void qc.invalidateQueries({ queryKey: ["telecalling-calls"] });
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">AI Voice Calling & Sales Agent</h1>
          <p className="text-sm text-muted-foreground">
            Manage inbound/outbound calls, sales campaigns, consent rules, and call outcomes.
          </p>
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card p-4">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-medium">
          <PhoneCall className="h-4 w-4 text-primary" /> Initiate Outgoing Call
        </h2>
        <div className="flex flex-wrap items-center gap-3">
          <input
            value={callee}
            onChange={(e) => setCallee(e.target.value)}
            placeholder="+1 555 0100"
            className="rounded-lg border border-border bg-background px-3 py-2 text-sm"
          />
          <label className="flex items-center gap-2 text-xs">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
            />
            Consent Verified
          </label>
          <button
            type="button"
            disabled={!callee.trim() || outgoingMutation.isPending}
            onClick={() => outgoingMutation.mutate()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"
          >
            <Plus className="h-4 w-4" /> Start Call
          </button>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-border bg-card p-4">
          <h2 className="mb-3 text-sm font-medium">Active & Recent Calls ({calls.length})</h2>
          <div className="space-y-2 text-sm">
            {calls.length === 0 ? (
              <p className="text-muted-foreground">No telecalling records yet.</p>
            ) : (
              calls.map((c) => (
                <div
                  key={c.id}
                  className="flex items-center justify-between rounded-lg border border-border p-2.5"
                >
                  <div>
                    <div className="font-medium">
                      {c.direction.toUpperCase()} · {c.callee_number || c.caller_number || "N/A"}
                    </div>
                    <div className="text-xs text-muted-foreground">
                      Status: {c.status} · Lead: {c.lead_status}
                    </div>
                  </div>
                  <span className="text-xs font-medium">{c.billable_minutes} min</span>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="rounded-xl border border-border bg-card p-4">
          <h2 className="mb-3 text-sm font-medium">Outbound Campaigns ({campaigns.length})</h2>
          <div className="space-y-2 text-sm">
            {campaigns.length === 0 ? (
              <p className="text-muted-foreground">No campaigns configured.</p>
            ) : (
              campaigns.map((camp) => (
                <div
                  key={camp.id}
                  className="flex items-center justify-between rounded-lg border border-border p-2.5"
                >
                  <span className="font-medium">{camp.name}</span>
                  <span className="rounded bg-muted px-2 py-0.5 text-xs">{camp.status}</span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
