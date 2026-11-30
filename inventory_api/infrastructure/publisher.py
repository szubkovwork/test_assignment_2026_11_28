"""Публикация inventory.receipt и inventory.issue в Redis."""

from redis.asyncio import Redis

from shared.events import StockEvent, dump_stock_event


class RedisStockEventPublisher:
    """Публикует событие в канал с именем типа события."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def publish(self, event: StockEvent) -> None:
        await self._redis.publish(event.event_type.value, dump_stock_event(event))
