"""Порт хранилища остатка пары warehouse и sku."""

from typing import Protocol

from analytics_worker.domain.balance import StockBalance


class StockBalanceRepository(Protocol):
    """Хранилище остатка пары warehouse и sku."""

    async def get(self, sku: str, warehouse: str) -> StockBalance | None:
        """Вернуть остаток пары или None, если пара ещё не встречалась."""
        ...

    async def save(self, balance: StockBalance) -> None:
        """Записать остаток этой пары."""
        ...
