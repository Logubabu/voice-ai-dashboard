# Mithra Voice AI — System Architecture

**Company:** UNIQ MIND TECH  
**Product:** Mithra Voice AI

---

## 1. High-Level Architecture

Mithra Voice AI consolidates the legacy 3-tier split (NestJS + two React apps + forked Pipecat quickstart) into a **clean, modular monorepo** with a single **Python 3.12 + FastAPI + Pipecat** backend and a single **React + Vite + TypeScript + Tailwind CSS** frontend.

```mermaid
flowchart LR
    Browser["Browser (React + Vite + TS)"]
    Nginx["Nginx Reverse Proxy"]
    API["FastAPI Backend (Python 3.12)"]
    Voice["Pipecat Voice Engine (WebRTC + WS)"]
    PG[("PostgreSQL (Source of Truth)")]
    Qdrant[("Qdrant Vector DB (optional)")]
    Redis[("Redis Cache / PubSub (optional)")]
    Ollama["Ollama LLM (default OSS)"]
    Whisper["faster-whisper STT (default OSS)"]
    Piper["Piper TTS (default OSS)"]
    SearXNG["SearXNG Search (default OSS)"]
    Ext["Optional Paid Providers (disabled by default)"]

    Browser <-->|"HTTPS / WSS / WebRTC"| Nginx
    Nginx <--> API
    API --> Voice
    API --> PG
    API -.-> Qdrant
    API -.-> Redis
    Voice --> Whisper
    Voice --> Ollama
    Voice --> Piper
    API --> SearXNG
    API -.->|"Only if ENABLED=true"| Ext
```

---

## 2. Backend Layered Architecture (`backend/app/`)

```text
backend/app/
├── core/              # Centralized Pydantic config, constants, provider & security config, logging, errors
├── database/          # Async SQLAlchemy engine, session lifecycle, RLS helper, base mixins
├── models/            # Normalized SQLAlchemy 2.0 ORM models (19+ required SaaS tables)
├── schemas/           # Strict Pydantic v2 request/response DTOs
├── repositories/      # Data access layer enforcing organization tenant isolation
├── services/          # Business logic (auth, agents, conversations, analytics, billing, audit, API keys)
├── providers/         # Provider-independent abstract interfaces + concrete adapters
│   ├── llm/           # Ollama (default), OpenAI, Gemini, Groq, OpenAI-compatible
│   ├── stt/           # faster-whisper (default), whisper.cpp, optional external
│   ├── tts/           # Piper (default), optional external (ElevenLabs, OpenAI)
│   ├── search/        # SearXNG (default), optional external
│   ├── embeddings/    # Local sentence-transformers / deterministic fallback, optional OpenAI
│   └── payment/       # Razorpay & Stripe (active ONLY when PAYMENT_ENABLED=true)
├── agents/            # Agent engine, permission-checked tool executor, SSRF guard, restricted DB tool
├── voice/             # Pipecat voice pipeline, WebRTC/WS session manager, VAD, barge-in, real latency
├── rag/               # Multi-format parsers (PDF/DOCX/TXT/CSV/XLSX/JSON/MD/HTML), chunker, vector store
├── integrations/      # Optional telephony (Twilio/Plivo/FreeSWITCH) & external connectors
├── middleware/        # Security headers, rate limiting, request ID, tenant context
├── workers/           # Async background ingestion queue (non-blocking for voice sessions)
├── api/               # Versioned FastAPI routers (`/api/v1/*`) + dependency injection
├── utils/             # Shared DRY helpers (pagination, validation, crypto, formatting)
└── main.py            # FastAPI app factory, lifespan, CORS, exception handlers, Prometheus /metrics
```

---

## 3. Frontend Architecture (`frontend/src/`)

```text
frontend/src/
├── config/            # Centralized brand, app, theme, colors, feature-flags, navigation, API config
├── types/             # Shared TypeScript interfaces matching FastAPI OpenAPI schemas
├── services/          # Centralized Axios API client, interceptors, typed resource services
├── stores/            # Zustand stores (auth, theme, voice playground session)
├── hooks/             # Reusable hooks (WebRTC/WS voice client, debounce, queries)
├── layouts/           # Responsive AppLayout (Sidebar + TopBar) & AuthLayout
├── components/        # Reusable UI primitives (shadcn/ui style) + feature components
├── pages/             # Overview, Agents, Playground, KnowledgeBase, Conversations, Analytics,
│                      # Integrations, Team, ApiKeys, Settings, Billing (gated), Auth pages
├── routes/            # React Router v6 route definitions & protected route guards
├── utils/             # Formatting, validation, error extraction, class-name helpers
├── styles/            # Tailwind CSS variables & design tokens (light + dark mode)
├── App.tsx
└── main.tsx
```

---

## 4. Real-Time Voice Pipeline

```text
Browser Microphone
   │ (WebRTC audio track or WebSocket PCM frames)
   ▼
Pipecat Session Pipeline
   ├─ Silero VAD (speech start/end detection + barge-in trigger)
   ├─ STT Adapter (faster-whisper / whisper.cpp / optional external)
   ├─ Context Builder (conversation history → agent KB RAG → allowed tools → optional SearXNG)
   ├─ LLM Adapter (Ollama streaming tokens / optional external)
   ├─ Pronunciation & Response Formatter
   ├─ TTS Adapter (Piper streaming audio / optional external)
   └─ Interruption Controller (cancels active LLM + TTS task & clears audio buffer immediately)
   │ (WebRTC / WS audio stream + JSON telemetry events)
   ▼
Browser Speaker + Live Transcript + Real Latency Panel
```

Latency metrics (`stt_ms`, `llm_ttft_ms`, `tts_ttfb_ms`, `total_ms`) are captured via monotonic clocks (`time.perf_counter()`). If a stage does not execute (e.g., cached or text-only turn), its latency is recorded as `null` — never fabricated.

---

## 5. Multi-Tenancy & Security Model

- Every tenant-owned table includes `organization_id` (indexed FK to `organizations.id`).
- PostgreSQL Row-Level Security (RLS) policies are included in Alembic migrations (`SET LOCAL app.current_org_id = ...`).
- All repository queries explicitly filter by `organization_id` (defense in depth for both PostgreSQL and SQLite test runs).
- Passwords use **Argon2id**; API keys use prefix-indexed **SHA-256** verification; integration/provider secrets are encrypted with **Fernet** derived from `ENCRYPTION_KEY`.
- Tool execution enforces per-agent allowlists, Pydantic argument validation, execution timeouts, domain allowlists, SSRF IP blocking (loopback, link-local, RFC1918, metadata IPs), and audit logging.
