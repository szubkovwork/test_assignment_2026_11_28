"""Подписчик обрабатывает одно сообщение из Redis."""

import os
from pathlib import Path

from redis.asyncio import Redis

from analytics_worker.application.apply_event import ApplyStockEvent
from analytics_worker.domain.balance import StockBalance
from analytics_worker.infrastructure.subscriber import RedisStockEventSubscriber
from inventory_api.infrastructure.publisher import RedisStockEventPublisher
from shared.events import StockEvent, StockEventType


class FakeBalanceRepository:
    def __init__(self) -> None:
        self.saved: dict[tuple[str, str], StockBalance] = {}

    async def get(self, sku: str, warehouse: str) -> StockBalance | None:
        """Возвращает сохранённый остаток пары."""
        return self.saved.get((sku, warehouse))

    async def save(self, balance: StockBalance) -> None:
        """Запоминает остаток пары."""
        self.saved[(balance.sku, balance.warehouse)] = balance


def _redis_url() -> str:
    """Читает REDIS_URL из окружения и .env."""
    env_path = Path(__file__).resolve().parents[2] / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, value = stripped.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())
    return os.environ["REDIS_URL"]


async def test_subscriber_processes_one_receipt_message() -> None:
    """Одно сообщение прихода обновляет остаток той же пары."""
    client = Redis.from_url(_redis_url(), decode_responses=True)
    publisher = RedisStockEventPublisher(client)
    subscriber = RedisStockEventSubscriber(client)
    balances = FakeBalanceRepository()
    handler = ApplyStockEvent(balances)
    await subscriber.subscribe()
    try:
        await publisher.publish(
            StockEvent(
                operation_id="op-1",
                sku="A-100",
                warehouse="WH-1",
                qty=50,
                event_type=StockEventType.RECEIPT,
            )
        )
        balance = await subscriber.process_next(handler, timeout=5)
    finally:
        await subscriber.aclose()
        await client.aclose()

    assert balance == StockBalance(sku="A-100", warehouse="WH-1", qty=50)
    assert balances.saved == {("A-100", "WH-1"): balance}
