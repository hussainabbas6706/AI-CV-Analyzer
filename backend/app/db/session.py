import os

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise RuntimeError("Required environment variable is missing: DATABASE_URL")

engine = create_async_engine(database_url, pool_pre_ping=True)
SessionFactory = async_sessionmaker(engine, expire_on_commit=False)
