# HANDOFF
Updated: 2026-12-31 19:16 PKT   Agent: Antigravity
Current batch / milestone: Batch E (M13 Hardening, README & Final Review) — complete pending final checks & Owner confirmation.
Done so far (verified):
- All deliverables M0-M12 implemented and committed.
- M13: Added configurable `GMAIL_SEARCH_QUERY` (`has:attachment (resume OR cv OR application OR job OR hiring)`) in `config.py`, `gmail_client.py`, `.env.example`, and `docker-compose.yml`.
- M13: Switched `get_current_user` to `HTTPBearer(auto_error=False)` so Swagger `/docs` shows the green **Authorize** button while preserving `401 AUTH_REQUIRED`.
- M13: Rewrote `README.md` with architecture, setup, `.env` table, Google OAuth steps, service URLs, testing, and security notes.
In progress, and the exact next step:
- Verify `pytest`, `docker compose config`, rebuild `api` + `scheduler`, and confirm `.env` is gitignored.
- Optional: run Final Mock Review (~15 interview questions) with the Owner.
Decisions made since the last handoff:
- Default Gmail search query filters for CV/resume/application/job/hiring keywords to avoid importing unrelated inbox attachments.
Known issues / gotchas (failing tests, flaky bits, env quirks):
- Use fake CVs on Groq free tier.
- `migrations` service has its own Docker image; rebuild `migrations` whenever adding alembic revisions.
How to run and verify (commands):
- `backend\.venv\Scripts\python.exe -m pytest backend\tests -q`
- `docker compose up --build` (UI: http://localhost:5173, Swagger: http://localhost:8000/docs)
