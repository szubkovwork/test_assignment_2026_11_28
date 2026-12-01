"""Остаток пары warehouse и sku: поступление увеличивает, расход уменьшает."""

import pytest

from analytics_worker.domain.balance import InvalidStockBalance, StockBalance


def test_receipt_increases_balance_of_the_pair() -> None:
    """Поступление увеличивает остаток пары и не меняет исходный."""
    balance = StockBalance(sku="A-100", warehouse="WH-1")

    updated = balance.receive(50)

    assert updated.sku == "A-100"
    assert updated.warehouse == "WH-1"
    assert updated.qty == 50
    assert balance.qty == 0


def test_issue_decreases_balance_of_the_pair() -> None:
    """Расход уменьшает остаток пары и не меняет исходный."""
    balance = StockBalance(sku="A-100", warehouse="WH-1", qty=50)

    updated = balance.issue(20)

    assert updated.sku == "A-100"
    assert updated.warehouse == "WH-1"
    assert updated.qty == 30
    assert balance.qty == 50


def test_issue_may_drive_balance_below_zero() -> None:
    """Расход может увести остаток ниже нуля."""
    balance = StockBalance(sku="A-100", warehouse="WH-1", qty=5)

    assert balance.issue(20).qty == -15


@pytest.mark.parametrize("qty", [0, -1, 1.5, True])
def test_movement_qty_must_be_positive_integer(qty: object) -> None:
    """Количество движения должно быть целым числом больше нуля."""
    balance = StockBalance(sku="A-100", warehouse="WH-1", qty=10)

    with pytest.raises(InvalidStockBalance):
        balance.receive(qty)  # type: ignore[arg-type]
    with pytest.raises(InvalidStockBalance):
        balance.issue(qty)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("sku", "warehouse"),
    [
        ("", "WH-1"),
        ("   ", "WH-1"),
        ("A-100", ""),
        ("A-100", "   "),
    ],
)
def test_pair_sku_and_warehouse_must_be_non_empty(sku: str, warehouse: str) -> None:
    """Пустые sku и warehouse пары отвергаются."""
    with pytest.raises(InvalidStockBalance):
        StockBalance(sku=sku, warehouse=warehouse)
