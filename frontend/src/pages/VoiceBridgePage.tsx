import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Languages } from "lucide-react";
import { http } from "@/services/api";

interface BusinessProfile {
  id: string;
  name: string;
  agent_identity: string;
  supported_languages: string[];
  is_active: boolean;
}

interface Capabilities {
  stt_provider: string;
  tts_provider: string;
  llm_provider: string;
  supported_languages: string[];
}

export function VoiceBridgePage() {
  const qc = useQueryClient();
  const [name, setName] = useState("");

  const { data: caps } = useQuery({
    queryKey: ["vb-capabilities"],
    queryFn: async () => (await http.get<Capabilities>("/voice-bridge/capabilities")).data,
  });

  const { data: profiles = [] } = useQuery({
    queryKey: ["vb-profiles"],
    queryFn: async () => (await http.get<BusinessProfile[]>("/voice-bridge/profiles")).data,
  });

  const createMutation = useMutation({
    mutationFn: async () =>
      (
        await http.post("/voice-bridge/profiles", {
          name,
          supported_languages: caps?.supported_languages.slice(0, 1) || ["en"],
        })
      ).data,
    onSuccess: () => {
      setName("");
      void qc.invalidateQueries({ queryKey: ["vb-profiles"] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Voice Bridge — Multilingual Communication</h1>
        <p className="text-sm text-muted-foreground">
          Configure isolated business profiles, routing rules, and provider-verified languages.
        </p>
      </div>

      {caps && (
        <div className="rounded-xl border border-border bg-card p-4 text-sm">
          <div className="mb-2 flex items-center gap-2 font-medium">
            <Languages className="h-4 w-4 text-primary" /> Provider-Verified Languages
          </div>
          <div className="flex flex-wrap gap-2">
            {caps.supported_languages.map((l) => (
              <span key={l} className="rounded-md bg-muted px-2.5 py-1 text-xs font-medium">
                {l.toUpperCase()}
              </span>
            ))}
          </div>
        </div>
      )}

      <div className="rounded-xl border border-border bg-card p-4">
        <div className="mb-3 flex gap-2">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Business profile name..."
            className="rounded-lg border border-border bg-background px-3 py-2 text-sm"
          />
          <button
            type="button"
            disabled={!name.trim() || createMutation.isPending}
            onClick={() => createMutation.mutate()}
            className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"
          >
            Create Profile
          </button>
        </div>

        <div className="space-y-2 text-sm">
          {profiles.map((p) => (
            <div key={p.id} className="flex items-center justify-between rounded-lg border border-border p-3">
              <div>
                <div className="font-medium">{p.name}</div>
                <div className="text-xs text-muted-foreground">
                  Identity: {p.agent_identity} · Languages: {p.supported_languages.join(", ")}
                </div>
              </div>
              <span className="text-xs">{p.is_active ? "Active" : "Inactive"}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
