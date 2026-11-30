"""Провайдеры dishka: движок БД и Redis на процесс, соединение и репозитории на запрос."""

import os
from collections.abc import AsyncIterator
from pathlib import Path

from dishka import Provider, Scope, provide
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from inventory_api.application.services import StockOperationService
from inventory_api.domain.ports import StockEventPublisher, StockOperationRepository
from inventory_api.infrastructure.publisher import RedisStockEventPublisher
from inventory_api.infrastructure.repository import SqlStockOperationRepository

ROOT = Path(__file__).resolve().parents[1]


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


def _database_url() -> str:
    _load_dotenv()
    return os.environ["DATABASE_URL"]


def _redis_url() -> str:
    _load_dotenv()
    return os.environ["REDIS_URL"]


class InventoryProvider(Provider):
    @provide(scope=Scope.APP)
    async def engine(self) -> AsyncIterator[AsyncEngine]:
        engine = create_async_engine(_database_url())
        yield engine
        await engine.dispose()

    @provide(scope=Scope.APP)
    async def redis_client(self) -> AsyncIterator[Redis]:
        client = Redis.from_url(_redis_url(), decode_responses=True)
        yield client
        await client.aclose()

    @provide(scope=Scope.REQUEST)
    async def connection(self, engine: AsyncEngine) -> AsyncIterator[AsyncConnection]:
        async with engine.connect() as connection:
            async with connection.begin():
                yield connection

    @provide(scope=Scope.REQUEST)
    def operations(self, connection: AsyncConnection) -> StockOperationRepository:
        return SqlStockOperationRepository(connection)

    @provide(scope=Scope.REQUEST)
    def publisher(self, redis: Redis) -> StockEventPublisher:
        return RedisStockEventPublisher(redis)

    @provide(scope=Scope.REQUEST)
    def service(
        self,
        operations: StockOperationRepository,
        publisher: StockEventPublisher,
    ) -> StockOperationService:
        return StockOperationService(operations, publisher)
