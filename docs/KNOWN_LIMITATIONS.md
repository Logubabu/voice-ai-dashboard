# Known Limitations & Follow-On Tasks

**Company:** UNIQ MIND TECH  
**Product:** Mithra Voice AI

1. **Optional Heavy Local Voice Binaries:** `faster-whisper`, `whisper.cpp`, `piper`, `ollama`, and `sentence-transformers` require multi-hundred-MB model weights downloaded at runtime (via `--profile local-ai` or host install). When these local services/binaries are not running in the test/dev environment, provider health checks accurately report `unavailable` rather than returning fabricated audio or fake latency numbers.
2. **Browser WebRTC vs TURN:** Peer-to-peer WebRTC works on localhost and standard NAT networks via STUN. Strict corporate symmetric NATs require configuring an optional self-hosted `coturn` TURN server (`VITE_TURN_URL`).
3. **PSTN Telephony Adapters:** Twilio, Plivo, Vonage, and FreeSWITCH (SIP) require external carrier credentials or a dedicated FreeSWITCH instance. The adapter boundary is preserved under `backend/app/integrations/telephony.py` and tracked in `docs/FEATURE_INVENTORY.md`.
4. **Phase M2/M3 Legacy Extensions:** Outbound Campaigns, WhatsApp BSP module, Visual Workflow Canvas v2 (legacy backend had unauthenticated endpoints and stub workers), Shopify webhook connector, Voice Cloning, and third-party OAuth CRM sync are documented as follow-on migration phases in `docs/MIGRATION_PLAN.md` so no legacy feature is silently forgotten.
5. **Local SQLite Test Mode:** Automated CI/unit tests run against async SQLite (`aiosqlite`) for zero-external-service reproducibility, while Alembic migrations and production target PostgreSQL 16 (including PostgreSQL Row-Level Security policies).
6. **Legacy Secret Rotation:** Credentials exposed in `Logubabu/saas_voice_ai_dashboard` (GCP service accounts, AWS IAM keys, RDS passwords, AI API keys, Grafana credentials) were **not** copied into this repository and must be rotated in their respective cloud consoles.
