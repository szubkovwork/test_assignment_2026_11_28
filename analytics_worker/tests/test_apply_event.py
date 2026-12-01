"""Обновление агрегата на поддельном порте: та же пара warehouse и sku."""

from analytics_worker.application.apply_event import ApplyStockEvent
from analytics_worker.domain.balance import StockBalance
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


def _event(event_type: StockEventType, qty: int, warehouse: str = "WH-1", operation_id: str = "1") -> StockEvent:
    """Собирает событие для пары A-100."""
    return StockEvent(
        operation_id=operation_id,
        sku="A-100",
        warehouse=warehouse,
        qty=qty,
        event_type=event_type,
    )


async def test_receipt_saves_balance_for_the_same_pair() -> None:
    """Приход сохраняет остаток той же пары."""
    balances = FakeBalanceRepository()
    apply = ApplyStockEvent(balances)

    updated = await apply.apply(_event(StockEventType.RECEIPT, qty=50))

    assert updated == StockBalance(sku="A-100", warehouse="WH-1", qty=50)
    assert balances.saved == {("A-100", "WH-1"): updated}


async def test_second_receipt_updates_the_same_pair() -> None:
    """Второй приход обновляет ту же пару."""
    balances = FakeBalanceRepository()
    apply = ApplyStockEvent(balances)

    await apply.apply(_event(StockEventType.RECEIPT, qty=50, operation_id="1"))
    updated = await apply.apply(_event(StockEventType.RECEIPT, qty=10, operation_id="2"))

    assert list(balances.saved) == [("A-100", "WH-1")]
    assert updated == StockBalance(sku="A-100", warehouse="WH-1", qty=60)


async def test_issue_decreases_balance_of_the_same_pair() -> None:
    """Списание уменьшает остаток только своей пары."""
    balances = FakeBalanceRepository()
    balances.saved[("A-100", "WH-1")] = StockBalance(sku="A-100", warehouse="WH-1", qty=50)
    balances.saved[("A-100", "WH-2")] = StockBalance(sku="A-100", warehouse="WH-2", qty=50)
    apply = ApplyStockEvent(balances)

    updated = await apply.apply(_event(StockEventType.ISSUE, qty=20, warehouse="WH-1"))

    assert updated == StockBalance(sku="A-100", warehouse="WH-1", qty=30)
    assert balances.saved[("A-100", "WH-1")] == updated
    assert balances.saved[("A-100", "WH-2")] == StockBalance(sku="A-100", warehouse="WH-2", qty=50)
