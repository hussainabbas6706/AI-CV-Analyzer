# HANDOFF
Updated: 2026-12-31 17:44 PKT   Agent: Antigravity
Current batch / milestone: Batch D (M12 Email & CV Management Dashboard) — built, running pytest & rebuilding Docker.
Done so far (verified):
- M0-M11 implemented; Google OAuth env vars + `OAUTH_ENCRYPTION_KEY` configured in `.env` and loaded in `api` & `scheduler`.
- M12 backend: `GET /api/v1/cvs/dashboard` (`DashboardCvItemResponse`, `CvRepository.list_dashboard_items_for_owner`), `default_job_public_id` added to `GmailAccountResponse`, `tests/test_dashboard_api.py`.
- M12 frontend: `EmailCvDashboard.tsx` (Connect Gmail, Default Job dropdown, Sync Now, Disconnect, status filter pills with counts, unified manual + Gmail CV table with sender/subject/date/ref/status/AI score/Download/Delete) + `Email & CVs` tab in `App.tsx`.
In progress, and the exact next step:
- Verify `pytest` green and `api` + `frontend` rebuilt cleanly.
- Owner tests M10+M11+M12 end-to-end from http://localhost:5173 -> `Email & CVs` tab.
- Final batch: Batch E (M13 hardening, README, HTTPBearer Authorize btn in Swagger, Final Mock Review).
Decisions made since the last handoff:
- Added dedicated `GET /api/v1/cvs/dashboard` endpoint so `/api/v1/cvs` stays backwards-compatible.
Known issues / gotchas (failing tests, flaky bits, env quirks):
- Use fake CVs on Groq free tier.
- `migrations` service has its own Docker image; rebuild `migrations` whenever adding alembic revisions.
How to run and verify (commands):
- `backend\.venv\Scripts\python.exe -m pytest backend\tests -q`
- `docker compose up -d` (UI: http://localhost:5173, API docs: http://localhost:8000/docs, RedisInsight: http://localhost:5540)
