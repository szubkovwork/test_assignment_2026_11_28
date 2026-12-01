"""Сквозной сценарий: POST, событие в worker, stock_agg и ответы GET сходятся."""

import asyncio
import os
import time
from collections.abc import Mapping

from aiohttp.test_utils import TestClient, TestServer
from redis.asyncio import Redis
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from analytics_worker.__main__ import consume_forever
from analytics_worker.di import WorkerProvider
from analytics_worker.infrastructure.subscriber import RedisStockEventSubscriber
from analytics_worker.infrastructure.tables import stock_agg
from dishka import make_async_container
from inventory_api.app import create_app
from inventory_api.infrastructure.tables import stock_events
from shared.events import StockEventType


def _redis_url() -> str:
    """Возвращает REDIS_URL из окружения."""
    return os.environ["REDIS_URL"]


async def _clear(database_url: str) -> None:
    """Удаляет строки stock_agg и stock_events."""
    engine = create_async_engine(database_url)
    async with engine.begin() as connection:
        await connection.execute(delete(stock_agg))
        await connection.execute(delete(stock_events))
    await engine.dispose()


async def _assert_channel_free(redis: Redis) -> None:
    """Проверяет, что канал прихода никто не слушает."""
    counts = await redis.pubsub_numsub(StockEventType.RECEIPT.value)
    if counts[0][1] != 0:
        raise AssertionError("канал inventory.receipt уже слушает другой процесс")


async def _wait_qty(engine: AsyncEngine, sku: str, warehouse: str, qty: int) -> None:
    """Ждёт, пока остаток пары в stock_agg станет равен ожидаемому."""
    deadline = time.monotonic() + 5
    last: int | None = None
    while time.monotonic() < deadline:
        async with engine.connect() as connection:
            result = await connection.execute(
                select(stock_agg.c.qty).where(
                    stock_agg.c.sku == sku,
                    stock_agg.c.warehouse == warehouse,
                )
            )
            value = result.scalar_one_or_none()
        last = None if value is None else int(value)
        if last == qty:
            return
        await asyncio.sleep(0.05)
    raise AssertionError(f"{sku} на {warehouse}: ожидали {qty}, в stock_agg {last}")


async def _aggregate_rows(engine: AsyncEngine) -> list[Mapping[str, object]]:
    """Читает остатки stock_agg по складам и SKU."""
    async with engine.connect() as connection:
        result = await connection.execute(
            select(stock_agg.c.sku, stock_agg.c.warehouse, stock_agg.c.qty).order_by(
                stock_agg.c.warehouse,
                stock_agg.c.sku,
            )
        )
        return [
            {"sku": row.sku, "warehouse": row.warehouse, "qty": int(row.qty)}
            for row in result
        ]


async def _post(client: TestClient, path: str, payload: dict[str, object]) -> None:
    """Отправляет операцию и проверяет ответ 201."""
    response = await client.post(path, json=payload)
    body = await response.text()
    assert response.status == 201, body


async def test_posted_operations_match_stock_reads(migrated_database: None, database_url: str) -> None:
    """POST доходит до worker, stock_agg и ответы GET сходятся."""
    await _clear(database_url)
    redis = Redis.from_url(_redis_url(), decode_responses=True)
    engine = create_async_engine(database_url)
    container = make_async_container(WorkerProvider())
    subscriber = await container.get(RedisStockEventSubscriber)
    worker: asyncio.Task[None] | None = None
    try:
        await _assert_channel_free(redis)
        await subscriber.subscribe()
        worker = asyncio.create_task(consume_forever(container, subscriber))
        async with TestClient(TestServer(create_app())) as client:
            await _post(client, "/receipts", {"sku": "A-100", "qty": 50, "warehouse": "WH-1"})
            await _wait_qty(engine, "A-100", "WH-1", 50)

            await _post(client, "/issues", {"sku": "A-100", "qty": 20, "warehouse": "WH-1"})
            await _wait_qty(engine, "A-100", "WH-1", 30)

            await _post(client, "/receipts", {"sku": "B-200", "qty": 10, "warehouse": "WH-1"})
            await _wait_qty(engine, "B-200", "WH-1", 10)

            await _post(client, "/receipts", {"sku": "A-100", "qty": 5, "warehouse": "WH-2"})
            await _wait_qty(engine, "A-100", "WH-2", 5)

            stock_response = await client.get("/stock", params={"warehouse": "WH-1"})
            summary_response = await client.get("/stock/summary", params={"top_n": "1"})
            assert stock_response.status == 200
            assert summary_response.status == 200
            stock = await stock_response.json()
            summary = await summary_response.json()

        stored = await _aggregate_rows(engine)
        assert stored == [
            {"sku": "A-100", "warehouse": "WH-1", "qty": 30},
            {"sku": "B-200", "warehouse": "WH-1", "qty": 10},
            {"sku": "A-100", "warehouse": "WH-2", "qty": 5},
        ]
        assert stock == [
            {"sku": "A-100", "qty": 30, "warehouse": "WH-1"},
            {"sku": "B-200", "qty": 10, "warehouse": "WH-1"},
        ]
        assert summary == {
            "warehouses": [
                {"sku_count": 2, "total_qty": 40, "warehouse": "WH-1"},
                {"sku_count": 1, "total_qty": 5, "warehouse": "WH-2"},
            ],
            "top_skus": [{"sku": "A-100", "total_qty": 35}],
        }
        assert sum(row["qty"] for row in stored if row["warehouse"] == "WH-1") == summary["warehouses"][0]["total_qty"]
        assert sum(row["qty"] for row in stored if row["sku"] == "A-100") == summary["top_skus"][0]["total_qty"]
    finally:
        if worker is not None:
            worker.cancel()
            await asyncio.gather(worker, return_exceptions=True)
        await subscriber.aclose()
        await container.close()
        await redis.aclose()
        await engine.dispose()
        await _clear(database_url)
