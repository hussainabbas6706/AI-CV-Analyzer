FROM python:3.12

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy

RUN python -m pip install --no-cache-dir uv==0.11.29

WORKDIR /app

COPY pyproject.toml uv.lock ./
COPY app ./app
COPY worker ./worker

RUN uv sync --frozen --no-dev

CMD ["uv", "run", "python", "-m", "worker.main"]
