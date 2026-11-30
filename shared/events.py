"""Схема событий inventory.receipt и inventory.issue: тип, sku, qty, warehouse, id операции."""

import json
from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class InvalidStockEvent(ValueError):
    """Сообщение не является событием складской операции."""


class StockEventType(StrEnum):
    """Имя события. Совпадает с каналом Redis."""

    RECEIPT = "inventory.receipt"
    ISSUE = "inventory.issue"


@dataclass(frozen=True, slots=True)
class StockEvent:
    """Сообщение о поступлении или расходе одного SKU на одном складе."""

    operation_id: str
    sku: str
    warehouse: str
    qty: int
    event_type: StockEventType


def dump_stock_event(event: StockEvent) -> str:
    """Собрать сообщение Redis в том формате, который читает parse_stock_event."""
    return json.dumps(
        {
            "id": event.operation_id,
            "type": event.event_type.value,
            "sku": event.sku,
            "qty": event.qty,
            "warehouse": event.warehouse,
        },
        separators=(",", ":"),
    )


def parse_stock_event(payload: str | bytes) -> StockEvent:
    """Разобрать сообщение Redis. Битый формат и неверные поля отклоняются."""
    text = _decode_payload(payload)
    data = _load_object(text)
    return StockEvent(
        operation_id=_required_text(data, "id"),
        event_type=_required_type(data),
        sku=_required_text(data, "sku"),
        warehouse=_required_text(data, "warehouse"),
        qty=_required_qty(data),
    )


def _decode_payload(payload: str | bytes) -> str:
    if isinstance(payload, bytes):
        try:
            return payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise InvalidStockEvent("сообщение должно быть в UTF-8") from exc
    if isinstance(payload, str):
        return payload
    raise InvalidStockEvent("сообщение должно быть строкой или bytes")


def _load_object(payload: str) -> dict[str, Any]:
    try:
        data = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise InvalidStockEvent("сообщение должно быть JSON-объектом") from exc
    if not isinstance(data, dict):
        raise InvalidStockEvent("сообщение должно быть JSON-объектом")
    return data


def _required_text(data: dict[str, Any], field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or value.strip() == "":
        raise InvalidStockEvent(f"{field} должен быть непустой строкой")
    return value


def _required_qty(data: dict[str, Any]) -> int:
    value = data.get("qty")
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise InvalidStockEvent("qty должен быть целым числом больше нуля")
    return value


def _required_type(data: dict[str, Any]) -> StockEventType:
    value = data.get("type")
    try:
        return StockEventType(value)
    except ValueError as exc:
        raise InvalidStockEvent("тип события должен быть inventory.receipt или inventory.issue") from exc
