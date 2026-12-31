# Decisions

## M7 LLM Provider

- Selected provider: Groq.
- Previous provider: Gemini.
- Rationale: Owner selected Groq for CV analysis.
- Integration: worker calls Groq asynchronously after RabbitMQ consumption.
- Output: structured JSON validated with Pydantic.
- Reliability: bounded retries, backoff, DLQ routing, and failed-job status.
- Privacy/safety: fake CVs for testing; CV text is untrusted and prompt-injection instructions are ignored.
- Cost constraint: use the free tier only; stop if payment or a card is required.

## M7 Job Association

- A recruiter selects a job when uploading CVs.
- The selected job ID is stored on the processing job.
- Groq evaluates the CV against that job's active criteria version.

## M8 Redis Caching and Rate Limiting

- Pattern: cache-aside in `backend/app/core/cache.py`; PostgreSQL remains the single source of truth.
- Parsed CV text: `cv:text:{sha256}`, TTL `24h`.
- LLM analysis result: `cv:analysis:{sha256}:{job_public_id}:{criteria_version}`, TTL `7d`. Editing criteria bumps `criteria_version`, causing an automatic cache miss; old keys expire via TTL.
- Active job criteria: `job:criteria:{job_public_id}:v{criteria_version}`, TTL `1h`, with explicit `DELETE` on job update/delete.
- Cache-miss lock: `lock:cv:analysis:{sha256}:{job_public_id}:{criteria_version}` (`SET NX EX 60`) with Lua compare-and-delete release.
- Rate limiting: atomic `INCR` + `EXPIRE` Lua fixed-window counters for auth (fail-closed `503`), uploads (`10/min/user`, fail-open), and outbound Groq calls (`20/min/global`, fail-open).
- Resilience: `2s` Redis socket timeouts; Redis errors log warnings and degrade gracefully to cache miss so processing continues.

## M10 & M11 Gmail OAuth 2.0 and Scheduler

- OAuth scopes: least-privilege `openid`, `userinfo.email`, `gmail.readonly`.
- CSRF protection: random `state` token stored in Redis with 10-minute TTL and deleted on callback.
- Token storage: access and refresh tokens encrypted at rest with Fernet (`OAUTH_ENCRYPTION_KEY`) in `gmail_accounts`.
- Scheduler: separate `scheduler` container running APScheduler every `GMAIL_POLL_INTERVAL_MINUTES` (default `5`), guarded by a Redis lock (`lock:gmail:sync`) and `max_instances=1`.
- Deduplication: unique `gmail_message_id` and `(gmail_email_id, gmail_attachment_id)` constraints plus pre-check before downloading attachments.
- Pipeline reuse: emailed PDF/DOCX attachments flow through `validate_cv_file` -> Backblaze B2 -> `cv_files` + `processing_jobs` -> RabbitMQ -> existing worker/Redis/Groq/Rankings pipeline.
