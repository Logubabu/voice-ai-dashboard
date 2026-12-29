# Deployment Guide — Mithra Voice AI

**Company:** UNIQ MIND TECH  
**Product:** Mithra Voice AI

---

## 1. Prerequisites
- Docker 24+ and Docker Compose v2+
- Minimum VPS (Core Mode): **2 vCPU / 2 GB RAM / 20 GB disk**
- Local AI Mode (`Ollama` + `faster-whisper` + `Piper`): **4+ vCPU / 8+ GB RAM** (GPU optional)

---

## 2. Quick Start (Free / Open-Source Core Mode)

```bash
cp .env.example .env
# Set strong JWT_SECRET_KEY, ENCRYPTION_KEY, POSTGRES_PASSWORD in .env
docker compose up -d
```

Core services started (lightweight by default):
- `postgres` — PostgreSQL 16 (internal network + persistent volume)
- `backend` — FastAPI + Pipecat backend (runs Alembic migrations on startup)
- `frontend` — React + Vite static bundle served via Nginx
- `nginx` — Reverse proxy on port `80` (WebSocket + WebRTC signaling friendly)

Open `http://localhost` (API docs at `http://localhost/api/docs`).

---

## 3. Optional Docker Compose Profiles

### Local Open-Source AI Stack (`ollama`, `qdrant`, `searxng`, `redis`)
```bash
docker compose --profile local-ai up -d
# Pull a compact open-weight LLM into Ollama:
docker compose exec ollama ollama pull llama3.2:3b
```

### Monitoring Stack (`prometheus`, `grafana`)
```bash
docker compose --profile monitoring up -d
```
- Prometheus: `http://localhost:9090` (binds internal or localhost only in production)
- Grafana: `http://localhost:3001` (change `GRAFANA_ADMIN_PASSWORD`)

### Full Stack
```bash
docker compose --profile local-ai --profile monitoring up -d
```

---

## 4. Activating Optional Paid AI Providers

All paid providers default to `false` and are never invoked unless explicitly enabled:

```env
OPENAI_ENABLED=true
OPENAI_API_KEY=your-key
LLM_PROVIDER=openai
```

Supported flags: `OPENAI_ENABLED`, `GEMINI_ENABLED`, `GROQ_ENABLED`, `ELEVENLABS_ENABLED`, `DEEPGRAM_ENABLED`. Startup validates that any enabled paid provider has non-empty credentials; invalid/missing keys raise a clear configuration error instead of failing silently.

---

## 5. Activating Optional Payment Gateway

Default: `PAYMENT_ENABLED=false` (free mode, billing UI hidden, no payment credentials required).

```env
PAYMENT_ENABLED=true
PAYMENT_PROVIDER=razorpay # or stripe
RAZORPAY_KEY_ID=...
RAZORPAY_KEY_SECRET=...
RAZORPAY_WEBHOOK_SECRET=...
```

For Stripe:
```env
PAYMENT_ENABLED=true
PAYMENT_PROVIDER=stripe
STRIPE_SECRET_KEY=...
STRIPE_WEBHOOK_SECRET=...
```

---

## 6. Local Development (Without Docker)

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## 7. Production Deployment Checklist
- [ ] Replace `JWT_SECRET_KEY`, `ENCRYPTION_KEY`, and `POSTGRES_PASSWORD` with strong random values.
- [ ] Configure TLS/HTTPS via Nginx + Let's Encrypt (Certbot) or reverse proxy.
- [ ] Set `CORS_ORIGINS` to your exact production domain(s) only.
- [ ] Keep PostgreSQL, Redis, Qdrant, Ollama, and SearXNG on the internal Docker network (no public ports).
- [ ] Schedule automated `pg_dump` backups with restore verification.
- [ ] Enable Prometheus + Grafana monitoring profile and alerts.
- [ ] Rotate all secrets previously exposed in the legacy `saas_voice_ai_dashboard` repository.
