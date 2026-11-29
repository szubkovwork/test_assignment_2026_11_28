"""Команды ReceiveStock и IssueStock."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ReceiveStock:
    """Принять товар на склад."""

    sku: str
    warehouse: str
    qty: int


@dataclass(frozen=True, slots=True)
class IssueStock:
    """Списать товар со склада."""

    sku: str
    warehouse: str
    qty: int
