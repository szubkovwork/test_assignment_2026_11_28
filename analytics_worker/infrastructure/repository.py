"""Обновление существующей строки stock_agg по паре warehouse и sku."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection

from analytics_worker.domain.balance import StockBalance
from analytics_worker.infrastructure.tables import stock_agg


class SqlStockBalanceRepository:
    """Остаток пары в PostgreSQL. Повторная запись обновляет ту же строку."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def get(self, sku: str, warehouse: str) -> StockBalance | None:
        result = await self._connection.execute(
            select(stock_agg).where(
                stock_agg.c.sku == sku,
                stock_agg.c.warehouse == warehouse,
            )
        )
        row = result.one_or_none()
        if row is None:
            return None
        return StockBalance(sku=row.sku, warehouse=row.warehouse, qty=row.qty)

    async def save(self, balance: StockBalance) -> None:
        statement = insert(stock_agg).values(
            sku=balance.sku,
            warehouse=balance.warehouse,
            qty=balance.qty,
        )
        await self._connection.execute(
            statement.on_conflict_do_update(
                index_elements=[stock_agg.c.sku, stock_agg.c.warehouse],
                set_={"qty": statement.excluded.qty},
            )
        )
