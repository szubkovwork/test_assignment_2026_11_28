"""Вставка операций в stock_events на PostgreSQL."""

from sqlalchemy import func, select

from inventory_api.domain.operation import OperationType, StockOperation
from inventory_api.infrastructure.repository import SqlStockOperationRepository
from inventory_api.infrastructure.tables import stock_events


async def test_add_inserts_receipt_row(connection) -> None:
    """Приход сохраняется отдельной строкой stock_events."""
    repository = SqlStockOperationRepository(connection)
    operation = StockOperation(
        sku="A-100",
        warehouse="WH-1",
        qty=50,
        operation_type=OperationType.RECEIPT,
    )

    operation_id = await repository.add(operation)

    result = await connection.execute(select(stock_events).where(stock_events.c.id == operation_id))
    row = result.one()
    assert row.sku == "A-100"
    assert row.warehouse == "WH-1"
    assert row.qty == 50
    assert row.operation_type == OperationType.RECEIPT.value


async def test_add_inserts_each_operation_as_a_new_row(connection) -> None:
    """Каждая операция добавляет новую строку."""
    repository = SqlStockOperationRepository(connection)
    await repository.add(
        StockOperation(sku="A-100", warehouse="WH-1", qty=50, operation_type=OperationType.RECEIPT)
    )
    await repository.add(
        StockOperation(sku="A-100", warehouse="WH-1", qty=20, operation_type=OperationType.ISSUE)
    )

    count = await connection.scalar(select(func.count()).select_from(stock_events))
    assert count == 2
