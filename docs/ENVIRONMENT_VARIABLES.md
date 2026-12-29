# Environment Variables Reference

**Company:** UNIQ MIND TECH  
**Product:** Mithra Voice AI

Never commit real `.env` files. Copy `.env.example` to `.env` and populate values securely.

## Core Application & Branding
| Variable | Default | Description |
| --- | --- | --- |
| `APP_NAME` | `Mithra Voice AI` | Product name exposed via public config |
| `COMPANY_NAME` | `UNIQ MIND TECH` | Company name exposed via public config |
| `ENVIRONMENT` | `development` | `development`, `staging`, or `production` |
| `DEBUG` | `false` | Verbose error details (must be `false` in prod) |
| `LOG_LEVEL` | `INFO` | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `API_V1_PREFIX` | `/api/v1` | API route prefix |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000,http://localhost` | Comma-separated allowed origins |

## Security & Authentication
| Variable | Default | Description |
| --- | --- | --- |
| `JWT_SECRET_KEY` | *(required in prod)* | HS256 signing secret (32+ random bytes) |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token TTL |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token TTL |
| `ENCRYPTION_KEY` | *(required in prod)* | Fernet secret source for encrypting API keys/integrations |
| `COOKIE_SECURE` | `false` | Set `true` behind HTTPS |
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | `120` | Default per-IP/key rate limit |

## Database, Vector Store, Cache & Storage
| Variable | Default | Description |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+asyncpg://mithra:mithra@localhost:5432/mithra_voice` | Primary SQLAlchemy async URL (supports SQLite for tests) |
| `QDRANT_ENABLED` | `false` | Use Qdrant vector DB when `true`, local store fallback otherwise |
| `QDRANT_URL` | `http://qdrant:6333` | Qdrant endpoint |
| `QDRANT_API_KEY` | *(empty)* | Optional Qdrant auth key |
| `REDIS_ENABLED` | `false` | Optional Redis cache / rate limiter / pubsub |
| `REDIS_URL` | `redis://redis:6379/0` | Redis URL |
| `STORAGE_BACKEND` | `local` | `local` or `minio` |
| `LOCAL_STORAGE_PATH` | `./storage` | Local directory for uploads & consent-gated recordings |
| `MAX_UPLOAD_SIZE_MB` | `25` | Max document upload size |

## AI Providers (Open-Source Defaults, Paid Disabled)
| Variable | Default | Description |
| --- | --- | --- |
| `LLM_PROVIDER` | `ollama` | `ollama`, `openai`, `gemini`, `groq`, `openai_compatible` |
| `STT_PROVIDER` | `faster_whisper` | `faster_whisper`, `whisper_cpp`, `openai`, `deepgram` |
| `TTS_PROVIDER` | `piper` | `piper`, `elevenlabs`, `openai` |
| `SEARCH_PROVIDER` | `searxng` | `searxng`, `disabled` |
| `EMBEDDING_PROVIDER` | `local` | `local`, `openai` |
| `OLLAMA_BASE_URL` | `http://ollama:11434` | Local Ollama endpoint |
| `OLLAMA_MODEL` | `llama3.2:3b` | Default Ollama model |
| `FASTER_WHISPER_MODEL` | `base` | Local Whisper model size |
| `WHISPER_CPP_URL` | *(empty)* | Optional whisper.cpp HTTP server URL |
| `PIPER_BINARY_PATH` | `piper` | Path to Piper TTS binary |
| `PIPER_MODEL_PATH` | *(empty)* | Path to Piper `.onnx` voice model |
| `SEARXNG_BASE_URL` | `http://searxng:8080` | Local SearXNG endpoint |
| `OPENAI_ENABLED` / `OPENAI_API_KEY` | `false` / *(empty)* | Optional OpenAI adapter |
| `GEMINI_ENABLED` / `GEMINI_API_KEY` | `false` / *(empty)* | Optional Gemini adapter |
| `GROQ_ENABLED` / `GROQ_API_KEY` | `false` / *(empty)* | Optional Groq adapter |
| `ELEVENLABS_ENABLED` / `ELEVENLABS_API_KEY` | `false` / *(empty)* | Optional ElevenLabs adapter |
| `DEEPGRAM_ENABLED` / `DEEPGRAM_API_KEY` | `false` / *(empty)* | Optional Deepgram adapter |

## Optional Payment Gateway
| Variable | Default | Description |
| --- | --- | --- |
| `PAYMENT_ENABLED` | `false` | Enables billing UI & payment API routes |
| `PAYMENT_PROVIDER` | `razorpay` | `razorpay` or `stripe` |
| `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` / `RAZORPAY_WEBHOOK_SECRET` | *(empty)* | Required only when `PAYMENT_ENABLED=true` and provider is `razorpay` |
| `STRIPE_SECRET_KEY` / `STRIPE_WEBHOOK_SECRET` | *(empty)* | Required only when `PAYMENT_ENABLED=true` and provider is `stripe` |

## Tool Calling & Security
| Variable | Default | Description |
| --- | --- | --- |
| `TOOL_HTTP_ALLOWED_DOMAINS` | *(empty = deny external)* | Comma-separated allowlist for REST API tools |
| `TOOL_EXECUTION_TIMEOUT_SECONDS` | `10` | Per-tool execution timeout |
| `ALLOW_PRIVATE_NETWORK_TOOLS` | `false` | Keep `false` in production (SSRF defense) |
| `RECORDING_RETENTION_DAYS` | `30` | Retention policy metadata for consent-gated recordings |

## Frontend Build Variables (`VITE_*`)
| Variable | Default | Description |
| --- | --- | --- |
| `VITE_API_BASE_URL` | `/api/v1` | Backend REST base URL |
| `VITE_WS_BASE_URL` | *(derived from location)* | WebSocket base URL for voice playground |
| `VITE_APP_NAME` | `Mithra Voice AI` | Optional brand override |
| `VITE_COMPANY_NAME` | `UNIQ MIND TECH` | Optional company override |
| `VITE_STUN_URL` | `stun:stun.l.google.com:19302` | Public STUN server for WebRTC ICE |
| `VITE_TURN_URL` / `VITE_TURN_USERNAME` / `VITE_TURN_CREDENTIAL` | *(empty)* | Optional TURN relay |
