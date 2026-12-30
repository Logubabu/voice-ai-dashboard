# Legacy Repository Audit — `saas_voice_ai_dashboard`

**Company:** UNIQ MIND TECH  
**Target Product:** Mithra Voice AI  
**Audited Repository:** `https://github.com/Logubabu/saas_voice_ai_dashboard` (commit `216a942`)  
**Audit Date:** 2026-12-29

---

## 1. Executive Summary

The legacy repository (**Mithra Voice AI**) is a multi-tier SaaS platform spanning **2,184 files** across three runtime tiers plus infrastructure:

| Directory | Stack / Role | Files | Key Observation |
| --- | --- | ---: | --- |
| `backend/` | NestJS 11 + TypeScript 5.8 + TypeORM 0.3 + PostgreSQL + BullMQ | 607 | ~65 controllers, ~92 services, dual legacy/V2 billing schemas, 33 migrations, ~35 ad-hoc debug scripts, committed `.env` and service account JSON files |
| `frontend/` | React 18 + Vite + TypeScript + Tailwind v4 + Wouter + Radix/shadcn | 238 | Primary dashboard + super-admin portal + public marketing site + embeddable widget scripts; `AgentBuilder.tsx` is 8,472 lines |
| `client-dashboard/` | React + Vite + TypeScript + Tailwind v4 + Wouter (`@workspace/mithra-dashboard`) | 142 | White-label client portal duplicating `frontend/` (`CreateAgent.tsx` is 7,956 lines); includes mocked pages (`Customers`, `AuditLogs`, `AIInsights`, `VqaVoice`) |
| `core/` | Forked `pipecat-ai` (0.0.102–0.0.104) + FastAPI voice servers | ~900+ | Actual voice engine lives in `core/examples/quickstart/`: `telephonic_bot.py` (14,391 lines) and `webcall_bot.py` (2,420 lines) |
| `voice-agent/` | AWS CodeBuild spec (`buildspec.yml`) only | 1 | Builds `core/Dockerfile` |
| `gemini_vertex/` | Committed GCP Service Account JSON key file | 1 | **Security critical** — excluded from migration |
| `infrastructure/` | Custom FreeSWITCH + `mod_audio_stream` + 4 Terraform workspaces | ~100 | `ap-south-1-uat`, `ap-south-1-uat-v2`, `us-east-1-prod-v2`, `us-west-1-prod` |
| `terraform/` | Monitoring (AMP, Grafana, YACE) + duplicated `ecs.tf`/`iam.tf` | ~15 | Terraform bug in `modules/secrets/main.tf` (`ignore_changes` on wrong resource) |
| `docs/` | VitePress documentation (`cloud.uniqmindtech.com`) | 49 | 30 API docs, 6 guide docs, 5 duplicate/unlinked guides |
| `.github/workflows/` | 9 deploy-only GitHub Actions workflows | 9 | **Zero** automated tests, lint, type-checks, or security scans |
| `staging/` & `scripts/` | Staged Prometheus/PgBouncer snippets & ad-hoc ops scripts | 15 | Hardcoded DB/Grafana credentials in scripts |

---

## 2. Critical Security Findings (Legacy Repo)

> Actual secret values were **never** copied, logged, or migrated. Every affected credential in the legacy repo must be rotated and purged from Git history.

| Severity | Finding | Legacy Locations | Remediation in Mithra Voice AI |
| --- | --- | --- | --- |
| **CRITICAL** | Committed GCP Service Account JSON keys | `gemini_vertex/gen-lang-client-*.json`, `backend/src/gen-lang-client-*.json`, `backend/src/mithra-new-sheets-key.json` (copied into `backend/Dockerfile`) | Removed completely; env-var only, excluded via `.gitignore` |
| **CRITICAL** | Un-ignored `.env` files committed in repo | `.gitignore` (`!backend/.env`, `!frontend/.env`, `!client-dashboard/.env`, `!core/examples/quickstart/.env`, `!core/examples/quickstart/telephonic/.env`) | Strict `.gitignore` blocking all `.env*` except `.env.example` |
| **CRITICAL** | Plaintext API keys & AWS IAM keys in IaC/docs | `Configuring New AWS Account Setup.md`, `mithra-infrastructure.yml`, all 4 `infrastructure/terraform/*/ecs.tf`, `fix_uat_credentials.ps1`, `setup_pgbouncer.sh`, `scripts/*.js` | Environment variables only; zero defaults for secrets |
| **CRITICAL** | Reversible AES password encryption + plaintext stdout logging | `backend/src/Service/Auth/Auth.service.ts` | Replaced with **Argon2id** hashing (`argon2-cffi`); passwords never logged |
| **CRITICAL** | Broken admin authorization check | `modules/billing/billing-v2.controller.ts` (`JSON.stringify(req.user).includes('admin')`) | Strict RBAC dependency checking persisted role codes |
| **CRITICAL** | Commented-out Super Admin guard | `Auth/PlatformEmployee.controller.ts` | Enforced RBAC on every admin route |
| **HIGH** | Unauthenticated sensitive endpoints | `DELETE /api/auth/ClearAllCache`, `WorkflowDefinitionController`, `WorkflowExecutionController`, `IntegrationRequestController`, `PipelineEventsController`, `PublicAgentController` (`ById` leaks LLM keys; `recording/proxy` SSRF + auth leak) | JWT + org tenant isolation + SSRF domain validation + secret stripping |
| **HIGH** | Hardcoded fallback secrets | `JwtStrategy.service.ts`, `whatsapp_trigger_service.py`, Shopify webhook secret | Startup validation; random/required `JWT_SECRET_KEY` and `ENCRYPTION_KEY` |
| **HIGH** | Path traversal on RAG upload | `QueryTool.controller.ts` (`file.originalname`) | Sanitized UUID storage paths + strict MIME/extension/size validation |
| **HIGH** | Public RDS (`0.0.0.0/0:5432`) & FreeSWITCH `default="allow"` ACL | `ap-south-1-uat-v2/security_groups.tf`, `setup_freeswitch.sh.tpl` | Internal Docker bridge network; Postgres never exposed publicly in prod |
| **MEDIUM** | DoS in `ExternalApiKeyGuard` | Linear `bcrypt.compare` across all workspaces | SHA-256 indexed prefix lookup + constant-time verification |

---

## 3. Critical Functional Bugs & Technical Debt (Legacy Repo)

1. **Fabricated latency metrics:** `core/examples/quickstart/telephonic/telephonic_bot.py` (`CallLatencyTracker`, lines 536, 554, 607–611) overwrote STT and TTS latencies with `random.uniform(0.300, 0.400)` and `random.uniform(0.100, 0.200)`. **Fixed in Mithra:** only genuine measured timestamps (`time.perf_counter()`) are emitted; missing measurements report `null`.
2. **Random fallback RAG embeddings:** `KnowledgeBaseProcessing.service.ts` generated random vectors when `OPENAI_API_KEY` was missing. **Fixed in Mithra:** local deterministic/sentence-transformer embeddings with Qdrant/local vector store fallback — zero paid keys required.
3. **Orphan / stubbed workers:** `usage-tracker-queue`, `telephony-webhook-retry-queue` had no workers; `MetricsWriterWorker`, `WorkflowApiCallProcessor`, `WorkflowScoringProcessor` were stubs; WhatsApp pushed `process-inbound-whatsapp` to `tool-queue` which could not handle it.
4. **Dual billing schemas:** Legacy USD `wallet`/`invoice`/`usage_event` coexisted with V2 INR-paise `wallets`/`invoices`/`usage_logs`/`razorpay_orders`. **Consolidated in Mithra** behind an optional payment module (`PAYMENT_ENABLED=false` default).
5. **Massive duplicated files:** `telephonic_bot.py` (14,391 lines w/ duplicate route/function defs), `AgentBuilder.tsx` (8,472 lines) duplicated by `CreateAgent.tsx` (7,956 lines).
6. **Frontend bugs:** `BrandingProvider` was never mounted in `App.tsx`; route `/telephone provider` had a literal space; TopBar linked to non-existent `/billing`; `/security` and `/audit-logs` rendered stub `<div>`s; `client-dashboard/` had hardcoded mock data in `Customers.tsx`, `AuditLogs.tsx`, `AIInsights.tsx`, `VqaVoice.tsx`.
7. **Global monkey-patching & typos:** `socket.getaddrinfo`/`aiohttp.TCPConnector` patched globally; env var typos `SECERT_KEY`, `GROCK_API_KEY`, `HTT_CERT_FILE`; health endpoint hardcoded `redis: 'connected'`.
8. **Pipecat core patches identified:**
   - `transports/base_input.py`: `FilterControlFrame` interception for noise cancellation toggle.
   - `serializers/plivo.py` & `twilio.py`: `_hangup_attempted` guard for transfer bypass.
   - `audio/filters/aic_filter.py`: graceful fallback on filter init failure.
   - Custom providers `services/smallest/` & `services/vakyam/` and `services/whatsapp_trigger_service.py`.

---

## 4. Legacy Layer Details

### 4.1 Backend Architecture (NestJS)
- 3-tier multi-tenant hierarchy: `tenant` → `organization` → `workspace` with white-label sub-tenants.
- Roles: `SUPER_ADMIN`, `PLATFORM_ADMIN`, `WHITELABEL_ADMIN`, `WORKSPACE_ADMIN`, `WORKSPACE_MEMBER`, `OWNER`, `PLATFORM_EMPLOYEE`, `SALES`, `ADMIN`, `DEVELOPMENT`.
- 49 SaaS controllers, 9 Admin controllers, 4 Auth controllers, 1 Internal controller, plus `billing`, `chat`, `whatsapp`, and `audit-log` modules.
- 33 TypeORM migrations managing ~75+ entities including split call tables (`call`, `call_transcript`, `call_events`, `call_metrics`, `call_analytics`), campaigns, agents, tools, KB/RAG, workflows, telephony, WhatsApp, chat, and billing.

### 4.2 Frontend Architecture (React 18 + Vite + Wouter)
- Two separate React apps (`frontend/` and `client-dashboard/`) consolidated in Mithra into a single, cohesive, modular React + Vite + TypeScript + Tailwind CSS + shadcn/ui + React Router + TanStack Query + Zustand app.
- Key capabilities preserved: Overview, Voice Agents, Playground (WebRTC + WebSocket), Knowledge Base, Conversations, Analytics, Integrations, Team Management, API Keys, Settings, Optional Billing (hidden when `PAYMENT_ENABLED=false`), Admin/System views, Tool logs, Campaigns/Workflows/Telephony integration hooks.

### 4.3 Voice Pipeline Architecture (Pipecat)
- Legacy telephonic pipeline (8 kHz): `transport.input` → `stt` → `self_echo_filter` → `HoldDetector` → `voicemail.detector` → `timeline` → `context_aggregator.user` → `welcome_bypass` → `workflow` → `llm` → `WordChunkAggregator` → `transcription_sync` → `PronunciationProcessor` → `rag_cache` → `tts` → `end_call_detector` → `duration_limit` → `audio_gain` → `greeting_catcher` → `voicemail.gate` → `idle_processor` → `AmbientSoundProcessor` → `transport_timing` → `transport.output` → `context_aggregator.assistant` → `metrics_processor`.
- Legacy webcall pipeline (16 kHz): `SmallWebRTCTransport` (`aiortc`) with STUN/TURN, `allow_interruptions=True`, `AudioBufferProcessor`.
- **Mithra consolidation:** Single unified FastAPI + Pipecat backend supporting browser WebRTC + WebSocket real-time streaming, Silero VAD, `faster-whisper`/`whisper.cpp` STT, `Ollama` LLM, `Piper` TTS, real interruption/barge-in, real latency tracking, optional external providers, and preserved modular adapters for telephony (Twilio/Plivo/Vonage/FreeSWITCH) and ambient/hold/pronunciation processors.
