# Oracle Cloud Infrastructure (OCI) Deployment Guide — Mithra AI

**Company:** UNIQ MIND TECH  
**Product:** MITHRA AI  

---

## 1. Three-Part Independent Deployment Topology

| Application | Repository | Suggested Domain | Runtime |
|---|---|---|---|
| **SaaS Dashboard Frontend** | `Logubabu/voice-ai-dashboard` | `https://app.example.com` | Nginx static SPA (Docker) |
| **Voice AI Assistant Frontend** | `Logubabu/voice-ai-fe` | `https://voice.example.com` | Nginx static SPA (Docker) |
| **Consolidated Backend** | `Logubabu/voice-ai-be` | `https://api.example.com` | FastAPI + Uvicorn (Docker) + PostgreSQL 16 |

Each repository has its own `Dockerfile`, `.env.example`, `health` check, and `.github/workflows/` pipeline so any service can be deployed, restarted, or rolled back independently.

---

## 2. Low-Cost OCI Sizing & Optional Profiles

- **Core Control Plane (API + PostgreSQL + 2 Frontends):** OCI Ampere A1 (`VM.Standard.A1.Flex`, 2 OCPU / 8 GB RAM) or `VM.Standard.E4.Flex` (2 OCPU / 8 GB RAM), 50 GB Boot Volume.
- **Heavy Local AI Inference (Ollama / faster-whisper / Piper / Qdrant):** Optional `--profile local-ai` on a dedicated GPU/high-RAM node (16–32 GB RAM) or external self-hosted endpoint (`OLLAMA_BASE_URL`, `TINY_ASR_URL`, `OMNI_VOICE_URL`). Never start heavy AI containers on a small control-plane VPS by default.
- **Telephony (Optional):** External SIP trunk / carrier costs are separate from open-source software licensing.

---

## 3. OCI VM & Reverse Proxy Setup

1. Open OCI Security List / NSG ingress ports `80/tcp` and `443/tcp` only (never expose PostgreSQL `5432` publicly).
2. Install Docker & Docker Compose plugin on Ubuntu/Oracle Linux.
3. Configure Nginx reverse proxy with Let's Encrypt TLS (`certbot`) routing `app.example.com` → dashboard container, `voice.example.com` → voice-fe container, and `api.example.com` → backend `:8000` (with WebSocket `Upgrade` headers).
4. Configure automated PostgreSQL `pg_dump` cron backups and Alembic rollback (`alembic downgrade -1`) before schema upgrades.
