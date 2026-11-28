"""Как событие поступления или расхода меняет остаток пары warehouse и sku."""

from dataclasses import dataclass, replace


class InvalidStockBalance(ValueError):
    """Остаток или величина изменения не удовлетворяет правилам склада."""


def _positive_qty(qty: int) -> int:
    if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
        raise InvalidStockBalance("qty должен быть целым числом больше нуля")
    return qty


@dataclass(frozen=True, slots=True)
class StockBalance:
    """Остаток одного SKU на одном складе."""

    sku: str
    warehouse: str
    qty: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.sku, str) or self.sku.strip() == "":
            raise InvalidStockBalance("sku должен быть непустой строкой")
        if not isinstance(self.warehouse, str) or self.warehouse.strip() == "":
            raise InvalidStockBalance("warehouse должен быть непустой строкой")
        if isinstance(self.qty, bool) or not isinstance(self.qty, int):
            raise InvalidStockBalance("остаток должен быть целым числом")

    def receive(self, qty: int) -> "StockBalance":
        return replace(self, qty=self.qty + _positive_qty(qty))

    def issue(self, qty: int) -> "StockBalance":
        return replace(self, qty=self.qty - _positive_qty(qty))
