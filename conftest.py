"""Подключение к PostgreSQL для тестов репозиториев и запросов."""

import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine
from sqlalchemy.pool import NullPool

from shared.settings import MissingSetting, database_url as read_database_url

ROOT = Path(__file__).resolve().parent


async def _upgrade(database_url: str) -> None:
    engine = create_async_engine(database_url, poolclass=NullPool)
    alembic_config = Config(str(ROOT / "alembic.ini"))
    alembic_config.set_main_option("sqlalchemy.url", database_url)

    def run(connection) -> None:
        alembic_config.attributes["connection"] = connection
        command.upgrade(alembic_config, "head")

    async with engine.connect() as connection:
        await connection.run_sync(run)
        await connection.commit()
    await engine.dispose()


@pytest.fixture(scope="session")
def database_url() -> str:
    """Возвращает адрес базы для текущего прогона."""
    try:
        return read_database_url()
    except MissingSetting as exc:
        pytest.fail(str(exc))


@pytest.fixture(scope="session")
def migrated_database(database_url: str) -> None:
    asyncio.run(_upgrade(database_url))


@pytest.fixture
async def connection(migrated_database: None, database_url: str) -> AsyncIterator[AsyncConnection]:
    engine = create_async_engine(database_url, poolclass=NullPool)
    async with engine.connect() as db_connection:
        transaction = await db_connection.begin()
        try:
            yield db_connection
        finally:
            await transaction.rollback()
    await engine.dispose()
