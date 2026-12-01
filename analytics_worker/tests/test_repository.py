"""Обновление существующей строки stock_agg на PostgreSQL."""

from sqlalchemy import func, select

from analytics_worker.domain.balance import StockBalance
from analytics_worker.infrastructure.repository import SqlStockBalanceRepository
from analytics_worker.infrastructure.tables import stock_agg


async def test_get_returns_none_when_pair_is_missing(connection) -> None:
    """Для отсутствующей пары остаток не возвращается."""
    repository = SqlStockBalanceRepository(connection)

    assert await repository.get("A-100", "WH-1") is None


async def test_save_updates_existing_row_for_the_same_pair(connection) -> None:
    """Повторное сохранение обновляет строку той же пары."""
    repository = SqlStockBalanceRepository(connection)

    await repository.save(StockBalance(sku="A-100", warehouse="WH-1", qty=50))
    await repository.save(StockBalance(sku="A-100", warehouse="WH-1", qty=30))
    await repository.save(StockBalance(sku="A-100", warehouse="WH-2", qty=5))

    assert await repository.get("A-100", "WH-1") == StockBalance(sku="A-100", warehouse="WH-1", qty=30)
    assert await repository.get("A-100", "WH-2") == StockBalance(sku="A-100", warehouse="WH-2", qty=5)
    pair_count = await connection.scalar(
        select(func.count())
        .select_from(stock_agg)
        .where(stock_agg.c.sku == "A-100", stock_agg.c.warehouse == "WH-1")
    )
    assert pair_count == 1
