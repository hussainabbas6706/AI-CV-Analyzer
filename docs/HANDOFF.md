# HANDOFF
Updated: 2026-12-31 15:49 PKT   Agent: Antigravity
Current batch / milestone: M8 (Redis Integration) — implemented and verified; awaiting Owner Teach-Back & checkbox confirmation.
Done so far (verified):
- M0-M7 committed through `1f26a3c feat: implement Groq CV analysis, CV delete, and UI polish`.
- M8: `backend/app/core/cache.py` (cache-aside helpers, SHA-256 keys, `SET NX EX 60` lock + Lua release, 2s timeouts, fail-open).
- M8: upload rate limiting (`10/min/user`, fail-open) wired to `POST /api/v1/cvs/upload`; outbound Groq rate limit (`20/min/global`, fail-open) in worker.
- M8: `worker/main.py` caches parsed CV text (24h), active job criteria (1h), and Groq analysis (7d); `job_service.py` deletes old criteria key on update/delete.
- Tests: `backend\.venv\Scripts\python.exe -m pytest backend\tests -q` -> 47 passed, 1 warning.
- Docker: `api` and `worker` rebuilt and running; live Redis smoke test passed.
In progress, and the exact next step:
- Owner answers M8 Teach-Back (5 questions) and confirms M8 checkboxes; then plan Batch B (M9: candidate ranking & explainability UI).
Decisions made since the last handoff:
- Logged M8 TTLs, key format, lock, and fail-open strategy in `docs/DECISIONS.md`.
Known issues / gotchas (failing tests, flaky bits, env quirks):
- Use fake CVs on Groq free tier. Chrome remote debugging not enabled for browser subagent.
How to run and verify (commands):
- `backend\.venv\Scripts\python.exe -m pytest backend\tests -q`
- `docker compose up -d` (all 8 services healthy; UI at http://localhost:5173, API at http://localhost:8000/docs, RedisInsight at http://localhost:5540)
