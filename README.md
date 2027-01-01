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
4. **Try it in 1 minute:** Register a recruiter account, create a job position, and upload the fake CVs from [`samples/`](samples/).

> **Credentials for reviewers:** Running CV upload and AI scoring requires two **free** accounts (no credit card): a **Backblaze B2** bucket (S3-compatible keys) and a **Groq API** key. **Gmail integration is optional** — the stack and scheduler start cleanly even if all `GOOGLE_*` and `OAUTH_ENCRYPTION_KEY` values are left empty. If you are reviewing this submission, use the test keys shared privately with the submission message (never committed to git).

### Local Service URLs

| Service | URL |
| --- | --- |
| Frontend UI | `http://localhost:5173` |
| API Swagger Docs | `http://localhost:8000/docs` |
| API Health Check | `http://localhost:8000/health` |
| RabbitMQ Management | `http://127.0.0.1:15672` |
| Adminer (PostgreSQL) | `http://127.0.0.1:8080` |
| RedisInsight | `http://127.0.0.1:5540` |

Admin UIs (RabbitMQ Management, Adminer, and RedisInsight) are bound to `127.0.0.1` so they are only reachable from the local machine.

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

> While on the Groq free tier, test with **fake/sample CVs** (such as those in `samples/`) rather than real personal resumes.

### Gmail Integration Notes

- **Testing mode token expiry:** While your Google OAuth app is in **Testing** mode, Google may expire refresh tokens after a few days (typically 7 days). If automated syncing stops and the account status changes to `revoked`, click **Connect Gmail** again in the **Email & CVs** tab.
- **Keyword filter:** By default, `GMAIL_SEARCH_QUERY` is `has:attachment (resume OR cv OR application OR job OR hiring)`. This avoids pulling unrelated inbox PDFs (like receipts or invoices), but any CV email that does not contain at least one of those keywords will be skipped unless you customize `GMAIL_SEARCH_QUERY` in `.env`.

---

## Architecture Decisions

- **Docker & Docker Compose:** Docker packages each service (`api`, `worker`, `scheduler`, `migrations`, `frontend`) with identical dependencies, while Docker Compose wires them together with PostgreSQL, RabbitMQ, Redis, Adminer, and RedisInsight over an isolated internal network. It solves "works on my machine" setup issues so reviewers can run the entire stack with a single `docker compose up --build`. Health checks, `depends_on` conditions, and named volumes ensure reliable startup ordering and data persistence across restarts.
- **RabbitMQ:** RabbitMQ is a message broker that decouples CV uploads from slow PDF/DOCX parsing and LLM calls. We chose it (with the async `aio-pika` client) so uploading 10–15 CVs returns immediately instead of timing out the API. The API publishes persistent job messages to `cv.processing`; independent worker containers consume them with `prefetch=1`, retries with backoff via `cv.processing.retry`, dead-lettering to `cv.processing.dlq` after bounded failures, and PostgreSQL status updates (`pending` → `processing` → `processed` | `failed`).
- **Redis:** Redis is an in-memory key-value store used for derived caches, short-lived coordination state, and atomic counters — never as the permanent database (PostgreSQL is the source of truth). We use cache-aside for parsed CV text (`cv:text:{sha256}`, 24h), active job criteria (`job:criteria:{job_id}:v{ver}`, 1h), and Groq analysis results (`cv:analysis:{sha256}:{job_id}:{ver}`, 7d), so re-screening identical CVs skips redundant parsing and preserves Groq free-tier quota while criteria edits bump the version and force a fresh score. It also powers `SET NX EX` distributed locks (with Lua compare-and-delete release) to avoid duplicate Groq calls, OAuth CSRF `state` + PKCE storage, and `INCR`/`EXPIRE` rate limiting. If Redis is down, caches and non-auth limiters degrade gracefully to cache misses.
- **Backblaze B2:** Backblaze B2 is S3-compatible cloud object storage accessed via `boto3`, chosen because it provides a free tier with no credit card required. Storing binary PDF/DOCX files in PostgreSQL bloats backups and hurts query performance, so B2 holds the actual CV files while PostgreSQL stores only metadata and storage keys. Both the API (on manual upload/delete/signed download URLs) and the scheduler/worker (on Gmail ingestion and parsing) talk to B2 directly.
- **Google OAuth 2.0:** OAuth 2.0 lets recruiters authorize the app to read candidate CV emails without ever sharing their Gmail password. We request least-privilege `gmail.readonly` (plus `openid` and `userinfo.email`) so the app cannot send, modify, or delete mail. During connect, a random CSRF `state` and PKCE `code_verifier` are stored temporarily in Redis; on callback, Google tokens are encrypted at rest with Fernet (`OAUTH_ENCRYPTION_KEY`) in PostgreSQL and refreshed automatically by the APScheduler container.

---

## Sample CVs

The [`samples/`](samples/) directory contains 4 fake `.docx` CVs ready for quick testing against a Full-Stack Developer role:

- `strong_fullstack_candidate.docx` — 5 years TypeScript, React, Next.js, Node.js/NestJS, PostgreSQL, Redis, RabbitMQ, Docker
- `partial_frontend_candidate.docx` — 3 years React/TypeScript frontend focus, light Node.js exposure
- `backend_python_candidate.docx` — 4 years Python/FastAPI backend focus (tests "Python not required" handling)
- `junior_fullstack_candidate.docx` — 1.5 years JavaScript, React, Node.js, PostgreSQL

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
