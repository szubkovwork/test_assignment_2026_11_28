"""Порты: сохранить операцию и опубликовать событие."""

from typing import Protocol

from inventory_api.domain.operation import StockOperation
from shared.events import StockEvent


class StockOperationRepository(Protocol):
    """Хранилище журнала операций."""

    async def add(self, operation: StockOperation) -> str:
        """Сохранить операцию и вернуть её id."""
        ...


class StockEventPublisher(Protocol):
    """Публикация события об операции."""

    async def publish(self, event: StockEvent) -> None:
        """Опубликовать событие."""
        ...
