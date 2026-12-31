# AGENTS.md

Project: **AI-Powered CV Screening and Recruitment Management System** (Xallama Full-Stack Developer Technical Assessment)

This file is the contract between the coding agent and the developer (the "Owner"). The Owner switches coding tools when usage limits run out (Codex, then Copilot, then Antigravity), so **this file and `docs/HANDOFF.md` are the only memory that carries over between agents.** Read both fully at the start of every session. If anything here conflicts with a default behavior, this file wins.

**The Owner has a hard deadline. Speed matters. The workflow below is deliberately lean: one approval per batch, then execute autonomously.**

---

## 1. Working Mode: One Approval Per Batch

Work happens in **batches** (usually one milestone, or two small related milestones). Each batch has exactly one approval gate.

### Step 1: Plan (short, one message)

Before starting a batch, send ONE plan message with:

1. **Scope:** which checklist items this batch completes.
2. **Files:** list of files to create or edit, one short line each (what it does). No long prose.
3. **Commands:** migrations, installs, docker commands, tests you will run.
4. **Decisions:** only real forks that affect the design (max 3). For each, give your recommended default.
5. **Risks:** anything that might break existing work.

### Step 2: Owner says "go"

- A "go" approves the **whole batch as planned**: all files, edits, listed commands, dependency installs, local migrations, tests, and local Docker runs.
- **If the Owner says "go" without answering the decisions, your recommended defaults apply.**
- Do not ask again between sub-steps of an approved batch.

### Step 3: Execute autonomously, in slices

- Build the batch in **slices** (for example: backend logic, then API, then UI). Run tests after each slice. **Leave the repo runnable at the end of every slice**, so a session cut off by usage limits never leaves broken code.
- Fix failures **inside the approved scope** without asking.
- Make small sensible choices yourself (naming, file layout inside the plan, minor helper code). Log notable ones in `docs/DECISIONS.md`.
- Use real credentials already present in the Owner's `.env` (Groq, B2, Google) for the approved batch's verification. Never print, log, or commit secrets.

### Step 4: Report (short) and Owner Brief

End every batch with:

1. **Result:** what works, how it was verified (commands and outputs), test count, anything not verified.
2. **Files changed:** short list.
3. **Owner Brief** (see Section 3).
4. Updated checkboxes **proposed** (not ticked until the Owner confirms).
5. An updated `docs/HANDOFF.md` (see Section 1A).

### Stop and ask ONLY when

- The plan needs to change in scope (new feature, new service, new architecture).
- A new dependency is needed that was not in the plan and is not trivial.
- Something requires **payment or a credit card**.
- A **destructive action** is needed: deleting volumes (`docker compose down -v`), dropping the database, `git reset --hard`, force push, deleting files outside the batch scope.
- You are stuck after two real attempts to fix a failure.
- A requirement is genuinely ambiguous and the answer changes the design.

### Git

- Never `commit`, `push`, or change branches without the Owner saying so.
- When the Owner asks for a commit message, follow Section 15.

## 1A. Usage Limits and Handoffs

The Owner may run out of usage mid-batch and continue in a different agent. To make that painless:

- Writing or updating `docs/HANDOFF.md` is **always allowed without approval**. Update it at the end of every batch, at the end of every slice in a long batch, and immediately if you sense the session may be ending.
- If the Owner says limits are low, shrink the work: do only the next slice, update the handoff, and stop at a clean boundary.
- Never leave half-applied migrations, half-edited files, or failing tests without recording them in the handoff.

`docs/HANDOFF.md` format (keep it under 40 lines):

```
# HANDOFF
Updated: <date/time>   Agent: <tool name>
Current batch / milestone:
Done so far (verified):
In progress, and the exact next step:
Decisions made since the last handoff:
Known issues / gotchas (failing tests, flaky bits, env quirks):
How to run and verify (commands):
```

## 2. Rules of Conduct

- Stay inside the approved batch. Never silently expand scope. Note out-of-scope ideas in the report instead of building them.
- If something failed, say so plainly and fix it or report it. Never fake results. If a test was not run, say so.
- Prefer working vertical slices first, polish later. Every batch should end runnable.
- Do not re-read large files unnecessarily. Keep replies concise. Do not repeat this file back.
- Read-only inspection (`ls`, `cat`, `grep`, `git status/diff/log`) never needs approval.

## 3. Explanation Requirement (compact, still graded)

The assessment grades the Owner's understanding. Explanation is delivered **at the end of each batch**, not before each change. Exception: **M8 (Redis)**, see its checklist.

### Owner Brief (max ~25 lines, end of every batch)

1. **What was built** in 3-5 lines and an ASCII data-flow diagram of the parts touched.
2. **For each new technology or concept** (one line each): what it is, why chosen, what problem it solves here, how it works in our app, how it talks to other components.
3. **Key decisions and trade-offs** (short bullets).
4. **3 likely interview questions** about this batch, each with a 1-2 line model answer.

### Teach-Back

- After the brief, ask **2 short probing questions** about the batch. The Owner may answer briefly or say "skip".
- Before the project is finished, run a **Final Mock Review**: the agent plays the interviewer and asks the Owner to explain the whole system, then each technology. Keep it to ~15 questions.
- With the Owner's approval, record explanations in `docs/ARCHITECTURE.md` (Owner's words) and decisions in `docs/DECISIONS.md`.

## 4. Project Overview

Recruiters define job criteria, upload multiple CVs, and the system screens, evaluates, and ranks candidates by how well they match. Phase 2 adds Gmail integration to collect CVs automatically.

**Important product principle:** AI rankings must be **transparent** and must **assist** recruiters. They must never automatically reject candidates. The UI wording and behavior must reflect this.

## 5. Required Tech Stack

| Layer            | Choice                                                           | Status             |
| ---------------- | ---------------------------------------------------------------- | ------------------ |
| Frontend         | **React (Vite) + TypeScript + Tailwind**                         | Decided            |
| Backend          | **FastAPI (Python)**                                             | Decided            |
| AI               | **Groq API (free tier)**, LLM-based CV analysis                  | Decided, in use    |
| Database         | PostgreSQL                                                       | **MUST**           |
| Message broker   | RabbitMQ                                                         | **MUST**           |
| Cache            | Redis                                                            | **MUST**           |
| DB admin UI      | Adminer, included in docker-compose                              | Required           |
| Containerization | Docker and Docker Compose                                        | **MUST**           |
| Cloud storage    | **Backblaze B2** (S3-compatible, accessed with `boto3`)          | Decided, in use    |
| Gmail            | Google OAuth 2.0 + Google's official Gmail client                | Required (Phase 2) |
| Scheduler        | **APScheduler** in a separate scheduler container                | Decided            |
| CV parsing       | **pypdf** (PDF) + **python-docx** (DOCX)                         | Decided, in use    |
| RabbitMQ client  | **aio-pika** (async consumer; scale by adding worker containers) | Decided, in use    |
| Python           | **3.12+** (`python:3.12-slim` in Docker)                         | Decided            |

**All infrastructure services must run through Docker.** Anything not listed above can be chosen by the agent using sensible defaults and logged in `docs/DECISIONS.md`, unless it is a major fork (then put it in the batch plan).

**Everything must be free.** No paid services and no credit card. If a service or library turns out to need payment or a card, stop and tell the Owner. Groq's free tier has rate limits; design for them (low worker concurrency, retry with backoff on 429, Redis caching). Use fake or sample CVs, not real people's CVs, while on the free tier.

## 6. Target Architecture

```
Frontend --> API (REST)
API --> cloud storage (store CV file)
API --> PostgreSQL (candidate/CV record, status=pending, processing job)
API --> RabbitMQ (publish job)
Worker <-- RabbitMQ (consume job)
Worker --> cloud storage (download CV) --> parse PDF/DOCX --> LLM (Groq)
Worker --> PostgreSQL (store analysis + score + explanation; status=processed|failed)
Redis: cache (parsed text, LLM results, job criteria, rate limiting / temp data)
Scheduler (every 5 min) --> Gmail API --> attachments --> same upload pipeline
Frontend --> API --> updated rankings
```

Background jobs must never block the main application.

## 7. Current Status (as reported by the Owner)

**Done:**

- Foundation: FastAPI backend, React/Vite/TS frontend, JWT auth, recruiter job-criteria CRUD, PostgreSQL + migrations, RabbitMQ, Redis, Adminer, Docker Compose with health checks
- M5: multi-file PDF/DOCX upload, B2 storage, signed download URLs
- M6: async processing via RabbitMQ (queue, retry, DLQ, idempotency, crash recovery, status API, frontend status polling and retry)
- **M7: Groq-based CV analysis and explainable scoring (completed by the Owner using a different agent after Copilot's limit ran out)**
- Test count and latest commit: check `pytest` output and `git log -1` rather than trusting old numbers (33 tests and commit `2617a52` were the M6 state)

**Not done:** Redis caching use (M8), ranking dashboard and explainability UI (M9), Gmail OAuth (M10), Gmail scheduler and dedup (M11), email/CV dashboard (M12), hardening, README, final review (M13).

**Current batch: M8 (Redis).**

### First task in any new session (read-only, no plan approval needed)

1. Read `docs/HANDOFF.md` if it exists.
2. Check that M7 as implemented matches the checklist below (look for the Groq client, prompt, JSON schema and validation, rate-limit handling, and tests) and report any gaps in ONE message.
3. If M0-M4 have not been audited yet, audit them too and propose checkbox updates. Do not change files in this step.

## 8. Remaining Execution Plan (fastest path)

Deadline-driven order. Each batch ends runnable and demoable.

| Batch | Scope                                             | Notes                                                                                                                                       |
| ----- | ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| A     | **M8**: Redis caching and rate limiting           | **Current.** Cache Groq results by file hash + job + criteria version, parsed text, rate limiting for API and Groq calls, Redis failure = cache miss |
| B     | **M9**: ranking dashboard and explainability UI   | Sortable list, score breakdown per requirement, extracted info, original CV link, "AI-assisted" label                                       |
| C     | **M10 + M11**: Gmail OAuth and 5-minute scheduler | OAuth connect, encrypted tokens, scheduler container, dedup by message ID + attachment ID, reuse upload pipeline                           |
| D     | **M12**: email and CV management dashboard        | All required columns, status filters/badges, manual and Gmail CVs together                                                                  |
| E     | **M13**: hardening, tests, README, final review   | Clean-clone `docker compose up`, README, security pass, Final Mock Review                                                                   |

Priority rule: if time runs short, finish **every required deliverable at a working baseline** before polishing any one of them.

Owner prep that can run in parallel with batches A and B: set up the Google Cloud project, enable the Gmail API, create the OAuth client (web app, local redirect URI), and add the Owner's Gmail as a test user.

## 9. Milestones and Requirements Checklist

Mark a box `[x]` only after the Owner confirms. The agent proposes updates at the end of each batch.

### M0: Planning and Decisions (no code)

- [ ] Backend is **FastAPI (Python)**: confirm Python version, Pydantic for validation, and project layout (routers, services, repositories)
- [ ] Frontend is **React (Vite) + TypeScript + Tailwind** (decided: simple SPA that talks to the FastAPI backend; SSR/SEO not needed for a recruiter dashboard). Routing, data-fetching, and UI library choices recorded in `docs/DECISIONS.md`
- [ ] Python libraries. **Decided:** APScheduler (separate container), pypdf + python-docx, Google's official Gmail client, aio-pika. ORM and migrations and Redis client chosen and recorded
- [ ] Worker design: a separate worker container consuming RabbitMQ, clearly explainable (queues, consumers, acks)
- [ ] LLM provider and cloud storage. **Decided:** Groq API free tier and Backblaze B2 via boto3 (Owner requires everything free). Recorded in `docs/DECISIONS.md`
- [ ] Repo structure agreed
- [ ] Coding conventions, linting, and environment variable naming agreed
- [ ] Secrets approach: `.env` is never committed, `.env.example` is committed
- [ ] Data model drafted and approved
- [ ] Teach-Back: overall system flow

### M1: Docker and Infrastructure Foundation

- [ ] Dockerfiles for each application service (API, worker, frontend)
- [ ] `docker-compose.yml` runs **PostgreSQL**, **RabbitMQ** (with management UI), **Redis**, **Adminer**, API, worker, and frontend
- [ ] All infrastructure services run through Docker
- [ ] Health checks and `depends_on` conditions so services start in the right order
- [ ] Named volumes for data persistence
- [ ] Environment variables via `.env` / `.env.example`, with no hard-coded secrets
- [ ] Verified: `docker compose up` starts everything cleanly from scratch
- [ ] Explanation: Docker, Docker Compose, Adminer, networking between containers
- [ ] Teach-Back checkpoint

### M2: Database Design and Migrations

- [ ] PostgreSQL schema designed for: users/recruiters, jobs (criteria), candidates, CV files (metadata and references only), processing jobs, analysis results, Gmail accounts/tokens, emails, email attachments
- [ ] Migrations set up and runnable (up/down)
- [ ] Constraints and indexes, including unique constraints to prevent duplicate email and attachment processing (e.g. Gmail message ID + attachment ID)
- [ ] File references, URLs, and metadata stored in PostgreSQL, **not** the actual CV files
- [ ] Explanation: migrations, relational design, why constraints matter
- [ ] Teach-Back checkpoint

### M3: Backend API Foundation

- [ ] Clean, modular architecture (modules/layers agreed in M0)
- [ ] Settings management (e.g. Pydantic settings), validation of inputs via Pydantic models, consistent error format
- [ ] Authentication/authorization suitable for recruiters
- [ ] Security basics: input validation, CORS, rate limiting, safe file handling, no secrets in logs
- [ ] RESTful, consistent API design with documentation (FastAPI's built-in OpenAPI/Swagger docs)
- [ ] Explanation: API structure, FastAPI dependency injection (`Depends`), Pydantic validation, sync vs async endpoints
- [ ] Teach-Back checkpoint

### M4: Job Criteria Configuration (Phase 1, Req 1)

- [ ] Recruiters can create, view, edit, delete job positions
- [ ] Configurable requirements: job position title, minimum years of professional experience, required technical skills, preferred technologies, education, other job-specific requirements
- [ ] Each requirement marked **mandatory** or **preferred**
- [ ] Support requirements such as "X is not required" (should not penalize the candidate)
- [ ] Example to support: Full-Stack Developer, 3+ years, JavaScript/TypeScript, Node.js/NestJS, React/Next.js, PostgreSQL, scalable apps, Python not required
- [ ] Criteria version tracked so cached results can be invalidated when criteria change
- [ ] Frontend form for criteria configuration
- [ ] Teach-Back checkpoint

### M5: CV Upload and Cloud Storage (Phase 1 Req 2; Phase 2 Req 4)

- [x] Recruiters can upload multiple CVs at once (approximately 10-15 initially)
- [x] Support **PDF and DOCX**; reject other types and oversized files with clear errors
- [x] Every manually uploaded CV is stored in cloud storage (Backblaze B2, S3-compatible via `boto3`)
- [x] Only file references, URLs, and metadata are stored in PostgreSQL
- [x] Recruiters can access or download the original file through the application (e.g. signed URLs)
- [x] Graceful handling of storage failures
- [x] Explanation: cloud object storage, signed URLs, why files do not belong in the database
- [x] Teach-Back checkpoint

### M6: RabbitMQ Asynchronous Processing (Phase 1 Background Processing)

- [x] Workflow steps (1)-(4) and (6) implemented: recruiter uploads CVs, backend stores files and creates processing jobs, RabbitMQ queues the jobs, background workers process (parse) the CVs, results/status stored in PostgreSQL
- [x] Workflow step (5) AI evaluates each CV (done in M7)
- [ ] Workflow step (7) frontend displays updated rankings: **moved to M9**
- [x] CV analysis happens **only** asynchronously through RabbitMQ
- [x] Background jobs never block the main application
- [x] Retries with backoff, dead-letter queue, idempotent consumers, acknowledgement strategy
- [x] Processing statuses: pending, processing, processed, failed
- [x] Graceful failure handling for storage and parsing errors (AI errors: covered in M7)
- [x] Explanation: message brokers, producers/consumers, queues, acks, dead-letter queues
- [x] Teach-Back checkpoint

### M7: AI-Powered CV Analysis and Explainable Scoring (Phase 1 Reqs 2 and 3)

Implementation reported complete by the Owner. The agent verifies it against this list in the first task of the next session.

- [x] Extract text from PDF and DOCX reliably
- [x] Extract relevant candidate information (name if available, contact details, skills, experience, education, qualifications)
- [x] Use an LLM (Groq) to evaluate candidates against job requirements
- [x] Identify skills, experience, and qualifications
- [x] Generate a **match score** for each candidate
- [x] Scoring goes **beyond simple keyword matching**
- [x] The AI distinguishes **mandatory vs preferred** requirements
- [x] **Explainable scoring**: per-requirement results (matched, partial, missing), evidence from the CV, reasoning summary, and score breakdown
- [x] Structured, validated JSON output from the LLM, with handling for malformed responses
- [x] Rankings assist recruiters and **never auto-reject** candidates
- [x] Graceful handling of AI failures, timeouts, and rate limits
- [ ] Explanation: LLM prompting, structured outputs, scoring design, prompt-injection risk in CV text (Owner to confirm done)
- [ ] Teach-Back checkpoint (Owner to confirm done)

### M8: Redis Integration (CURRENT BATCH)

**Special rule for M8: the Owner must fully understand Redis caching.** Unlike other batches, explain before you build. The batch plan must include a **cache design table** with one row per cache: purpose, key format, stored value, TTL, invalidation approach, and behavior if Redis is down. Wait for the Owner's "go" on the table, then implement, then quiz the Owner (see below).

Design requirements:

- Pattern: **cache-aside** (application code reads Redis first, computes on a miss, stores the result with a TTL).
- Analysis cache key includes the **SHA-256 of the file bytes**, the job id, and the **criteria version** (so editing criteria never serves stale scores; old keys simply expire).
- **Redis failure must be treated as a cache miss**: catch connection errors, log them, continue to compute. Redis is never a single point of failure and never the source of truth (PostgreSQL is).
- Cache only derived or recomputable data. Never cache tokens, passwords, or the only copy of anything.
- Consider a short Redis lock (`SET key value NX EX <seconds>`) so two workers do not call Groq for the same cache miss at the same time.
- Rate limiting uses atomic counters with expiry (`INCR` + `EXPIRE`) per window, both for the API (e.g. login and upload) and for outbound Groq calls.

Checklist:

- [ ] Redis used for appropriate caching or temporary data (LLM results keyed by file hash + job + criteria version, parsed CV text keyed by file hash, job criteria cache, rate limiting, short-lived status data)
- [ ] Cache hit and miss behavior verified with a test (second analysis of the same CV and criteria does not call Groq)
- [ ] Criteria change verified to cause a miss (version bump)
- [ ] Redis down verified to degrade gracefully (cache miss, job still completes)
- [ ] Rate limiting implemented and verified (returns 429 when exceeded)
- [ ] Cache invalidation strategy defined and explained
- [ ] Explanation: Redis, TTLs, cache-aside pattern, what should and should not be cached
- [ ] Teach-Back checkpoint: Owner answers these in their own words: (1) why old results are not served after a criteria edit, (2) same CV with a different filename: hit or miss and why, (3) what happens if Redis is down, (4) why the key uses a file hash and not the filename, (5) why Redis is not the permanent store

### M9: Candidate Ranking and Management Dashboard (Phase 1 Req 3; Phase 2 Req 3, part 1)

- [ ] Recruiters can view and sort all analyzed candidates
- [ ] Frontend displays updated rankings (workflow step 7 from M6)
- [ ] Recruiters can access extracted candidate information
- [ ] Recruiters can see **why** a candidate received a particular score
- [ ] Recruiters can view or download the original CV
- [ ] Frontend is usable and responsive (desktop and mobile)
- [ ] Clear loading, empty, and error states
- [ ] Rankings are labeled as AI-assisted suggestions
- [ ] Teach-Back checkpoint

### M10: Gmail OAuth 2.0 Integration (Phase 2 Req 1)

- [ ] Recruiters can connect their Gmail account using **Google OAuth 2.0**
- [ ] Application can access authorized emails (least-privilege scopes)
- [ ] Identify emails containing candidate CVs
- [ ] Extract relevant attachments (PDF/DOCX)
- [ ] Ignore unrelated emails
- [ ] Maintain a reference to the original email
- [ ] OAuth tokens stored securely (encrypted at rest), refresh handled, revoked/expired tokens handled gracefully
- [ ] OAuth `state` parameter used to prevent CSRF
- [ ] Explanation: OAuth 2.0 flow, access vs refresh tokens, scopes, consent screen
- [ ] Teach-Back checkpoint

### M11: Automated Gmail Monitoring (Phase 2 Req 2)

- [ ] A background job checks Gmail **every 5 minutes**
- [ ] Workflow implemented exactly: (1) check for new emails, (2) identify emails containing CV attachments, (3) download eligible attachments, (4) upload CVs to cloud storage, (5) save file metadata and references in PostgreSQL, (6) send CVs into the existing AI analysis workflow, (7) update candidate rankings automatically
- [ ] The scheduler does not block the main application
- [ ] The system **prevents duplicate email and attachment processing** (DB unique constraints plus idempotent logic; also guards against overlapping runs)
- [ ] Gmail API errors, quotas, and token failures handled gracefully
- [ ] Explanation: schedulers/cron, idempotency, why duplicates happen
- [ ] Teach-Back checkpoint

### M12: Email and CV Management Dashboard (Phase 2 Req 3)

- [ ] Dashboard displays: candidate name (if extracted), sender email address, email subject and received date, attached CV filename, processing status, AI match score, original email reference, stored CV link
- [ ] Recruiters can identify **new, pending, successfully processed, and failed** CVs (filters/badges)
- [ ] Manually uploaded and Gmail-received CVs are visible in a coherent way
- [ ] Teach-Back checkpoint

### M13: Hardening, Testing, and Documentation

- [ ] Error handling reviewed end to end (AI, Gmail, storage, queue, database failures)
- [ ] Security review: secrets, OAuth tokens, API keys, file validation, authorization, dependency risks
- [ ] Scalability review: stateless services, worker scaling, indexes, queue concurrency
- [ ] Tests for critical paths (scoring parsing, dedup logic, queue handlers, key API endpoints)
- [ ] **README** covers setup, environment variables, and execution instructions
- [ ] README includes an architecture overview and the decisions/explanations in the Owner's words
- [ ] `docker compose up` from a clean clone works using only the README
- [ ] Final Mock Review (Section 3)

## 10. Expected Deliverables Tracker (all 13)

- [ ] 1. Complete frontend and backend source code (M3-M12)
- [ ] 2. Job criteria configuration (M4)
- [ ] 3. AI-powered CV analysis and candidate ranking (M7 done, M9 pending)
- [ ] 4. Explainable candidate scoring (M7 done, M9 pending for the UI)
- [ ] 5. RabbitMQ asynchronous processing (M6)
- [ ] 6. Redis integration (M8)
- [ ] 7. PostgreSQL database and migrations (M2)
- [ ] 8. Dockerfiles and working Docker Compose setup (M1)
- [ ] 9. Gmail OAuth 2.0 integration (M10)
- [ ] 10. Automated Gmail monitoring every 5 minutes (M11)
- [ ] 11. Cloud storage integration (M5, M11)
- [ ] 12. Candidate management dashboard (M9, M12)
- [ ] 13. README: setup, environment variables, execution instructions (M13)

## 11. Evaluation Criteria Tracker

The work is judged on all of these. Keep them in mind in every plan.

- [ ] Code quality and architecture
- [ ] Frontend usability and responsiveness
- [ ] Backend API design
- [ ] Database design
- [ ] RabbitMQ and Redis implementation
- [ ] AI integration and matching accuracy
- [ ] Gmail integration and OAuth security
- [ ] Background processing and scheduling
- [ ] Cloud storage implementation
- [ ] Docker configuration
- [ ] Error handling, security, and scalability

## 12. Non-Negotiable Engineering Rules

- Clean, maintainable, scalable code. Small modules, clear names, no dead code.
- Background jobs must not block the main application.
- Credentials, API keys, and OAuth tokens are handled securely: never hard-coded, never committed, never logged, and encrypted at rest where stored.
- Fail gracefully: AI, Gmail, storage, queue, cache, and database errors must produce clear statuses and messages, not crashes.
- AI rankings are transparent and assist recruiters. No automatic rejection.
- Treat CV text as untrusted input (guard against prompt injection and malicious files).
- Do not add features beyond the approved batch plan.

## 13. Session Start Protocol

At the beginning of every session:

1. Read this file and `docs/HANDOFF.md` (if it exists).
2. Check the repo state (read-only) and the checkboxes.
3. Tell the Owner in 3-5 lines: current batch, what is done, what is next.
4. Send the batch plan (Section 1, Step 1) and wait for "go". For M8, include the cache design table.

## 14. Definition of Done (per batch)

- Every checkbox in the batch scope works and was verified by running it (tests and/or Docker)
- Errors and edge cases for the batch are handled
- The Owner Brief and Teach-Back questions were delivered
- `docs/HANDOFF.md` is updated
- The Owner has confirmed checkbox updates

## 15. Commit Message Instruction

- Whenever the Owner asks for a commit message, provide a detailed commit message.
- Include a concise subject line, a blank line, and a body explaining what changed and why.
- Mention verification performed and any important caveat or remaining limitation.
- Do not provide only a one-line subject unless the Owner explicitly asks for a subject-only message.

## 16. Approved Decisions Log

- Backend: FastAPI, Python 3.12+
- Frontend: React (Vite) + TypeScript + Tailwind
- Scheduler: APScheduler in a separate container
- Parsing: pypdf + python-docx
- Gmail: Google's official client
- RabbitMQ client: aio-pika
- LLM: Groq API free tier (replaces Gemini)
- Storage: Backblaze B2 via boto3 (replaces AWS S3)
- Constraint: everything free, no card
- Workflow (updated for deadline): one approval per batch, autonomous execution in slices, Owner Brief at the end (replaces per-step approval)
- Agents: Owner switches tools when limits run out (Codex, Copilot, Antigravity); continuity via this file and `docs/HANDOFF.md`
- M8 exception: Redis design is explained and approved before implementation, because the Owner must fully understand it