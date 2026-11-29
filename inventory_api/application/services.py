"""Сценарии записи операции в stock_events и публикации события в Redis."""

from inventory_api.application.commands import IssueStock, ReceiveStock
from inventory_api.domain.operation import OperationType, StockOperation
from inventory_api.domain.ports import StockEventPublisher, StockOperationRepository
from shared.events import StockEvent, StockEventType


_EVENT_BY_OPERATION = {
    OperationType.RECEIPT: StockEventType.RECEIPT,
    OperationType.ISSUE: StockEventType.ISSUE,
}


class StockOperationService:
    """Сохраняет операцию и публикует соответствующее событие."""

    def __init__(
        self,
        operations: StockOperationRepository,
        publisher: StockEventPublisher,
    ) -> None:
        self._operations = operations
        self._publisher = publisher

    async def receive(self, command: ReceiveStock) -> StockEvent:
        return await self._execute(command.sku, command.warehouse, command.qty, OperationType.RECEIPT)

    async def issue(self, command: IssueStock) -> StockEvent:
        return await self._execute(command.sku, command.warehouse, command.qty, OperationType.ISSUE)

    async def _execute(
        self,
        sku: str,
        warehouse: str,
        qty: int,
        operation_type: OperationType,
    ) -> StockEvent:
        operation = StockOperation(
            sku=sku,
            warehouse=warehouse,
            qty=qty,
            operation_type=operation_type,
        )
        operation_id = await self._operations.add(operation)
        event = StockEvent(
            operation_id=operation_id,
            sku=operation.sku,
            warehouse=operation.warehouse,
            qty=operation.qty,
            event_type=_EVENT_BY_OPERATION[operation_type],
        )
        await self._publisher.publish(event)
        return event
