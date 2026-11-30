"""Подключение к PostgreSQL для тестов репозиториев и запросов."""

import asyncio
import os
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parent


def _load_dotenv() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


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
    _load_dotenv()
    url = os.environ.get("DATABASE_URL")
    if not url:
        pytest.fail("DATABASE_URL не задан. Скопируйте .env.example в .env и выполните make up-deps.")
    return url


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
