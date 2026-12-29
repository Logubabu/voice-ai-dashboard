# Mithra Voice AI

**Company:** UNIQ MIND TECH  
**Product:** Mithra Voice AI — Open-Source-First Voice AI SaaS Platform

Complete architectural rewrite of the legacy `saas_voice_ai_dashboard` repository using **Python 3.12 + FastAPI + Pipecat** on the backend and **React + Vite + TypeScript + Tailwind CSS** on the frontend.

## Highlights
- **Zero Mandatory Paid Dependencies:** Defaults to `Ollama` (LLM), `faster-whisper` (STT), `Piper` (TTS), `Silero VAD`, `SearXNG` (search), local embeddings, PostgreSQL, and optional Qdrant/Redis. All paid providers (`OpenAI`, `Gemini`, `Groq`, `ElevenLabs`, `Deepgram`) are disabled by default.
- **Optional Payment Gateway:** `PAYMENT_ENABLED=false` by default (full free mode, billing UI hidden). Supports Razorpay and Stripe with HMAC webhook verification and idempotency when enabled.
- **Multi-Tenant SaaS Security:** Argon2id password hashing, JWT access tokens + rotating refresh tokens, HTTP-only cookies, RBAC (`super_admin`, `admin`, `client`, `user`), organization-scoped isolation + PostgreSQL RLS, Fernet secret vault, SSRF-guarded tools, prefix-indexed API keys, and audit logs.
- **Real-Time Voice AI:** Pipecat pipeline abstraction over WebRTC & WebSocket with barge-in/interruption, live transcript streaming, and genuine monotonic latency telemetry (zero fabricated values).
- **Knowledge Base & RAG:** Multi-format parsing (PDF, DOCX, TXT, CSV, XLSX, JSON, MD, HTML), duplicate SHA-256 detection, background ingestion, Qdrant + local fallback vector search, and source citations.
- **Centralized Branding & Theme:** Company name, product name, logo, colors, navigation, and feature flags managed centrally.

## Quick Start (Docker Compose)

```bash
cp .env.example .env
# Edit JWT_SECRET_KEY, ENCRYPTION_KEY, POSTGRES_PASSWORD in .env
docker compose up -d
```

Optional profiles:
```bash
docker compose --profile local-ai up -d     # Ollama, Qdrant, SearXNG, Redis
docker compose --profile monitoring up -d   # Prometheus, Grafana
```

## Documentation
- [Repository Audit](docs/REPOSITORY_AUDIT.md)
- [Feature Inventory](docs/FEATURE_INVENTORY.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Migration Plan](docs/MIGRATION_PLAN.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [Environment Variables](docs/ENVIRONMENT_VARIABLES.md)
- [Dependency Replacement](docs/DEPENDENCY_REPLACEMENT.md)
- [Testing Report](docs/TESTING_REPORT.md)
- [Known Limitations](docs/KNOWN_LIMITATIONS.md)
