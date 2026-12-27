from fastapi import FastAPI


app = FastAPI(
    title="AI CV Analyzer API",
    version="0.1.0",
)


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    """Return a lightweight service-health response."""
    return {"status": "ok"}
