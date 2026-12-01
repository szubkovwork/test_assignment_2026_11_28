"""Правила складской операции: qty > 0, тип, sku и warehouse."""

import pytest

from inventory_api.domain.operation import (
    InvalidStockOperation,
    OperationType,
    StockOperation,
)


def test_receipt_keeps_sku_warehouse_qty_and_type() -> None:
    """Приход сохраняет sku, warehouse, qty и тип."""
    operation = StockOperation(
        sku="A-100",
        warehouse="WH-1",
        qty=50,
        operation_type=OperationType.RECEIPT,
    )

    assert operation.sku == "A-100"
    assert operation.warehouse == "WH-1"
    assert operation.qty == 50
    assert operation.operation_type is OperationType.RECEIPT


def test_issue_keeps_issue_type() -> None:
    """Списание сохраняет тип issue."""
    operation = StockOperation(
        sku="A-100",
        warehouse="WH-1",
        qty=20,
        operation_type=OperationType.ISSUE,
    )

    assert operation.operation_type is OperationType.ISSUE


def test_operation_type_values_match_event_names() -> None:
    """Значения типов совпадают с суффиксами событий."""
    assert OperationType.RECEIPT == "receipt"
    assert OperationType.ISSUE == "issue"


@pytest.mark.parametrize("qty", [0, -1, 1.5, True])
def test_qty_must_be_positive_integer(qty: object) -> None:
    """Количество операции должно быть целым числом больше нуля."""
    with pytest.raises(InvalidStockOperation):
        StockOperation(
            sku="A-100",
            warehouse="WH-1",
            qty=qty,  # type: ignore[arg-type]
            operation_type=OperationType.RECEIPT,
        )


@pytest.mark.parametrize(
    ("sku", "warehouse"),
    [
        ("", "WH-1"),
        ("   ", "WH-1"),
        ("A-100", ""),
        ("A-100", "   "),
    ],
)
def test_sku_and_warehouse_must_be_non_empty(sku: str, warehouse: str) -> None:
    """Пустые sku и warehouse отвергаются."""
    with pytest.raises(InvalidStockOperation):
        StockOperation(
            sku=sku,
            warehouse=warehouse,
            qty=1,
            operation_type=OperationType.RECEIPT,
        )


def test_operation_type_must_be_enum() -> None:
    """Тип операции задаётся перечислением."""
    with pytest.raises(InvalidStockOperation):
        StockOperation(
            sku="A-100",
            warehouse="WH-1",
            qty=1,
            operation_type="receipt",  # type: ignore[arg-type]
        )
