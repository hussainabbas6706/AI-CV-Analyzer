import asyncio

from app.api.dependencies.database import get_db_session


def test_database_dependency_closes_session(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost/test")

    async def run_test() -> None:
        dependency = get_db_session()
        session = await anext(dependency)

        assert session.is_active

        await dependency.aclose()

    asyncio.run(run_test())
