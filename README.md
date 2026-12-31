# AI-Powered CV Screening & Recruitment Management System

Recruiter workspace that lets teams define job criteria, upload PDF/DOCX CVs (or ingest them automatically from Gmail every 5 minutes), and screen/rank candidates asynchronously with transparent, explainable AI scoring.

> **Responsible AI principle:** Match scores and per-requirement explanations are **AI-assisted suggestions only**. The system never automatically rejects candidates.

---

## Architecture

```text
React Frontend (Vite + TS + Tailwind)
        │
        ▼
FastAPI REST API ──► Backblaze B2 (original CV files, signed URLs)
        │
        ├──► PostgreSQL (metadata, job criteria versions, resumes, analysis, Gmail tokens)
        ├──► Redis (rate limits, cache-aside for criteria/text/analysis, locks, OAuth state)
        └──► RabbitMQ (cv.processing, retry queue with backoff, dead-letter queue)
                  │
                  ▼
         Background Worker (aio-pika)
           • Checks Redis cache-aside (SHA-256 + job ID + criteria version)
           • Downloads CV from B2 → parses PDF/DOCX (pypdf / python-docx)
           • Calls Groq LLM (JSON mode, 30s timeout, Pydantic validation)
           • Stores structured score + evidence + reasoning in PostgreSQL

APScheduler Container (every 5 min, Redis overlap lock)
        └──► Gmail API (read-only OAuth 2.0, keyword-filtered PDF/DOCX)
                └──► Dedup (message ID + attachment ID) → same B2 + DB + RabbitMQ pipeline
```

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React (Vite) + TypeScript + Tailwind CSS |
| Backend API | FastAPI (Python 3.12+), Pydantic v2, SQLAlchemy (async), Alembic |
| AI Screening | Groq API (free tier), structured JSON validated with Pydantic |
| Database | PostgreSQL 16 + Adminer UI |
| Message Broker | RabbitMQ 3.13 (management UI) + `aio-pika` worker |
| Cache & Locks | Redis 7 + RedisInsight UI |
| Cloud Storage | Backblaze B2 (S3-compatible via `boto3`, signed download URLs) |
| Email Ingestion | Google OAuth 2.0 (`gmail.readonly`) + Fernet token encryption + APScheduler |
| Containers | Docker & Docker Compose |

---

## Quick Start (Clean Clone)

1. **Copy the environment template:**
   ```bash
   cp .env.example .env
   ```
2. **Fill in `.env`** (see Environment Variables below).
3. **Start all services:**
   ```bash
   docker compose up --build
   ```
   Alembic migrations run automatically before `api`, `worker`, and `scheduler` start.

### Local Service URLs

| Service | URL |
| --- | --- |
| Frontend UI | `http://localhost:5173` |
| API Swagger Docs | `http://localhost:8000/docs` |
| API Health Check | `http://localhost:8000/health` |
| RabbitMQ Management | `http://localhost:15672` |
| Adminer (PostgreSQL) | `http://localhost:8080` |
| RedisInsight | `http://localhost:5540` |

---

## Environment Variables

Copy `.env.example` to `.env` and set real values (never commit `.env`):

| Variable | Description |
| --- | --- |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_PORT` | PostgreSQL connection settings |
| `RABBITMQ_DEFAULT_USER`, `RABBITMQ_DEFAULT_PASS`, `RABBITMQ_PORT`, `RABBITMQ_MANAGEMENT_PORT` | RabbitMQ broker & UI settings |
| `REDIS_PORT`, `REDISINSIGHT_PORT` | Redis & RedisInsight ports |
| `ADMINER_PORT`, `API_PORT`, `FRONTEND_PORT` | App & admin tool ports |
| `JWT_SECRET`, `JWT_EXPIRE_MINUTES` | JWT signing secret and expiry |
| `AUTH_RATE_LIMIT`, `AUTH_RATE_WINDOW_SECONDS` | Login/register rate limit (default `5 / 60s`, fail-closed) |
| `CORS_ORIGINS` | Allowed frontend origins |
| `B2_ENDPOINT`, `B2_BUCKET`, `B2_ACCESS_KEY`, `B2_SECRET_KEY` | Backblaze B2 S3-compatible storage credentials |
| `CV_MAX_SIZE_MB` | Maximum CV upload size (default `15`) |
| `GROQ_API_KEY`, `GROQ_MODEL` | Groq API key and model (default `openai/gpt-oss-20b`) |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` | Google OAuth 2.0 web client (`http://localhost:8000/api/v1/gmail/callback`) |
| `OAUTH_ENCRYPTION_KEY` | 44-char Fernet key for encrypting OAuth tokens at rest |
| `GMAIL_POLL_INTERVAL_MINUTES` | Scheduler polling interval (default `5`) |
| `GMAIL_SEARCH_QUERY` | Gmail filter query (default `has:attachment (resume OR cv OR application OR job OR hiring)`) |

### Generate a Fernet Encryption Key

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### Google OAuth 2.0 Setup (Optional, Free Tier)

1. In Google Cloud Console, create a project and enable the **Gmail API**.
2. Configure the **OAuth consent screen** (External) and add scopes:
   - `openid`
   - `https://www.googleapis.com/auth/userinfo.email`
   - `https://www.googleapis.com/auth/gmail.readonly`
3. Add your Gmail address under **Test users**.
4. Create an **OAuth client ID** (Web application) with redirect URI `http://localhost:8000/api/v1/gmail/callback`.
5. Put `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `OAUTH_ENCRYPTION_KEY` in `.env`, then restart `api` and `scheduler`.

> While on the Groq free tier, test with **fake/sample CVs** rather than real personal resumes.

---

## Key Features

- **Job Criteria Management:** Create/edit/delete jobs with mandatory, preferred, and "not required" criteria; edits automatically bump `criteria_version` to prevent stale cache hits.
- **Multi-File CV Upload & Storage:** Upload PDF/DOCX CVs to Backblaze B2, download originals via signed URLs, and delete CVs (cascades DB rows + best-effort B2 deletion).
- **Async Processing (RabbitMQ):** Retry queue with backoff, dead-letter queue (`cv.processing.dlq`), idempotent consumers, heartbeat stale-job recovery, and manual retry on failure.
- **Redis Caching & Rate Limiting:**
  - `cv:text:{sha256}` (24h), `job:criteria:{job_id}:v{ver}` (1h, deleted on update/delete), `cv:analysis:{sha256}:{job_id}:{ver}` (7d)
  - `SET NX EX 60` lock with Lua compare-and-delete release to prevent duplicate Groq calls
  - Atomic `INCR` + `EXPIRE` rate limits for auth (fail-closed), uploads (fail-open), and outbound Groq calls (fail-open)
  - Redis outages degrade gracefully to cache misses; PostgreSQL remains the source of truth
- **Candidate Rankings & Explainability UI:** Sortable by Score, Name, or Date with expandable per-requirement status (`matched` / `partial` / `missing`), CV evidence, reasoning summary, extracted skills, and CV download.
- **Automated Gmail Monitoring:** Read-only OAuth 2.0 with CSRF `state` + PKCE `code_verifier` in Redis, Fernet-encrypted tokens at rest, 5-minute APScheduler container, and deduplication by Gmail message ID + attachment ID.
- **Unified Email & CV Dashboard:** Status filter pills (`all`, `pending`, `processing`, `processed`, `failed`), manual and Gmail CVs side by side with sender email, subject, date, message ref, AI score, Download, and Delete.

---

## Project Structure

```text
frontend/                  React + Vite + TypeScript + Tailwind UI
backend/
  alembic/versions/        Database migrations (0001–0007)
  app/
    api/v1/                REST routers (auth, jobs, cvs, gmail)
    api/dependencies/      Auth (HTTPBearer), DB session, rate limiting
    core/                  Cache, Groq, RabbitMQ, Gmail client, token crypto, parser
    models/                SQLAlchemy ORM models
    repositories/          Database query layers
    schemas/               Pydantic request/response models
    services/              Business logic (auth, jobs, storage, Gmail sync)
  worker/                  RabbitMQ async consumer
  scheduler/               APScheduler 5-minute Gmail polling service
  tests/                   Backend unit & API tests
docs/                      DECISIONS.md and HANDOFF.md
```

---

## Running Tests

```bash
cd backend
pytest -q
```

Or on Windows PowerShell using the local virtualenv:

```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```

---

## Security Notes

- `.env` is gitignored and never committed; only `.env.example` is tracked.
- Gmail integration uses least-privilege `gmail.readonly` (cannot send, modify, or delete emails).
- OAuth access/refresh tokens are encrypted at rest with Fernet (`OAUTH_ENCRYPTION_KEY`).
- CV text is treated as untrusted data in LLM prompts (prompt-injection guardrails) and strictly validated with Pydantic.
- Protected endpoints use JWT `HTTPBearer` authentication (available via the **Authorize** button in `/docs`).
