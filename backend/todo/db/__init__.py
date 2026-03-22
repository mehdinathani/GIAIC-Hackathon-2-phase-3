"""Database connection module for Todo backend."""

import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine
from sqlmodel import SQLModel

# Get database URL from environment
_DATABASE_URL = os.getenv("DATABASE_URL", "")

# Convert postgres:// to postgresql+asyncpg:// for async driver
if _DATABASE_URL.startswith("postgres://"):
    ASYNC_DATABASE_URL = _DATABASE_URL.replace("postgres://", "postgresql+asyncpg://", 1)
elif _DATABASE_URL.startswith("postgresql://"):
    ASYNC_DATABASE_URL = _DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)
elif _DATABASE_URL:
    ASYNC_DATABASE_URL = _DATABASE_URL
else:
    # Fallback to local SQLite for development
    ASYNC_DATABASE_URL = "sqlite+aiosqlite:///./todo_dev.db"

# Create async engine
if ASYNC_DATABASE_URL.startswith("sqlite"):
    engine: AsyncEngine = create_async_engine(
        ASYNC_DATABASE_URL,
        echo=os.getenv("DEBUG", "false").lower() == "true",
    )
else:
    engine: AsyncEngine = create_async_engine(
        ASYNC_DATABASE_URL,
        echo=os.getenv("DEBUG", "false").lower() == "true",
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_timeout=30,
    )


async def init_db() -> None:
    """Initialize database tables.

    Creates all SQLModel tables if they don't exist.
    For production, use Alembic migrations instead.
    """
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)


async def close_db() -> None:
    """Close database connection pool."""
    if engine is not None:
        await engine.dispose()


__all__ = ["engine", "init_db", "close_db", "ASYNC_DATABASE_URL"]
