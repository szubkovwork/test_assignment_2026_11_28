"""Операция поступления или расхода: sku, warehouse, qty > 0, тип операции."""

from dataclasses import dataclass
from enum import StrEnum


class InvalidStockOperation(ValueError):
    """Операция не удовлетворяет правилам склада."""


class OperationType(StrEnum):
    """Тип операции. Значение совпадает с суффиксом события inventory.*."""

    RECEIPT = "receipt"
    ISSUE = "issue"


@dataclass(frozen=True, slots=True)
class StockOperation:
    """Поступление или расход одного SKU на одном складе."""

    sku: str
    warehouse: str
    qty: int
    operation_type: OperationType

    def __post_init__(self) -> None:
        if not isinstance(self.sku, str) or self.sku.strip() == "":
            raise InvalidStockOperation("sku должен быть непустой строкой")
        if not isinstance(self.warehouse, str) or self.warehouse.strip() == "":
            raise InvalidStockOperation("warehouse должен быть непустой строкой")
        if isinstance(self.qty, bool) or not isinstance(self.qty, int) or self.qty <= 0:
            raise InvalidStockOperation("qty должен быть целым числом больше нуля")
        if not isinstance(self.operation_type, OperationType):
            raise InvalidStockOperation("тип операции должен быть OperationType")
