FROM python:3.12

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy

RUN python -m pip install --no-cache-dir uv==0.11.29

WORKDIR /app

COPY pyproject.toml uv.lock ./
COPY alembic.ini alembic.ini
COPY alembic ./alembic
COPY app ./app
COPY worker ./worker

RUN uv sync --frozen --no-dev

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
