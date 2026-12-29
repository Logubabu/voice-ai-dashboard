# Migration Plan — Legacy Sharyx to Mithra Voice AI

**Company:** UNIQ MIND TECH  
**Product:** Mithra Voice AI

---

## 1. Migration Strategy

A **clean-slate rewrite** in this repository (`d:\Projects\Voice_AI_python`) preserves 100% of audited core SaaS, voice AI, RAG, tool-calling, multi-tenancy, analytics, and optional billing features while eliminating:
- Legacy Node/NestJS + Python split duplication.
- Paid-only mandatory API dependencies.
- Committed secrets, ad-hoc debug scripts, and duplicate frontend apps.
- Broken auth guards, random latency fakes, and random fallback RAG embeddings.

---

## 2. Execution Phases

| Phase | Scope | Status |
| --- | --- | --- |
| 1 | Complete repository audit (backend, frontend, client-dashboard, voice-agent, core, infra, docs) | Completed |
| 2 | Write 10 audit & migration docs under `docs/` | Completed |
| 3 | Monorepo structure, centralized configs, `.gitignore`, `.env.example` | In Progress |
| 4 | Backend foundation (FastAPI, Pydantic Settings, constants, error handling, logging, health) | Pending |
| 5 | Normalized PostgreSQL SQLAlchemy 2.0 models + Alembic migrations + RLS policies | Pending |
| 6 | Auth (Argon2id, JWT, refresh rotation, verification, reset), RBAC, multi-tenancy, team invites | Pending |
| 7 | Provider abstraction system (LLM, STT, TTS, Search, Embeddings, Payment) with strict paid-provider gating | Pending |
| 8 | Real-time Pipecat voice engine (WebRTC + WS, VAD, barge-in, streaming, real latency) | Pending |
| 9 | Modular AI agent & tool-calling engine (permissions, SSRF guard, restricted DB query, audit) | Pending |
| 10 | Knowledge Base & RAG (8 file formats, background ingestion, local embeddings, Qdrant + fallback, citations) | Pending |
| 11 | React + Vite + TS + Tailwind dashboard (all 10+ navigation sections, dark/light theme, centralized branding) | Pending |
| 12 | Interactive Voice Playground (real WebRTC/WS connection, live transcript, interrupt, latency, KB/tool test) | Pending |
| 13 | Conversation management (search, filters, transcript export, consent-gated recording, retention) | Pending |
| 14 | Real analytics (daily/weekly/monthly, duration, latency, agent/provider usage, error/completion rates) | Pending |
| 15 | API key management (create, revoke, expire, usage tracking, rate limiting, OpenAPI docs) | Pending |
| 16 | Optional payment gateway (`PAYMENT_ENABLED=false` default; Razorpay + Stripe + signed idempotent webhooks) | Pending |
| 17 | Docker Compose (core + `local-ai` + `monitoring` profiles), multi-stage Dockerfiles, Nginx | Pending |
| 18 | Security hardening (CORS, rate limits, headers, Fernet vault, SSRF guard, WS auth, audit logs) | Pending |
| 19 | SonarQube (`sonar-project.properties`), Ruff, Black, MyPy, ESLint, Prettier, GitHub Actions CI | Pending |
| 20 | Automated backend (Pytest) + frontend (Vitest/RTL) test suites across scenarios A–M | Pending |
| 21 | Final documentation updates, testing report, known limitations, verification | Pending |

---

## 3. Data Migration & Rollback Strategy (Existing Production DBs)

1. **Backup first:** `pg_dump -Fc --no-owner --no-acl billing_saas_prod > backup_$(date +%Y%m%d).dump`.
2. **Schema transformation map:**
   - `tenant` + `organization` + `workspace` → normalized `organizations` + `organization_members` (mapping `tenant_id`/`workspace_id` metadata in `settings` JSONB).
   - `user` (legacy AES password) → `users` with forced password reset flag (`must_reset_password = true`) or seamless Argon2id re-hash on first verified login; **never** carry reversible AES passwords forward.
   - `agent` + `agent_llm` + `agent_stt` + `agent_tts` → `agents` + `agent_configurations`.
   - `call` + `call_transcript` + `call_events` + `call_analytics` → `conversations` + `conversation_messages` + `usage_records`.
   - `knowledge_base` + `knowledge_base_file` + `tool_embedding` → `knowledge_bases` + `documents` + `document_chunks` (re-embedded into Qdrant using local embedding model).
   - `plan` + `subscription` + `razorpay_payments` → `subscriptions` + `payments` (consolidated single currency-aware schema).
3. **Rollback:** Keep legacy DB snapshot intact until acceptance tests pass; Alembic provides `alembic downgrade base` for schema rollback.

---

## 4. Follow-On Feature Migration Tasks (Tracked, Not Silently Dropped)

- **Phase M2:** Re-implement visual Workflow Canvas (with auth + real async workers), Outbound Campaigns (backed by telephony adapters), Embeddable Web Widget SDK (using `/api/v1/voice`), and WhatsApp BSP module.
- **Phase M3:** Optional Shopify webhook connector, external voice cloning adapters (ElevenLabs/Cartesia or local XTTS), full OAuth calendar/CRM connectors (Google Calendar, Zoho, HubSpot, Slack).
