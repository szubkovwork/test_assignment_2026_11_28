"""Точка входа: контейнер dishka и область видимости на каждое сообщение Redis."""

import asyncio

from dishka import make_async_container

from analytics_worker.application.apply_event import ApplyStockEvent
from analytics_worker.di import WorkerProvider
from analytics_worker.infrastructure.subscriber import RedisStockEventSubscriber


async def run() -> None:
    container = make_async_container(WorkerProvider())
    subscriber = await container.get(RedisStockEventSubscriber)
    await subscriber.subscribe()
    try:
        while True:
            event = await subscriber.next_event()
            async with container() as request_container:
                handler = await request_container.get(ApplyStockEvent)
                await handler.apply(event)
    finally:
        await subscriber.aclose()
        await container.close()


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
