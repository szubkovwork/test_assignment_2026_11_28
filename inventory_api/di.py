"""Провайдеры dishka: движок БД и Redis на процесс, соединение и репозитории на запрос."""

from collections.abc import AsyncIterator

from dishka import Provider, Scope, provide
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from inventory_api.application.services import StockOperationService
from inventory_api.domain.ports import StockEventPublisher, StockOperationRepository
from inventory_api.infrastructure.publisher import RedisStockEventPublisher
from inventory_api.infrastructure.repository import SqlStockOperationRepository
from shared.settings import database_url, redis_url


class InventoryProvider(Provider):
    @provide(scope=Scope.APP)
    async def engine(self) -> AsyncIterator[AsyncEngine]:
        engine = create_async_engine(database_url())
        yield engine
        await engine.dispose()

    @provide(scope=Scope.APP)
    async def redis_client(self) -> AsyncIterator[Redis]:
        client = Redis.from_url(redis_url(), decode_responses=True)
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
