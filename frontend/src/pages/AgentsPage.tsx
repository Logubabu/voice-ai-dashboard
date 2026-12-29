import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy, Plus, Power, Trash2 } from "lucide-react";
import { agentApi, kbApi } from "@/services/api";
import { extractApiError } from "@/utils";
import { Badge, Button, Card, EmptyState, Input, PageHeader, Textarea } from "@/components/ui";

export function AgentsPage() {
  const qc = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [error, setError] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [language, setLanguage] = useState("en-US");
  const [systemPrompt, setSystemPrompt] = useState(
    "You are a concise, helpful voice assistant. Answer clearly using knowledge base context when available.",
  );
  const [welcomeMessage, setWelcomeMessage] = useState("Hello! How can I assist you today?");
  const [llmProvider, setLlmProvider] = useState("ollama");
  const [llmModel, setLlmModel] = useState("llama3.2:3b");
  const [sttProvider, setSttProvider] = useState("faster_whisper");
  const [ttsProvider, setTtsProvider] = useState("piper");
  const [kbId, setKbId] = useState("");

  const { data: agents = [], isLoading } = useQuery({ queryKey: ["agents"], queryFn: agentApi.list });
  const { data: kbs = [] } = useQuery({ queryKey: ["kbs"], queryFn: kbApi.list });

  const createMut = useMutation({
    mutationFn: () =>
      agentApi.create({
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
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["agents"] });
      setShowForm(false);
      setName("");
      setDescription("");
      setError("");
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
        description="Configure independent AI voice agents with open-source default providers."
        actions={
          <Button onClick={() => setShowForm((v) => !v)}>
            <Plus className="h-4 w-4" /> {showForm ? "Close" : "New Agent"}
          </Button>
        }
      />

      {showForm && (
        <Card className="mb-6 p-6">
          <h2 className="mb-4 text-base font-semibold">Create Voice Agent</h2>
          {error && (
            <div className="mb-4 rounded-lg bg-destructive/15 px-3 py-2 text-xs text-destructive">
              {error}
            </div>
          )}
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium">Agent Name</label>
              <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Support Assistant" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Language</label>
              <Input value={language} onChange={(e) => setLanguage(e.target.value)} />
            </div>
            <div className="md:col-span-2">
              <label className="mb-1 block text-xs font-medium">Description</label>
              <Input value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Handles customer support calls" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">LLM Provider</label>
              <select
                value={llmProvider}
                onChange={(e) => setLlmProvider(e.target.value)}
                className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm"
              >
                <option value="ollama">Ollama (Local OSS Default)</option>
                <option value="openai">OpenAI (Optional)</option>
                <option value="gemini">Gemini (Optional)</option>
                <option value="groq">Groq (Optional)</option>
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
                <option value="faster_whisper">faster-whisper (Local OSS)</option>
                <option value="whisper_cpp">whisper.cpp (Local OSS)</option>
                <option value="deepgram">Deepgram (Optional)</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">TTS Provider</label>
              <select
                value={ttsProvider}
                onChange={(e) => setTtsProvider(e.target.value)}
                className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm"
              >
                <option value="piper">Piper (Local OSS)</option>
                <option value="elevenlabs">ElevenLabs (Optional)</option>
                <option value="openai">OpenAI TTS (Optional)</option>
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
              <Textarea rows={3} value={systemPrompt} onChange={(e) => setSystemPrompt(e.target.value)} />
            </div>
          </div>
          <div className="mt-4 flex justify-end gap-2">
            <Button variant="outline" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button onClick={() => createMut.mutate()} disabled={!name.trim() || createMut.isPending}>
              {createMut.isPending ? "Saving..." : "Create Agent"}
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
                <Button size="sm" variant="outline" onClick={() => toggleMut.mutate(agent.id)}>
                  <Power className="h-3.5 w-3.5" /> {agent.is_active ? "Disable" : "Enable"}
                </Button>
                <Button size="sm" variant="ghost" onClick={() => duplicateMut.mutate(agent.id)} aria-label="Duplicate">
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
