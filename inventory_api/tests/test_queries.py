"""Остатки и сводка на PostgreSQL: GROUP BY и вложенный запрос."""

from inventory_api.domain.operation import OperationType, StockOperation
from inventory_api.infrastructure.queries import SkuStock, SkuTotal, WarehouseStock, fetch_stock, fetch_stock_summary
from inventory_api.infrastructure.repository import SqlStockOperationRepository


async def _add(connection, *, sku: str, warehouse: str, qty: int, operation_type: OperationType) -> None:
    """Записывает одну складскую операцию."""
    await SqlStockOperationRepository(connection).add(
        StockOperation(sku=sku, warehouse=warehouse, qty=qty, operation_type=operation_type)
    )


async def _load_example(connection) -> None:
    """Загружает приход 50, расход 20, приход B-200 и приход на WH-2."""
    await _add(connection, sku="A-100", warehouse="WH-1", qty=50, operation_type=OperationType.RECEIPT)
    await _add(connection, sku="A-100", warehouse="WH-1", qty=20, operation_type=OperationType.ISSUE)
    await _add(connection, sku="B-200", warehouse="WH-1", qty=10, operation_type=OperationType.RECEIPT)
    await _add(connection, sku="A-100", warehouse="WH-2", qty=5, operation_type=OperationType.RECEIPT)


async def test_fetch_stock_subtracts_issues_inside_group(connection) -> None:
    """Остаток склада считает приход минус расход внутри группы."""
    await _load_example(connection)

    stocks = await fetch_stock(connection, warehouse="WH-1")

    assert stocks == (
        SkuStock(sku="A-100", warehouse="WH-1", qty=30),
        SkuStock(sku="B-200", warehouse="WH-1", qty=10),
    )


async def test_fetch_stock_filters_optional_sku(connection) -> None:
    """Необязательный sku оставляет одну пару."""
    await _load_example(connection)

    stocks = await fetch_stock(connection, warehouse="WH-1", sku="A-100")

    assert stocks == (SkuStock(sku="A-100", warehouse="WH-1", qty=30),)


async def test_summary_groups_warehouses_and_ranks_skus(connection) -> None:
    """Сводка группирует склады и выбирает верхний SKU."""
    await _load_example(connection)

    summary = await fetch_stock_summary(connection, top_n=1)

    assert summary.warehouses == (
        WarehouseStock(warehouse="WH-1", total_qty=40, sku_count=2),
        WarehouseStock(warehouse="WH-2", total_qty=5, sku_count=1),
    )
    assert summary.top_skus == (SkuTotal(sku="A-100", total_qty=35),)
