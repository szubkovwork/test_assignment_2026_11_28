"""Остатки и сводка: GROUP BY и вложенный запрос по stock_events."""

from dataclasses import dataclass

from sqlalchemy import case, desc, func, select
from sqlalchemy.ext.asyncio import AsyncConnection

from inventory_api.domain.operation import OperationType
from inventory_api.infrastructure.tables import stock_events


@dataclass(frozen=True, slots=True)
class SkuStock:
    """Остаток одного SKU на одном складе, посчитанный по журналу."""

    sku: str
    warehouse: str
    qty: int


@dataclass(frozen=True, slots=True)
class WarehouseStock:
    """Сводка по одному складу."""

    warehouse: str
    total_qty: int
    sku_count: int


@dataclass(frozen=True, slots=True)
class SkuTotal:
    """Суммарный остаток SKU по всем складам."""

    sku: str
    total_qty: int


@dataclass(frozen=True, slots=True)
class StockSummary:
    """Агрегаты для GET /stock/summary."""

    warehouses: tuple[WarehouseStock, ...]
    top_skus: tuple[SkuTotal, ...]


def _signed_qty():
    return case(
        (stock_events.c.operation_type == OperationType.RECEIPT.value, stock_events.c.qty),
        else_=-stock_events.c.qty,
    )


async def fetch_stock(
    connection: AsyncConnection,
    *,
    warehouse: str,
    sku: str | None = None,
) -> tuple[SkuStock, ...]:
    """Остатки склада. Внутри — GROUP BY по паре, снаружи — фильтр."""
    balances = (
        select(
            stock_events.c.sku,
            stock_events.c.warehouse,
            func.sum(_signed_qty()).label("qty"),
        )
        .group_by(stock_events.c.sku, stock_events.c.warehouse)
        .subquery()
    )
    statement = select(balances.c.sku, balances.c.warehouse, balances.c.qty).where(
        balances.c.warehouse == warehouse
    )
    if sku is not None:
        statement = statement.where(balances.c.sku == sku)
    statement = statement.order_by(balances.c.sku)
    result = await connection.execute(statement)
    return tuple(
        SkuStock(sku=row.sku, warehouse=row.warehouse, qty=int(row.qty))
        for row in result
    )


async def fetch_stock_summary(connection: AsyncConnection, *, top_n: int) -> StockSummary:
    """Сводка по складам и TOP-N SKU. Оба расчёта идут через вложенный запрос."""
    per_pair = (
        select(
            stock_events.c.warehouse,
            stock_events.c.sku,
            func.sum(_signed_qty()).label("qty"),
        )
        .group_by(stock_events.c.warehouse, stock_events.c.sku)
        .subquery()
    )
    warehouses_result = await connection.execute(
        select(
            per_pair.c.warehouse,
            func.sum(per_pair.c.qty).label("total_qty"),
            func.count(per_pair.c.sku).label("sku_count"),
        )
        .group_by(per_pair.c.warehouse)
        .order_by(per_pair.c.warehouse)
    )
    movements = select(
        stock_events.c.sku.label("sku"),
        _signed_qty().label("signed_qty"),
    ).subquery()
    total_qty = func.sum(movements.c.signed_qty).label("total_qty")
    top_result = await connection.execute(
        select(movements.c.sku, total_qty)
        .group_by(movements.c.sku)
        .order_by(desc(total_qty), movements.c.sku)
        .limit(top_n)
    )
    return StockSummary(
        warehouses=tuple(
            WarehouseStock(
                warehouse=row.warehouse,
                total_qty=int(row.total_qty),
                sku_count=int(row.sku_count),
            )
            for row in warehouses_result
        ),
        top_skus=tuple(
            SkuTotal(sku=row.sku, total_qty=int(row.total_qty))
            for row in top_result
        ),
    )
