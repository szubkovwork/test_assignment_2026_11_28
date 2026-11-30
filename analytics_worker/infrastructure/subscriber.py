"""Подписка на inventory.receipt и inventory.issue, разбор и проверка структуры события."""

import time

from redis.asyncio import Redis

from analytics_worker.application.apply_event import ApplyStockEvent
from analytics_worker.domain.balance import StockBalance
from shared.events import InvalidStockEvent, StockEvent, StockEventType, parse_stock_event

CHANNELS = (StockEventType.RECEIPT.value, StockEventType.ISSUE.value)


class RedisStockEventSubscriber:
    """Слушает каналы складских событий и отдаёт разобранные сообщения."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis
        self._pubsub = redis.pubsub()

    async def subscribe(self) -> None:
        await self._pubsub.subscribe(*CHANNELS)
        pending = set(CHANNELS)
        while pending:
            message = await self._pubsub.get_message(timeout=5)
            if message is None:
                raise TimeoutError("Redis не подтвердил подписку")
            if message["type"] != "subscribe":
                continue
            channel = message["channel"]
            if isinstance(channel, bytes):
                channel = channel.decode()
            pending.discard(channel)

    async def next_event(self) -> StockEvent:
        while True:
            message = await self._pubsub.get_message(ignore_subscribe_messages=True, timeout=None)
            if message is None or message["type"] != "message":
                continue
            try:
                return parse_stock_event(message["data"])
            except InvalidStockEvent:
                continue

    async def process_next(self, handler: ApplyStockEvent, *, timeout: float) -> StockBalance:
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("сообщение не пришло")
            message = await self._pubsub.get_message(
                ignore_subscribe_messages=True,
                timeout=remaining,
            )
            if message is None or message["type"] != "message":
                continue
            event = parse_stock_event(message["data"])
            return await handler.apply(event)

    async def aclose(self) -> None:
        await self._pubsub.aclose()
