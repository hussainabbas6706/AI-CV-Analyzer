# HANDOFF
Updated: 2026-12-31 16:25 PKT   Agent: Antigravity
Current batch / milestone: M9 (Candidate Ranking & Explainability UI) — built and verified; awaiting Owner confirmation & Teach-Back.
Done so far (verified):
- M0-M7 committed (`1f26a3c`); M8 Redis caching, locks, and rate limiting implemented & verified (awaiting commit/checkbox confirm).
- M9 backend: `GET /api/v1/jobs/{public_id}/rankings` (`RankedCandidateResponse`, `CvRepository.list_rankings_for_job`).
- M9 frontend: `RankingsDashboard.tsx` (job filter, Score/Name/Date sort, expandable per-requirement breakdown with evidence & reasoning, extracted skills, score breakdown, Download CV, AI-assisted label, loading/empty/error states) + `Jobs & CVs` / `Candidate Rankings` tab switcher in `App.tsx`.
- Tests: `backend\.venv\Scripts\python.exe -m pytest backend\tests -q` -> 49 passed, 1 warning.
In progress, and the exact next step:
- Rebuild `api` + `frontend` completing; Owner checks http://localhost:5173 -> Candidate Rankings tab, confirms M8/M9 checkboxes; then plan Batch C (M10 Gmail OAuth + M11 5-min APScheduler).
Decisions made since the last handoff:
- Rankings endpoint lives under `/api/v1/jobs/{public_id}/rankings` sorted by `score DESC`; frontend sorts Score/Name/Date client-side.
Known issues / gotchas (failing tests, flaky bits, env quirks):
- Use fake CVs on Groq free tier. Chrome remote debugging not enabled for browser subagent.
How to run and verify (commands):
- `backend\.venv\Scripts\python.exe -m pytest backend\tests -q`
- `docker compose up -d` (UI: http://localhost:5173, API docs: http://localhost:8000/docs, RedisInsight: http://localhost:5540)
