"""Запись операций в stock_events."""

import uuid

from sqlalchemy.ext.asyncio import AsyncConnection

from inventory_api.domain.operation import StockOperation
from inventory_api.infrastructure.tables import stock_events


class SqlStockOperationRepository:
    """Журнал операций в PostgreSQL. Каждая операция добавляет строку."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def add(self, operation: StockOperation) -> str:
        operation_id = str(uuid.uuid4())
        await self._connection.execute(
            stock_events.insert().values(
                id=operation_id,
                sku=operation.sku,
                warehouse=operation.warehouse,
                qty=operation.qty,
                operation_type=operation.operation_type.value,
            )
        )
        return operation_id
