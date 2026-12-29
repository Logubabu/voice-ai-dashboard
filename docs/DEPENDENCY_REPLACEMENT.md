# Dependency Replacement & Licensing Audit

**Company:** UNIQ MIND TECH  
**Product:** Mithra Voice AI

Every paid/commercial dependency discovered in `Logubabu/saas_voice_ai_dashboard` was audited and either replaced by an open-source default or isolated behind an optional disabled-by-default provider adapter.

| Requirement | Legacy Dependency (Paid / Commercial) | New Default (OSS) | License & Commercial Use | Optional Paid Adapter |
| --- | --- | --- | --- | --- |
| Voice Orchestration | Forked `pipecat-ai` 0.0.102–104 | `pipecat-ai` (modular wrapper) | BSD-2-Clause (commercial OK) | — |
| Backend Runtime | NestJS 11 + Node.js + separate Python bots | Python 3.12 + FastAPI + Uvicorn | MIT / BSD-3 (commercial OK) | — |
| Frontend Framework | Dual React apps (`frontend` + `client-dashboard`) | Single React + Vite + TS + Tailwind + shadcn/ui | MIT (commercial OK) | — |
| Primary Database | AWS RDS PostgreSQL | Self-hosted PostgreSQL 16 | PostgreSQL License (commercial OK) | Managed PG optional |
| Vector Database | Postgres JSONB float arrays (no index) | Qdrant (+ local NumPy cosine fallback) | Apache 2.0 (commercial OK) | Qdrant Cloud optional |
| Cache / PubSub | AWS ElastiCache Redis | Self-hosted Redis 7 (optional) | BSD-3 / RSALv2 (check version; `redis:7-alpine`) | — |
| Speech-to-Text (STT) | Deepgram, Sarvam, Soniox, Smallest AI, Google STT | `faster-whisper` / `whisper.cpp` | MIT (commercial OK) | OpenAI / Deepgram (`enabled=false`) |
| Text-to-Speech (TTS) | ElevenLabs, Cartesia, Sarvam, Smallest, Vakyam, Google TTS | `piper` | MIT (commercial OK; check individual voice model licenses) | ElevenLabs / OpenAI (`enabled=false`) |
| VAD | Silero VAD + ai-coustics Quail (paid license) | Silero VAD | MIT (commercial OK) | Optional noise filter |
| LLM | OpenAI, Google Gemini, Vertex AI, Groq, Anthropic | Ollama (local open-weight models) | MIT (commercial OK; verify model weights license) | OpenAI, Gemini, Groq, OpenAI-compatible (`enabled=false`) |
| Embeddings | OpenAI `text-embedding-3-small` (+ random bug) | Local `sentence-transformers` (with deterministic hash-embed fallback when model absent) | Apache 2.0 (commercial OK) | OpenAI (`enabled=false`) |
| Web Search | Disabled scraper | SearXNG | AGPL-3.0 (self-hosted service over HTTP) | External search API (`enabled=false`) |
| Authentication | Custom JWT + Google OAuth + AES passwords | Self-hosted JWT + Argon2id + refresh token rotation | MIT (`argon2-cffi`, `python-jose`/`PyJWT`) | Google OAuth optional |
| File / Object Storage | AWS S3 (`boto3` / `@aws-sdk/client-s3`) | Local filesystem storage (MinIO compatible in Docker) | AGPL-3.0 (MinIO) / Local FS | S3-compatible optional |
| Reverse Proxy | AWS ALB / NLB | Nginx | BSD-2-Clause (commercial OK) | — |
| Monitoring | AWS CloudWatch + AMP + YACE | Prometheus + Grafana (optional profile) | Apache 2.0 / AGPL-3.0 (service) | — |
| Error Tracking | Custom DB `error_log` | Structured JSON logs + GlitchTip-compatible DSN hook | MIT (optional) | — |
| Payments | Mandatory dual USD/INR Razorpay | **Disabled by default (`PAYMENT_ENABLED=false`)** | — | Razorpay / Stripe (optional) |
| Telephony | Twilio, Plivo, Vonage | Browser WebRTC + WebSockets (core) | W3C / RFC open standards | FreeSWITCH (MPL-1.1), Twilio/Plivo (optional) |
| Encryption | CryptoJS MD5 KDF (`Salted__`) | `cryptography` Fernet (AES-128-CBC + HMAC-SHA256) | Apache 2.0 / BSD | — |
| Password Hashing | Reversible AES (`CryptoJS`) | `argon2-cffi` (Argon2id) | MIT | — |

## Notes on Commercial Use & Model Weights
- **Piper voice models** and **Ollama LLM weights** carry their own per-model licenses (e.g., Apache 2.0, Llama Community, CC-BY, MIT). Verify the selected model before commercial redistribution.
- **Zero mandatory paid keys:** Starting Mithra Voice AI with default `.env` requires **zero** OpenAI, Gemini, Groq, ElevenLabs, Deepgram, Cartesia, Twilio, AWS, Razorpay, or Stripe credentials.
