# AI-Powered CV Screening and Recruitment Management System

## Run locally

1. Copy `.env.example` to `.env` and change the local passwords.
2. Run `docker compose up --build`.

| Service | URL |
| --- | --- |
| Frontend | `http://localhost:5173` |
| API health check | `http://localhost:8000/health` |
| RabbitMQ management | `http://localhost:15672` |
| Adminer | `http://localhost:8080` |

## Project structure

    frontend/       React application
    backend/app/    FastAPI application code
    backend/worker/ Background job consumer code
    backend/tests/  Backend tests
    docs/           Architecture and decision notes

## Current decisions

- Repository layout uses `frontend/` and `backend/` top-level folders.
- The backend will use Python 3.12, FastAPI, Pydantic v2, SQLAlchemy, Alembic, aio-pika, and redis-py.
- Candidate data supports applications to multiple jobs and versioned CV uploads.

Gemini, Backblaze B2, Gmail, scheduling, and document parsing will be implemented in their later milestones.
