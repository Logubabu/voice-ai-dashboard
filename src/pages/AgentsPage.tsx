import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy, Pencil, Plus, Power, Trash2 } from "lucide-react";
import { agentApi, kbApi, publicApi } from "@/services/api";
import type { Agent } from "@/types";
import { extractApiError } from "@/utils";
import { Badge, Button, Card, EmptyState, Input, PageHeader, Textarea } from "@/components/ui";

const DEFAULT_LLM_MODELS: Record<string, string> = {
  ollama: "llama3.2:3b",
  groq: "llama-3.3-70b-versatile",
  gemini: "gemini-2.5-flash",
  openai: "gpt-4o-mini",
  cerebras: "llama-3.3-70b",
  huggingface: "meta-llama/Llama-3.1-8B-Instruct",
  openrouter: "meta-llama/llama-3.3-70b-instruct:free",
};

const SUPPORTED_LANGUAGES = [
  { code: "en-US", label: "English (US)" },
  { code: "en-IN", label: "English (India)" },
  { code: "hi-IN", label: "Hindi (hi-IN)" },
  { code: "ta-IN", label: "Tamil (ta-IN)" },
  { code: "te-IN", label: "Telugu (te-IN)" },
  { code: "kn-IN", label: "Kannada (kn-IN)" },
  { code: "ml-IN", label: "Malayalam (ml-IN)" },
  { code: "es-ES", label: "Spanish (es-ES)" },
  { code: "fr-FR", label: "French (fr-FR)" },
  { code: "de-DE", label: "German (de-DE)" },
  { code: "ja-JP", label: "Japanese (ja-JP)" },
  { code: "ar-SA", label: "Arabic (ar-SA)" },
];

export function AgentsPage() {
  const qc = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [editingAgentId, setEditingAgentId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [language, setLanguage] = useState("en-US");
  const [systemPrompt, setSystemPrompt] = useState(
    "You are a concise, helpful voice assistant. Answer clearly using knowledge base context when available."
  );
  const [welcomeMessage, setWelcomeMessage] = useState("Hello! How can I assist you today?");
  const [llmProvider, setLlmProvider] = useState("ollama");
  const [llmModel, setLlmModel] = useState("llama3.2:3b");
  const [sttProvider, setSttProvider] = useState("faster_whisper");
  const [ttsProvider, setTtsProvider] = useState("piper");
  const [sttFallbacks, setSttFallbacks] = useState("");
  const [llmFallbacks, setLlmFallbacks] = useState("");
  const [ttsFallbacks, setTtsFallbacks] = useState("");
  const [providerTimeout, setProviderTimeout] = useState(8);
  const [noiseCancellation, setNoiseCancellation] = useState("rnnoise");
  const [kbId, setKbId] = useState("");

  const { data: agents = [], isLoading } = useQuery({
    queryKey: ["agents"],
    queryFn: agentApi.list,
  });
  const { data: kbs = [] } = useQuery({ queryKey: ["kbs"], queryFn: kbApi.list });
  const { data: providerHealth } = useQuery({
    queryKey: ["provider-health"],
    queryFn: publicApi.getProviderHealth,
  });

  const providers = (providerHealth?.providers ?? []).filter((p) => p.enabled);
  const llmOptions = providers.filter((p) => p.category === "llm");
  const sttOptions = providers.filter((p) => p.category === "stt");
  const ttsOptions = providers.filter((p) => p.category === "tts");
  const ncOptions = providers.filter((p) => p.category === "noise_cancellation");

  const resetForm = () => {
    setEditingAgentId(null);
    setName("");
    setDescription("");
    setLanguage("en-US");
    setLlmProvider("ollama");
    setLlmModel("llama3.2:3b");
    setSttProvider("faster_whisper");
    setTtsProvider("piper");
    setSttFallbacks("");
    setLlmFallbacks("");
    setTtsFallbacks("");
    setProviderTimeout(8);
    setWelcomeMessage("Hello! How can I assist you today?");
    setSystemPrompt(
      "You are a concise, helpful voice assistant. Answer clearly using knowledge base context when available."
    );
    setKbId("");
    setError("");
  };

  const openEdit = (agent: Agent) => {
    setEditingAgentId(agent.id);
    setName(agent.name);
    setDescription(agent.description || "");
    setLanguage(agent.language || "en-US");
    setLlmProvider(agent.configuration?.llm_provider || "ollama");
    setLlmModel(agent.configuration?.llm_model || "llama3.2:3b");
    setSttProvider(agent.configuration?.stt_provider || "faster_whisper");
    setTtsProvider(agent.configuration?.tts_provider || "piper");
    setSttFallbacks((agent.configuration?.stt_fallback_providers || []).join(", "));
    setLlmFallbacks((agent.configuration?.llm_fallback_providers || []).join(", "));
    setTtsFallbacks((agent.configuration?.tts_fallback_providers || []).join(", "));
    setProviderTimeout(agent.configuration?.provider_timeout_seconds || 8);
    setWelcomeMessage(
      agent.configuration?.welcome_message || "Hello! How can I assist you today?"
    );
    setSystemPrompt(agent.configuration?.system_prompt || "");
    setKbId(agent.configuration?.knowledge_base_ids?.[0] || "");
    setError("");
    setShowForm(true);
  };

  const buildPayload = () => ({
    name,
    description,
    language,
    is_active: true,
    configuration: {
      system_prompt: systemPrompt,
      welcome_message: welcomeMessage,
      conversation_rules: "",
      llm_provider: llmProvider,
      llm_model: llmModel,
      stt_provider: sttProvider,
      tts_provider: ttsProvider,
      stt_fallback_providers: sttFallbacks
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
      llm_fallback_providers: llmFallbacks
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
      tts_fallback_providers: ttsFallbacks
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
      provider_timeout_seconds: providerTimeout,
      voice_id: "default",
      speech_speed: 1.0,
      temperature: 0.3,
      max_tokens: 512,
      max_response_duration_seconds: 60,
      interruption_enabled: true,
      silence_timeout_seconds: 1.2,
      enable_web_search: false,
      enable_recording: false,
      knowledge_base_ids: kbId ? [kbId] : [],
      enabled_tool_ids: [],
    },
  });

  const saveMut = useMutation({
    mutationFn: () =>
      editingAgentId
        ? agentApi.update(editingAgentId, buildPayload())
        : agentApi.create(buildPayload()),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["agents"] });
      setShowForm(false);
      resetForm();
    },
    onError: (err) => setError(extractApiError(err)),
  });

  const duplicateMut = useMutation({
    mutationFn: agentApi.duplicate,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["agents"] }),
  });

  const toggleMut = useMutation({
    mutationFn: agentApi.toggle,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["agents"] }),
  });

  const deleteMut = useMutation({
    mutationFn: agentApi.remove,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["agents"] }),
  });

  return (
    <div>
      <PageHeader
        title="Voice Agents"
        description="Configure independent AI voice agents with open-source default providers and multi-language support."
        actions={
          <Button
            onClick={() => {
              if (showForm) {
                setShowForm(false);
                resetForm();
              } else {
                resetForm();
                setShowForm(true);
              }
            }}
          >
            <Plus className="h-4 w-4" /> {showForm ? "Close" : "New Agent"}
          </Button>
        }
      />

      {showForm && (
        <Card className="mb-6 p-6">
          <h2 className="mb-4 text-base font-semibold">
            {editingAgentId ? "Edit Voice Agent" : "Create Voice Agent"}
          </h2>
          {error && (
            <div className="mb-4 rounded-lg bg-destructive/15 px-3 py-2 text-xs text-destructive">
              {error}
            </div>
          )}
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium">Agent Name</label>
              <Input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Support Assistant"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Language</label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm"
              >
                {SUPPORTED_LANGUAGES.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="md:col-span-2">
              <label className="mb-1 block text-xs font-medium">Description</label>
              <Input
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Handles customer support calls"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">LLM Provider</label>
              <select
                value={llmProvider}
                onChange={(e) => {
                  const next = e.target.value;
                  setLlmProvider(next);
                  if (DEFAULT_LLM_MODELS[next]) {
                    setLlmModel(DEFAULT_LLM_MODELS[next]);
                  }
                }}
                className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm"
              >
                {llmOptions.length === 0 ? (
                  <option value={llmProvider}>{llmProvider}</option>
                ) : (
                  llmOptions.map((p) => (
                    <option key={p.name} value={p.name}>
                      {p.name} ({p.healthy ? "Ready" : p.is_paid ? "Optional Paid" : "OSS"})
                    </option>
                  ))
                )}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">LLM Model</label>
              <Input value={llmModel} onChange={(e) => setLlmModel(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">STT Provider</label>
              <select
                value={sttProvider}
                onChange={(e) => setSttProvider(e.target.value)}
                className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm"
              >
                {sttOptions.length === 0 ? (
                  <option value={sttProvider}>{sttProvider}</option>
                ) : (
                  sttOptions.map((p) => (
                    <option key={p.name} value={p.name}>
                      {p.name} ({p.healthy ? "Ready" : p.is_paid ? "Optional Paid" : "OSS"})
                    </option>
                  ))
                )}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">LLM Fallback Providers (comma-separated)</label>
              <Input
                placeholder="e.g. groq, openrouter"
                value={llmFallbacks}
                onChange={(e) => setLlmFallbacks(e.target.value)}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">STT Fallback Providers (comma-separated)</label>
              <Input
                placeholder="e.g. tiny_asr, vosk"
                value={sttFallbacks}
                onChange={(e) => setSttFallbacks(e.target.value)}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">TTS Fallback Providers (comma-separated)</label>
              <Input
                placeholder="e.g. piper, kokoro_82m"
                value={ttsFallbacks}
                onChange={(e) => setTtsFallbacks(e.target.value)}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Provider Timeout (seconds)</label>
              <Input
                type="number"
                min={1}
                max={60}
                value={providerTimeout}
                onChange={(e) => setProviderTimeout(Number(e.target.value) || 8)}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">TTS Provider</label>
              <select
                value={ttsProvider}
                onChange={(e) => setTtsProvider(e.target.value)}
                className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm"
              >
                {ttsOptions.length === 0 ? (
                  <option value={ttsProvider}>{ttsProvider}</option>
                ) : (
                  ttsOptions.map((p) => (
                    <option key={p.name} value={p.name}>
                      {p.name} ({p.healthy ? "Ready" : p.is_paid ? "Optional Paid" : "OSS"})
                    </option>
                  ))
                )}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Noise Cancellation</label>
              <select
                value={noiseCancellation}
                onChange={(e) => setNoiseCancellation(e.target.value)}
                className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm"
              >
                {ncOptions.length === 0 ? (
                  <option value={noiseCancellation}>{noiseCancellation}</option>
                ) : (
                  ncOptions.map((p) => (
                    <option key={p.name} value={p.name}>
                      {p.name} ({p.enabled ? "Active" : "OSS"})
                    </option>
                  ))
                )}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Welcome Message</label>
              <Input value={welcomeMessage} onChange={(e) => setWelcomeMessage(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Attach Knowledge Base</label>
              <select
                value={kbId}
                onChange={(e) => setKbId(e.target.value)}
                className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm"
              >
                <option value="">None</option>
                {kbs.map((k) => (
                  <option key={k.id} value={k.id}>
                    {k.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="md:col-span-2">
              <label className="mb-1 block text-xs font-medium">System Prompt</label>
              <Textarea
                rows={3}
                value={systemPrompt}
                onChange={(e) => setSystemPrompt(e.target.value)}
              />
            </div>
          </div>
          <div className="mt-4 flex justify-end gap-2">
            <Button
              variant="outline"
              onClick={() => {
                setShowForm(false);
                resetForm();
              }}
            >
              Cancel
            </Button>
            <Button onClick={() => saveMut.mutate()} disabled={!name.trim() || saveMut.isPending}>
              {saveMut.isPending
                ? "Saving..."
                : editingAgentId
                  ? "Save Changes"
                  : "Create Agent"}
            </Button>
          </div>
        </Card>
      )}

      {isLoading ? (
        <div className="text-sm text-muted-foreground">Loading agents...</div>
      ) : agents.length === 0 ? (
        <EmptyState
          title="No voice agents configured"
          description="Create your first agent using Ollama, faster-whisper, and Piper — zero paid API keys required."
          action={<Button onClick={() => setShowForm(true)}>Create Agent</Button>}
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {agents.map((agent) => (
            <Card key={agent.id} className="flex flex-col justify-between p-5">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <h3 className="font-semibold">{agent.name}</h3>
                  <Badge tone={agent.is_active ? "success" : "default"}>
                    {agent.is_active ? "Active" : "Inactive"}
                  </Badge>
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  {agent.description || "No description"}
                </p>
                <div className="mt-4 flex flex-wrap gap-1.5">
                  <Badge tone="info">{agent.configuration?.llm_provider || "ollama"}</Badge>
                  <Badge>{agent.configuration?.stt_provider || "faster_whisper"}</Badge>
                  <Badge>{agent.configuration?.tts_provider || "piper"}</Badge>
                  <Badge>{agent.language}</Badge>
                </div>
              </div>
              <div className="mt-5 flex items-center gap-2 border-t border-border pt-3">
                <Button size="sm" variant="outline" onClick={() => openEdit(agent)}>
                  <Pencil className="h-3.5 w-3.5" /> Edit
                </Button>
                <Button size="sm" variant="outline" onClick={() => toggleMut.mutate(agent.id)}>
                  <Power className="h-3.5 w-3.5" /> {agent.is_active ? "Disable" : "Enable"}
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => duplicateMut.mutate(agent.id)}
                  aria-label="Duplicate"
                >
                  <Copy className="h-3.5 w-3.5" />
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  className="ml-auto text-destructive"
                  onClick={() => deleteMut.mutate(agent.id)}
                  aria-label="Delete"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
