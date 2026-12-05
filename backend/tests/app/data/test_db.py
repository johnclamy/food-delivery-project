from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from src.app.data import db


def test_database_url_format_and_path() -> None:
    prefix = "sqlite+aiosqlite:///"

    assert db.DATABASE_URL.startswith(prefix)
    assert Path(db.DATABASE_URL.removeprefix(prefix)) == db.BASE_DIR / "app.db"


def test_database_engine_creation() -> None:
    assert isinstance(db.engine, AsyncEngine)


@pytest.mark.asyncio
async def test_session_factory_creation() -> None:
    async with db.AsyncSessionLocal() as session:
        assert isinstance(session, AsyncSession)


@pytest.mark.asyncio
async def test_sqlite_foreign_key_pragma() -> None:
    async with db.engine.connect() as connection:
        result = await connection.exec_driver_sql("PRAGMA foreign_keys")

    assert result.scalar() == 1


@pytest.mark.asyncio
async def test_get_db_dependency_yields_session_and_commits() -> None:
    async for session in db.get_db():
        assert isinstance(session, AsyncSession)
        result = await session.execute(text("SELECT 1"))
        assert result.scalar() == 1


@pytest.mark.asyncio
async def test_get_db_dependency_rolls_back_on_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = AsyncMock(spec=AsyncSession)

    @asynccontextmanager
    async def session_context():
        yield session

    monkeypatch.setattr(db, "AsyncSessionLocal", session_context)
    dependency = db.get_db()
    assert await anext(dependency) is session

    with pytest.raises(RuntimeError, match="test exception"):
        await dependency.athrow(RuntimeError("test exception"))

    session.rollback.assert_awaited_once()
    session.commit.assert_not_awaited()
