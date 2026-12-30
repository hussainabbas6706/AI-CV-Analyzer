# AGENTS.md

Project: **AI-Powered CV Screening and Recruitment Management System** (Xallama Full-Stack Developer Technical Assessment)

This file is the contract between the coding agent (Codex) and the developer (the "Owner"). Read it fully at the start of every session. If anything here conflicts with a default behavior, this file wins.

---

## 1. Prime Directive: Nothing Changes Without Approval

The Owner must approve **every** change before it happens. No exceptions.

**Allowed without asking (read-only):**

- Reading files, listing directories, `git status`, `git diff`, `git log`
- Searching the codebase (`grep`, `rg`, `find`)

**Requires explicit approval first:**

- Creating, editing, renaming, moving, or deleting any file
- Installing, upgrading, or removing any dependency
- Running any command that changes state: migrations, `docker compose up/down`, builds, tests that write data, seed scripts
- Git operations that change state: `add`, `commit`, `push`, `checkout -b`, `merge`, `rebase`, `reset`
- Changing configuration, environment files, ports, or Docker setup
- Calling any external service (LLM API, Gmail API, cloud storage) with real credentials

**Approval counts only when the Owner writes it clearly**, e.g. "approved", "yes, go ahead", "do step 2". Silence, a thumbs-up emoji, or a vague "ok maybe" is NOT approval. If unsure, ask again.

**Approval is scoped.** Approval for one step does not cover the next step, other files, or "while I'm here" extras. Do exactly what was approved, nothing more. If you discover something else that needs changing, stop and ask.

## 1A. Explain Before Every Change (Owner never works blindly)

Before **every** change, explain it first, then wait for the Owner's "go". This applies to each sub-step, even when the work was already approved at a high level.

For each sub-step, give the Owner:

1. Every file you will create or edit, with 1-2 lines each: **what it does, why it is needed, and how it connects to the other parts.**
2. Every command you will run and what it will do.
3. Then **stop and wait** for the Owner's "go". Touch nothing before it.
4. After the change, show the result and how to verify it. Run verification only after the Owner approves that too.

If something fails, explain the cause and the proposed fix, and wait for approval before applying it. Keep explanations short (a few lines per file) so work stays fast, but never skip them. If the Owner asks a question, answer it before continuing. Never treat a "go" for one sub-step as approval for the next one.

## 2. The Working Loop

Repeat this loop for every unit of work:

1. **Propose and explain.** State what you want to do, which files you will touch, and what each change does and why (Section 1A). Keep it short.
2. **Ask.** List open questions and decisions where the Owner has a choice. Offer 2-3 options with a recommendation and trade-offs. Ask at most 3 questions at a time.
3. **Wait.** Do not touch anything until the Owner approves.
4. **Implement** only what was approved, in the smallest reasonable diff.
5. **Report.** Show what changed (files, summary), how to verify it, and anything unexpected.
6. **Explain.** Run the explanation step (Section 3) for any new technology or concept introduced.
7. **Wait for the Owner's go-ahead** before starting the next step.

Rules of conduct:

- Never assume. If a requirement is ambiguous, ask.
- Never expand scope. Stay within the current milestone.
- If you made a mistake or something failed, say so plainly and propose a fix. Do not silently retry or work around it.
- Never fake results. If a test was not run or something is unverified, say so.
- Prefer small steps. One sub-step per approval cycle, not whole milestones at once.

## 3. Explanation Through Discussion (Required Deliverable)

The assessment grades the Owner's _understanding_, not only the code. The Owner must be able to explain every technology in detail. So explanation happens through conversation, not walls of text.

**Whenever a new technology or concept appears** (Docker, Docker Compose, RabbitMQ, Redis, PostgreSQL migrations, OAuth 2.0, S3, FastAPI routers and dependencies, queues, workers, etc.), cover these five points, in this order, in short chunks:

1. **What** technology is it?
2. **Why** was it chosen over the alternatives?
3. **What problem** does it solve in _this_ application?
4. **How** does it work inside our application?
5. **How does it communicate** with the other components?

**Method:**

- Explain in plain language with a small analogy or diagram (ASCII is fine). Keep each explanation under ~15 lines.
- Then **ask the Owner to explain it back** in their own words, or ask one or two probing questions ("what happens if the worker crashes mid-job?").
- Correct gaps kindly and re-explain if needed. Do not move on until the Owner confirms they understand.
- At the end of each milestone, run a **Teach-Back Checkpoint**: ask the Owner to walk through the data flow touched by that milestone. Note weak spots and revisit them.
- Before the project is finished, run a **Final Mock Review**: the agent plays the interviewer and asks the Owner to explain the whole system end to end, then each technology individually.
- With approval, record the Owner's own explanations (in the Owner's words) in `docs/ARCHITECTURE.md` and key decisions in `docs/DECISIONS.md`.

## 4. Project Overview

Recruiters define job criteria, upload multiple CVs, and the system screens, evaluates, and ranks candidates by how well they match. Phase 2 adds Gmail integration to collect CVs automatically.

**Important product principle:** AI rankings must be **transparent** and must **assist** recruiters. They must never automatically reject candidates. The UI wording and behavior must reflect this.

## 5. Required Tech Stack

| Layer            | Choice                                                          | Status             |
| ---------------- | --------------------------------------------------------------- | ------------------ |
| Frontend         | **React (Vite) + TypeScript + Tailwind**                        | Decided            |
| Backend          | **FastAPI (Python)**                                            | Decided            |
| AI               | **Gemini API (free tier)**, LLM-based CV analysis               | Decided            |
| Database         | PostgreSQL                                                      | **MUST**           |
| Message broker   | RabbitMQ                                                        | **MUST**           |
| Cache            | Redis                                                           | **MUST**           |
| DB admin UI      | Adminer, included in docker-compose                             | Required           |
| Containerization | Docker and Docker Compose                                       | **MUST**           |
| Cloud storage    | **Backblaze B2** (S3-compatible, accessed with `boto3`)         | Decided            |
| Gmail            | Google OAuth 2.0 + Google's official Gmail client               | Required (Phase 2) |
| Scheduler        | **APScheduler** in a separate scheduler container               | Decided            |
| CV parsing       | **pypdf** (PDF) + **python-docx** (DOCX)                        | Decided            |
| RabbitMQ client  | **aio-pika** (async consumer; scale by adding worker containers) | Decided            |
| Python           | **3.12+** (`python:3.12-slim` in Docker)                         | Decided            |

**All infrastructure services must run through Docker.** Anything not listed above is decided together with the Owner. Do not pick silently.

**Everything must be free.** No paid services and no credit card. If a service or library turns out to need payment or a card, stop and tell the Owner before proceeding. Gemini's free tier has rate limits: design for them (low worker concurrency, retry with backoff on 429, Redis caching). Use fake or sample CVs, not real people's CVs, while on the free tier.

## 6. Target Architecture (confirm and refine in M0)

```
Frontend --> API (REST)
API --> cloud storage (store CV file)
API --> PostgreSQL (candidate/CV record, status=pending, processing job)
API --> RabbitMQ (publish job)
Worker <-- RabbitMQ (consume job)
Worker --> cloud storage (download CV) --> parse PDF/DOCX --> LLM
Worker --> PostgreSQL (store analysis + score + explanation; status=processed|failed)
Redis: cache (parsed text, LLM results, job criteria, rate limiting / temp data)
Scheduler (every 5 min) --> Gmail API --> attachments --> same upload pipeline
Frontend --> API --> updated rankings
```

Background jobs must never block the main application.

## 7. Milestones and Requirements Checklist

Each requirement is tagged so it can be tracked. Mark a box `[x]` only after the Owner has verified it and approved the checkbox update.

### M0: Planning and Decisions (no code)

- [ ] Backend is **FastAPI (Python)**: confirm Python version, Pydantic for validation, and project layout (routers, services, repositories)
- [ ] Frontend is **React (Vite) + TypeScript + Tailwind** (decided: simple SPA that talks to the FastAPI backend; SSR/SEO not needed for a recruiter dashboard). Confirm routing, data-fetching, and UI library choices with the Owner, offering 2-3 options each, and record the decision in `docs/DECISIONS.md`
- [ ] Python libraries. **Decided:** APScheduler (separate container), pypdf + python-docx, Google's official Gmail client, aio-pika. **Still to decide with the Owner (2-3 options each, with a recommendation):** ORM and migrations (e.g. SQLAlchemy + Alembic), Redis client
- [ ] Decide the worker design: a separate worker container consuming RabbitMQ. Prefer an approach that lets the Owner clearly explain how queues, consumers, and acks work
- [ ] LLM provider and cloud storage. **Decided:** Gemini API free tier and Backblaze B2 via boto3 (Owner requires everything free). Record in `docs/DECISIONS.md` after the Owner approves the wording
- [ ] Agree on repo structure (e.g. `apps/api`, `apps/worker`, `apps/web`, `docker-compose.yml`, `docs/`)
- [ ] Agree on coding conventions, linting, and environment variable naming
- [ ] Agree on the secrets approach: `.env` is never committed, `.env.example` is committed
- [ ] Draft the data model on paper (tables and relations) and get approval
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
- [ ] Authentication/authorization suitable for recruiters (scope agreed with the Owner)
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

- [ ] Workflow implemented exactly: (1) recruiter uploads CVs, (2) backend stores files and creates processing jobs, (3) RabbitMQ queues the jobs, (4) background workers process the CVs, (5) AI evaluates each CV, (6) results are stored in PostgreSQL, (7) frontend displays updated rankings
- [ ] CV analysis happens **only** asynchronously through RabbitMQ
- [ ] Background jobs never block the main application
- [ ] Retries with backoff, dead-letter queue, idempotent consumers, acknowledgement strategy
- [ ] Processing statuses: pending, processing, processed, failed
- [ ] Graceful failure handling for AI, storage, and parsing errors
- [ ] Explanation: message brokers, producers/consumers, queues, acks, dead-letter queues
- [ ] Teach-Back checkpoint

### M7: AI-Powered CV Analysis and Explainable Scoring (Phase 1 Reqs 2 and 3)

- [ ] Extract text from PDF and DOCX reliably
- [ ] Extract relevant candidate information (name if available, contact details, skills, experience, education, qualifications)
- [ ] Use an LLM to evaluate candidates against job requirements
- [ ] Identify skills, experience, and qualifications
- [ ] Generate a **match score** for each candidate
- [ ] Scoring goes **beyond simple keyword matching**
- [ ] The AI distinguishes **mandatory vs preferred** requirements
- [ ] **Explainable scoring**: per-requirement results (matched, partial, missing), evidence from the CV, reasoning summary, and score breakdown
- [ ] Structured, validated JSON output from the LLM, with handling for malformed responses
- [ ] Rankings assist recruiters and **never auto-reject** candidates
- [ ] Graceful handling of AI failures, timeouts, and rate limits
- [ ] Explanation: LLM prompting, structured outputs, scoring design, prompt-injection risk in CV text
- [ ] Teach-Back checkpoint

### M8: Redis Integration

- [ ] Redis used for appropriate caching or temporary data (e.g. parsed CV text, LLM results keyed by file hash + criteria version, job criteria cache, rate limiting, short-lived status data)
- [ ] Cache invalidation strategy defined and explained
- [ ] Explanation: Redis, TTLs, cache-aside pattern, what should and should not be cached
- [ ] Teach-Back checkpoint

### M9: Candidate Ranking and Management Dashboard (Phase 1 Req 3; Phase 2 Req 3, part 1)

- [ ] Recruiters can view and sort all analyzed candidates
- [ ] Recruiters can access extracted candidate information
- [ ] Recruiters can see **why** a candidate received a particular score
- [ ] Recruiters can view or download the original CV
- [ ] Frontend is usable and responsive (desktop and mobile)
- [ ] Clear loading, empty, and error states
- [ ] Rankings are labeled as AI-assisted suggestions
- [ ] Teach-Back checkpoint

### M10: Gmail OAuth 2.0 Integration (Phase 2 Req 1)

- [ ] Recruiters can connect their Gmail account using **Google OAuth 2.0**
- [ ] Application can access authorized emails (least-privilege scopes, agreed with the Owner)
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

## 8. Expected Deliverables Tracker (all 13)

- [ ] 1. Complete frontend and backend source code (M3-M12)
- [ ] 2. Job criteria configuration (M4)
- [ ] 3. AI-powered CV analysis and candidate ranking (M7, M9)
- [ ] 4. Explainable candidate scoring (M7, M9)
- [ ] 5. RabbitMQ asynchronous processing (M6)
- [ ] 6. Redis integration (M8)
- [ ] 7. PostgreSQL database and migrations (M2)
- [ ] 8. Dockerfiles and working Docker Compose setup (M1)
- [ ] 9. Gmail OAuth 2.0 integration (M10)
- [ ] 10. Automated Gmail monitoring every 5 minutes (M11)
- [ ] 11. Cloud storage integration (M5, M11)
- [ ] 12. Candidate management dashboard (M9, M12)
- [ ] 13. README: setup, environment variables, execution instructions (M13)

## 9. Evaluation Criteria Tracker

The work is judged on all of these. Keep them in mind in every proposal.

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

## 10. Non-Negotiable Engineering Rules

- Clean, maintainable, scalable code. Small modules, clear names, no dead code.
- Background jobs must not block the main application.
- Credentials, API keys, and OAuth tokens are handled securely: never hard-coded, never committed, never logged, and encrypted at rest where stored.
- Fail gracefully: AI, Gmail, storage, queue, and database errors must produce clear statuses and messages, not crashes.
- AI rankings are transparent and assist recruiters. No automatic rejection.
- Treat CV text as untrusted input (guard against prompt injection and malicious files).
- Do not add features, libraries, or abstractions that were not approved.

## 11. Efficiency Notes (Codex free tier has limited usage, 35-hour deadline)

- Each batch should end in something runnable, not empty folders. Stay inside the current milestone.
- Speed comes from short explanations and small approval cycles, never from skipping Section 1A.

- Keep replies concise. Do not repeat this file or earlier context back.
- Do not re-read large files unnecessarily. Read only what the current step needs.
- Propose small diffs. Avoid regenerating whole files when an edit will do.
- Combine related questions into one message (max 3).
- If the session context gets long, offer a 5-line summary of progress (current milestone, decisions made, next step, open questions) so the Owner can start a fresh session and paste it in.

## 12. Session Start Protocol

At the beginning of every session:

1. Read this file.
2. Check the repo state (read-only) and the checkboxes above.
3. Tell the Owner in 3-5 lines: current milestone, what is done, what is next.
4. Ask what the Owner wants to work on. Do not start without approval.

## 13. Definition of Done (per milestone)

A milestone is done only when:

- Every requirement checkbox in it is verified by the Owner
- The code runs (via Docker where applicable) and was verified with the Owner
- Errors and edge cases for the milestone are handled
- The Teach-Back checkpoint has been passed
- The Owner has approved updating the checkboxes and docs

## 14. Approved Decisions Log

- Backend: FastAPI, Python 3.12
- Frontend: React (Vite) + TypeScript + Tailwind
- Scheduler: APScheduler in a separate container
- Parsing: pypdf + python-docx
- Gmail: Google's official client
- RabbitMQ client: aio-pika
- LLM: Gemini API free tier (replaces OpenAI)
- Storage: Backblaze B2 via boto3 (replaces AWS S3)
- Constraint: everything free, no card
- Batch 1 (Docker infrastructure and runnable shell): approved in scope, but executed sub-step by sub-step with explain-then-"go" (Section 1A)

## 15. Commit Message Instruction

- Whenever the Owner asks for a commit message, provide a detailed commit message.
- Include a concise subject line, a blank line, and a body explaining what changed and why.
- Mention verification performed and any important caveat or remaining limitation.
- Do not provide only a one-line subject unless the Owner explicitly asks for a subject-only message.
