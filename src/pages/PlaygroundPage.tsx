import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Hand, Mic, MicOff, PhoneOff, Send } from "lucide-react";
import { apiConfig } from "@/config/api.config";
import { agentApi, voiceApi } from "@/services/api";
import { useAuthStore } from "@/stores/authStore";
import { extractApiError, formatLatency } from "@/utils";
import { Badge, Button, Card, EmptyState, Input, PageHeader } from "@/components/ui";

interface TranscriptItem {
  role: "user" | "assistant" | "system";
  text: string;
  interrupted?: boolean;
}

interface LatencyState {
  stt_ms: number | null;
  llm_ttft_ms: number | null;
  tts_ttfb_ms: number | null;
  total_ms: number | null;
}

export function PlaygroundPage() {
  const { data: rawAgents = [] } = useQuery({ queryKey: ["agents"], queryFn: agentApi.list });
  const agents = rawAgents.filter((a) => a.is_active);
  const accessToken = useAuthStore((s) => s.accessToken);
  const [selectedAgentId, setSelectedAgentId] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [status, setStatus] = useState<"idle" | "connecting" | "connected" | "error">("idle");
  const [error, setError] = useState("");
  const [micMuted, setMicMuted] = useState(false);
  const [textInput, setTextInput] = useState("");
  const [messages, setMessages] = useState<TranscriptItem[]>([]);
  const [streamBuffer, setStreamBuffer] = useState("");
  const [latency, setLatency] = useState<LatencyState>({
    stt_ms: null,
    llm_ttft_ms: null,
    tts_ttfb_ms: null,
    total_ms: null,
  });

  const wsRef = useRef<WebSocket | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    if (agents.length > 0 && !agents.some((a) => a.id === selectedAgentId)) {
      setSelectedAgentId(agents[0].id);
    } else if (agents.length === 0 && selectedAgentId) {
      setSelectedAgentId("");
    }
  }, [agents, selectedAgentId]);

  useEffect(() => {
    return () => {
      wsRef.current?.close();
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, []);

  const startSession = async () => {
    if (!selectedAgentId) return;
    setStatus("connecting");
    setError("");
    setMessages([]);
    setStreamBuffer("");
    try {
      const session = await voiceApi.createSession(selectedAgentId, false);
      setSessionId(session.id);

      const tokenParam = accessToken ? `?token=${encodeURIComponent(accessToken)}` : "";
      const ws = new WebSocket(`${apiConfig.wsBaseUrl}/voice/ws/${session.id}${tokenParam}`);
      wsRef.current = ws;

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data) as Record<string, unknown>;
        const type = String(data.type || "");
        if (type === "connected") {
          setStatus("connected");
          if (data.welcome_message) {
            setMessages([{ role: "assistant", text: String(data.welcome_message) }]);
          }
        } else if (type === "audio" && data.data_base64) {
          if (audioRef.current) {
            audioRef.current.pause();
          }
          const fmt = String(data.format || "wav");
          const audio = new Audio(`data:audio/${fmt};base64,${String(data.data_base64)}`);
          audioRef.current = audio;
          void audio.play().catch(() => undefined);
        } else if (type === "transcript") {
          setMessages((prev) => [...prev, { role: "user", text: String(data.text || "") }]);
        } else if (type === "assistant_delta") {
          setStreamBuffer((prev) => prev + String(data.text || ""));
        } else if (type === "turn_complete") {
          setStreamBuffer("");
          setMessages((prev) => [
            ...prev,
            {
              role: "assistant",
              text: String(data.text || ""),
              interrupted: Boolean(data.interrupted),
            },
          ]);
          if (data.latency) {
            setLatency(data.latency as LatencyState);
          }
        } else if (type === "interrupted") {
          setStreamBuffer("");
          setMessages((prev) => [...prev, { role: "system", text: "Response interrupted." }]);
        } else if (type === "error" || type === "warning") {
          setError(String(data.message || "Provider warning."));
        }
      };

      ws.onerror = () => {
        setStatus("error");
        setError("WebSocket connection failed. Verify the backend server is reachable.");
      };
      ws.onclose = () => {
        setStatus((prev) => (prev === "error" ? "error" : "idle"));
      };
    } catch (err) {
      setStatus("error");
      setError(extractApiError(err, "Unable to start voice session."));
    }
  };

  const stopSession = async () => {
    wsRef.current?.send(JSON.stringify({ type: "end" }));
    wsRef.current?.close();
    wsRef.current = null;
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    if (sessionId) {
      await voiceApi.endSession(sessionId).catch(() => undefined);
    }
    setSessionId(null);
    setStatus("idle");
  };

  const toggleMic = async () => {
    if (!streamRef.current) {
      try {
        const media = await navigator.mediaDevices.getUserMedia({ audio: true });
        streamRef.current = media;
        setMicMuted(false);
      } catch {
        setError("Microphone permission denied or unavailable.");
      }
      return;
    }
    const nextMuted = !micMuted;
    streamRef.current.getAudioTracks().forEach((t) => {
      t.enabled = !nextMuted;
    });
    setMicMuted(nextMuted);
  };

  const sendMessage = () => {
    const trimmed = textInput.trim();
    if (!trimmed || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    wsRef.current.send(JSON.stringify({ type: "user_text", text: trimmed }));
    setTextInput("");
  };

  const interrupt = () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "interrupt" }));
    } else if (sessionId) {
      void voiceApi.interrupt(sessionId);
    }
  };

  return (
    <div>
      <PageHeader
        title="Voice AI Playground"
        description="Real-time WebSocket/WebRTC test bench with live transcription, barge-in interruption, and genuine latency metrics."
        actions={
          <Badge tone={status === "connected" ? "success" : status === "error" ? "destructive" : "default"}>
            {status}
          </Badge>
        }
      />

      {agents.length === 0 ? (
        <EmptyState
          title="No agents available"
          description="Create at least one voice agent before starting a playground session."
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="p-5 lg:col-span-2">
            <div className="mb-4 flex flex-wrap items-center gap-3">
              <select
                value={selectedAgentId}
                onChange={(e) => setSelectedAgentId(e.target.value)}
                disabled={status === "connected"}
                className="flex-1 rounded-lg border border-border bg-background px-3 py-2 text-sm"
              >
                {agents.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name} ({a.configuration?.llm_provider || "ollama"})
                  </option>
                ))}
              </select>

              {status !== "connected" ? (
                <Button onClick={startSession} disabled={status === "connecting"}>
                  <Mic className="h-4 w-4" /> Start Session
                </Button>
              ) : (
                <>
                  <Button variant="outline" onClick={toggleMic}>
                    {micMuted ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                    {micMuted ? "Unmute" : "Mic"}
                  </Button>
                  <Button variant="secondary" onClick={interrupt}>
                    <Hand className="h-4 w-4" /> Interrupt
                  </Button>
                  <Button variant="destructive" onClick={stopSession}>
                    <PhoneOff className="h-4 w-4" /> End
                  </Button>
                </>
              )}
            </div>

            {error && (
              <div className="mb-4 rounded-lg bg-destructive/15 px-3 py-2 text-xs text-destructive">
                {error}
              </div>
            )}

            <div className="mb-4 h-96 space-y-3 overflow-y-auto rounded-lg border border-border bg-background p-4">
              {messages.length === 0 && !streamBuffer && (
                <p className="text-center text-sm text-muted-foreground">
                  Start a session to stream live responses from your configured AI providers.
                </p>
              )}
              {messages.map((m, idx) => (
                <div
                  key={idx}
                  className={
                    m.role === "user"
                      ? "ml-auto max-w-[80%] rounded-lg bg-primary px-3 py-2 text-sm text-primary-foreground"
                      : m.role === "system"
                        ? "text-center text-xs text-warning"
                        : "max-w-[80%] rounded-lg bg-secondary px-3 py-2 text-sm text-foreground"
                  }
                >
                  {m.text}
                  {m.interrupted && (
                    <span className="ml-2 text-[10px] opacity-75">(interrupted)</span>
                  )}
                </div>
              ))}
              {streamBuffer && (
                <div className="max-w-[80%] rounded-lg bg-secondary px-3 py-2 text-sm text-foreground">
                  {streamBuffer}
                </div>
              )}
            </div>

            <div className="flex gap-2">
              <Input
                value={textInput}
                onChange={(e) => setTextInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && sendMessage()}
                disabled={status !== "connected"}
                placeholder="Type a message or test RAG / tool prompts..."
              />
              <Button onClick={sendMessage} disabled={status !== "connected" || !textInput.trim()}>
                <Send className="h-4 w-4" /> Send
              </Button>
            </div>
          </Card>

          <Card className="p-5">
            <h2 className="mb-4 text-sm font-semibold">Live Turn Telemetry</h2>
            <p className="mb-4 text-xs text-muted-foreground">
              Values show N/A when a stage did not execute. No fabricated numbers are ever displayed.
            </p>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between border-b border-border pb-2">
                <span className="text-muted-foreground">STT Latency</span>
                <span className="font-mono font-semibold">{formatLatency(latency.stt_ms)}</span>
              </div>
              <div className="flex justify-between border-b border-border pb-2">
                <span className="text-muted-foreground">LLM First Token</span>
                <span className="font-mono font-semibold">{formatLatency(latency.llm_ttft_ms)}</span>
              </div>
              <div className="flex justify-between border-b border-border pb-2">
                <span className="text-muted-foreground">TTS First Audio</span>
                <span className="font-mono font-semibold">{formatLatency(latency.tts_ttfb_ms)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Total Response</span>
                <span className="font-mono font-semibold">{formatLatency(latency.total_ms)}</span>
              </div>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
