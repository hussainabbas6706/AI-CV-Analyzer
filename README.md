# AI-Powered CV Screening and Recruitment Management System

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

Scheduler, document parsing, Gmail, LLM, and cloud storage choices are pending.
