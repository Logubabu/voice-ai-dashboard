# Six-Repository Audit — Mithra AI Platform

**Company:** UNIQ MIND TECH  
**Product:** MITHRA AI  
**Audit Date:** 2027-01-01  

---

## 1. Audited Repositories

| # | Repository | Role in Platform | Current State | Migration Decision |
|---|---|---|---|---|
| 1 | `https://github.com/Logubabu/voice-ai-dashboard` | **Target SaaS Dashboard Frontend** | Contains earlier Mithra Voice AI monorepo (`backend/`, `frontend/`, `docs/`, `infrastructure/`) at commit `e5ede8c` (`main` & `back-up-01-01-2027`). 9 backend pytest tests & 4 frontend vitest tests pass. | Retain as **SaaS Dashboard Frontend** repo. Migrate `backend/` into `voice-ai-be`, remove backend from this repo after verification, and extend `frontend/` with API-key/entitlement, 4-category usage, Telecalling, Voice Bridge, Uptime Intelligence, and CRM/Appointments UIs. |
| 2 | `https://github.com/Logubabu/voice-ai-fe` | **Target Voice AI Assistant Frontend** | Empty repository. | Build as independently deployable React + Vite + TypeScript + Tailwind + WebRTC/WebSocket/Pipecat client app with API-key access (`X-API-Key`), SEO, motion UI, Tiny ASR & Omni Voice support. |
| 3 | `https://github.com/Logubabu/voice-ai-be` | **Target Consolidated Backend** | Empty repository. | Consolidate `voice-ai-dashboard/backend` + reusable modules from `voice_ai_poc` + templates from `sharyx_backend`, and implement API-key/entitlement enforcement, 4-category usage metering, Telecalling & Sales Agent, Voice Bridge, Uptime Intelligence, CRM/Appointments, Tiny ASR, and Omni Voice. |
| 4 | `https://github.com/Logubabu/voice_ai_poc` | Reference — Working Voice AI POC | Active FastAPI + Pipecat backend (`app/pipeline.py`, `app/transport.py`, `app/routers/{knowledge_base,callbacks}.py`, `app/noise_cancellation/{rnnoise,webrtc_ns}.py`, `app/services/search/*`, `app/telephony/{freeswitch,twilio}*`, `app/callbacks/*`) + React 19 + `@pipecat-ai/client-react` frontend. | **Reuse** working Pipecat WebRTC/FreeSWITCH transport logic, noise cancellation (`rnnoise`/`webrtc_ns`), callbacks scheduler, multi-provider web search (`searxng`, `duckduckgo`, etc.), and `@pipecat-ai/client-react` patterns. Fix/exclude silent paid-provider fallbacks. |
| 5 | `https://github.com/Logubabu/voice-agent` | Reference — TypeScript Voice Agent SDK | Contains `sharyx-voice-agent` TypeScript SDK, `create-sharyx-agent` CLI, `sharyx-web-example`, `sharyx-telephony-example`. | **Reference only** for SDK/client event contracts & Twilio media stream patterns. Do not reuse `Sharyx` branding or Node runtime in Python backend. |
| 6 | `https://github.com/Logubabu/sharyx_backend` | Reference — Legacy NestJS Backend | NestJS + TypeORM backend with `Assets/MailTemplate/*.hbs` (contains `Sharyx` branding), `AuditLog.decorators.ts`, `Product`/`Order` tables, committed `.env` & `dist/`. | **Reference only** for email template structure (rebranded to Mithra AI / UNIQ MIND TECH) and audit log patterns. Do not migrate NestJS runtime or committed secrets. |

---

## 2. Duplicate & Conflicting Implementations Resolved

| Domain | Conflicting Sources | Source of Truth |
|---|---|---|
| Auth, Multi-tenancy, RBAC | `voice-ai-dashboard/backend` (FastAPI + Argon2id + JWT) vs `sharyx_backend` (NestJS + AES) | `voice-ai-dashboard/backend` → `voice-ai-be` |
| Voice Pipeline & Pipecat | `voice-ai-dashboard/backend/app/voice/` vs `voice_ai_poc/backend/app/pipeline.py` | Merged in `voice-ai-be` (open-source defaults + `voice_ai_poc` WebRTC/FreeSWITCH/noise-cancellation/callbacks) |
| Web Search | `voice-ai-dashboard` (`searxng`) vs `voice_ai_poc` (`searxng`, `duckduckgo`, `brave`, `tavily`, `serper`) | Merged in `voice-ai-be` (`searxng` default, optional others) |
| Knowledge Base & RAG | `voice-ai-dashboard/backend/app/rag/` vs `voice_ai_poc/backend/knowledge_base/` | Merged in `voice-ai-be` (multi-format parsers + reranking + Qdrant/local fallback) |
| Branding | `Sharyx` / `sharyx` in `sharyx_backend`, `voice-agent` | Replaced with `UNIQ MIND TECH` / `MITHRA AI` via centralized `brand.config.ts` & `config.py` |

---

## 3. Security Findings Across Reference Repos

- `sharyx_backend` has a committed `.env` file and `Sharyx` logos/templates; excluded from migration.
- `voice_ai_poc` has `CORS_ALLOW_ALL = True` and silent fallback from Sarvam to Groq in `stt.py`; fixed in `voice-ai-be` (strict CORS env config, zero silent paid-provider fallbacks).
- All 3 working repos enforce strict `.gitignore` for `.env*` (except `.env.example`) and never expose backend secrets to frontends.
