"""Провайдеры dishka worker: движок и Redis на процесс, соединение и репозиторий на сообщение."""

from collections.abc import AsyncIterator

from dishka import Provider, Scope, provide
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from analytics_worker.application.apply_event import ApplyStockEvent
from analytics_worker.domain.ports import StockBalanceRepository
from analytics_worker.infrastructure.repository import SqlStockBalanceRepository
from analytics_worker.infrastructure.subscriber import RedisStockEventSubscriber
from shared.settings import database_url, redis_url


class WorkerProvider(Provider):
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

    @provide(scope=Scope.APP)
    def subscriber(self, redis: Redis) -> RedisStockEventSubscriber:
        return RedisStockEventSubscriber(redis)

    @provide(scope=Scope.REQUEST)
    async def connection(self, engine: AsyncEngine) -> AsyncIterator[AsyncConnection]:
        async with engine.connect() as connection:
            async with connection.begin():
                yield connection

    @provide(scope=Scope.REQUEST)
    def balances(self, connection: AsyncConnection) -> StockBalanceRepository:
        return SqlStockBalanceRepository(connection)

    @provide(scope=Scope.REQUEST)
    def handler(self, balances: StockBalanceRepository) -> ApplyStockEvent:
        return ApplyStockEvent(balances)
