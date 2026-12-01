"""Запись операции и публикация события на поддельных портах."""

import pytest

from inventory_api.application.commands import IssueStock, ReceiveStock
from inventory_api.application.services import StockOperationService
from inventory_api.domain.operation import InvalidStockOperation, OperationType, StockOperation
from shared.events import StockEvent, StockEventType


class FakeOperationRepository:
    def __init__(self) -> None:
        self.saved: list[StockOperation] = []

    async def add(self, operation: StockOperation) -> str:
        """Сохраняет операцию и возвращает её номер."""
        self.saved.append(operation)
        return str(len(self.saved))


class FakeEventPublisher:
    def __init__(self) -> None:
        self.events: list[StockEvent] = []

    async def publish(self, event: StockEvent) -> None:
        """Запоминает опубликованное событие."""
        self.events.append(event)


async def test_receive_saves_operation_and_publishes_receipt() -> None:
    """Приход сохраняется и публикуется как inventory.receipt."""
    operations = FakeOperationRepository()
    publisher = FakeEventPublisher()
    service = StockOperationService(operations, publisher)

    event = await service.receive(ReceiveStock(sku="A-100", warehouse="WH-1", qty=50))

    assert operations.saved == [
        StockOperation(
            sku="A-100",
            warehouse="WH-1",
            qty=50,
            operation_type=OperationType.RECEIPT,
        )
    ]
    assert event == StockEvent(
        operation_id="1",
        sku="A-100",
        warehouse="WH-1",
        qty=50,
        event_type=StockEventType.RECEIPT,
    )
    assert publisher.events == [event]


async def test_issue_saves_operation_and_publishes_issue() -> None:
    """Списание сохраняется и публикуется как inventory.issue."""
    operations = FakeOperationRepository()
    publisher = FakeEventPublisher()
    service = StockOperationService(operations, publisher)

    event = await service.issue(IssueStock(sku="A-100", warehouse="WH-1", qty=20))

    assert operations.saved == [
        StockOperation(
            sku="A-100",
            warehouse="WH-1",
            qty=20,
            operation_type=OperationType.ISSUE,
        )
    ]
    assert event.event_type is StockEventType.ISSUE
    assert event.sku == "A-100"
    assert event.warehouse == "WH-1"
    assert event.qty == 20
    assert event.operation_id == "1"
    assert publisher.events == [event]


async def test_invalid_command_is_not_saved_or_published() -> None:
    """Неверная команда не сохраняется и не публикуется."""
    operations = FakeOperationRepository()
    publisher = FakeEventPublisher()
    service = StockOperationService(operations, publisher)

    with pytest.raises(InvalidStockOperation):
        await service.receive(ReceiveStock(sku="A-100", warehouse="WH-1", qty=0))

    assert operations.saved == []
    assert publisher.events == []
