"""Обработка одного события: определить warehouse и sku, обновить остаток пары."""

from analytics_worker.domain.balance import StockBalance
from analytics_worker.domain.ports import StockBalanceRepository
from shared.events import StockEvent, StockEventType


class ApplyStockEvent:
    """Применяет событие к остатку той же пары warehouse и sku."""

    def __init__(self, balances: StockBalanceRepository) -> None:
        self._balances = balances

    async def apply(self, event: StockEvent) -> StockBalance:
        current = await self._balances.get(event.sku, event.warehouse)
        balance = current if current is not None else StockBalance(sku=event.sku, warehouse=event.warehouse)
        if event.event_type is StockEventType.RECEIPT:
            updated = balance.receive(event.qty)
        else:
            updated = balance.issue(event.qty)
        await self._balances.save(updated)
        return updated
