import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Pencil, PhoneCall, Plus, X } from "lucide-react";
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
  consent_required: boolean;
}

export function TelecallingPage() {
  const qc = useQueryClient();
  const [callee, setCallee] = useState("");
  const [consent, setConsent] = useState(true);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [editStatus, setEditStatus] = useState("draft");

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

  const editCampaignMutation = useMutation({
    mutationFn: async ({ id, name, status }: { id: string; name: string; status: string }) =>
      (await http.patch(`/telecalling/campaigns/${id}`, { name, status })).data,
    onSuccess: () => {
      setEditingId(null);
      void qc.invalidateQueries({ queryKey: ["telecalling-campaigns"] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">AI Voice Calling & Sales Agent</h1>
        <p className="text-sm text-muted-foreground">
          Manage inbound/outbound calls, sales campaigns, consent rules, and call outcomes.
        </p>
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
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border p-2.5"
                >
                  {editingId === camp.id ? (
                    <div className="flex flex-1 flex-wrap items-center gap-2">
                      <input
                        value={editName}
                        onChange={(e) => setEditName(e.target.value)}
                        className="rounded border border-border bg-background px-2 py-1 text-sm"
                      />
                      <select
                        value={editStatus}
                        onChange={(e) => setEditStatus(e.target.value)}
                        className="rounded border border-border bg-background px-2 py-1 text-xs"
                      >
                        <option value="draft">draft</option>
                        <option value="running">running</option>
                        <option value="paused">paused</option>
                        <option value="completed">completed</option>
                      </select>
                      <button
                        type="button"
                        onClick={() =>
                          editCampaignMutation.mutate({
                            id: camp.id,
                            name: editName,
                            status: editStatus,
                          })
                        }
                        className="rounded bg-primary p-1 text-primary-foreground"
                        aria-label="Save campaign"
                      >
                        <Check className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditingId(null)}
                        className="rounded border border-border p-1"
                        aria-label="Cancel edit"
                      >
                        <X className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ) : (
                    <>
                      <span className="font-medium">{camp.name}</span>
                      <div className="flex items-center gap-2">
                        <span className="rounded bg-muted px-2 py-0.5 text-xs">{camp.status}</span>
                        <button
                          type="button"
                          onClick={() => {
                            setEditingId(camp.id);
                            setEditName(camp.name);
                            setEditStatus(camp.status);
                          }}
                          className="rounded border border-border p-1 hover:bg-muted"
                          aria-label={`Edit ${camp.name}`}
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
