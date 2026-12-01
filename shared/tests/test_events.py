"""Разбор события: обязательные поля и отбраковка битого сообщения."""

import json

import pytest

from shared.events import InvalidStockEvent, StockEventType, dump_stock_event, parse_stock_event


def _message(**overrides: object) -> str:
    """Собирает JSON события и подменяет указанные поля."""
    payload: dict[str, object] = {
        "id": "op-1",
        "type": "inventory.receipt",
        "sku": "A-100",
        "qty": 50,
        "warehouse": "WH-1",
    }
    payload.update(overrides)
    return json.dumps(payload)


def test_dump_and_parse_keep_the_same_event() -> None:
    """Сериализация и разбор возвращают то же событие."""
    event = parse_stock_event(_message())

    assert parse_stock_event(dump_stock_event(event)) == event


def test_parse_receipt_keeps_required_fields() -> None:
    """Разбор прихода сохраняет обязательные поля."""
    event = parse_stock_event(_message())

    assert event.operation_id == "op-1"
    assert event.event_type is StockEventType.RECEIPT
    assert event.sku == "A-100"
    assert event.qty == 50
    assert event.warehouse == "WH-1"


def test_parse_issue_keeps_issue_type() -> None:
    """Разбор списания сохраняет тип inventory.issue."""
    event = parse_stock_event(_message(type="inventory.issue", qty=20))

    assert event.event_type is StockEventType.ISSUE
    assert event.qty == 20


def test_event_type_values_match_channel_names() -> None:
    """Значения типов совпадают с именами каналов Redis."""
    assert StockEventType.RECEIPT == "inventory.receipt"
    assert StockEventType.ISSUE == "inventory.issue"


def test_parse_accepts_utf8_bytes() -> None:
    """Разбор принимает сообщение в байтах UTF-8."""
    event = parse_stock_event(_message().encode("utf-8"))

    assert event.operation_id == "op-1"
    assert event.sku == "A-100"


def test_extra_fields_are_ignored() -> None:
    """Лишние поля сообщения не попадают в событие."""
    event = parse_stock_event(_message(note="later"))

    assert event.sku == "A-100"


@pytest.mark.parametrize(
    "payload",
    ["", "not-json", "[]", "null", "42"],
)
def test_parse_rejects_broken_json(payload: str) -> None:
    """Битый JSON отвергается."""
    with pytest.raises(InvalidStockEvent):
        parse_stock_event(payload)


def test_parse_rejects_non_utf8_bytes() -> None:
    """Байты не в UTF-8 отвергаются."""
    with pytest.raises(InvalidStockEvent):
        parse_stock_event(b"\xff")


@pytest.mark.parametrize("field", ["id", "type", "sku", "qty", "warehouse"])
def test_parse_rejects_missing_field(field: str) -> None:
    """Сообщение без обязательного поля отвергается."""
    payload = json.loads(_message())
    del payload[field]

    with pytest.raises(InvalidStockEvent):
        parse_stock_event(json.dumps(payload))


@pytest.mark.parametrize(
    "overrides",
    [
        {"id": ""},
        {"id": "   "},
        {"id": 1},
        {"sku": ""},
        {"sku": "   "},
        {"warehouse": ""},
        {"warehouse": "   "},
        {"type": "receipt"},
        {"type": "inventory.unknown"},
        {"qty": 0},
        {"qty": -1},
        {"qty": 1.5},
        {"qty": True},
        {"qty": "50"},
    ],
)
def test_parse_rejects_invalid_field_values(overrides: dict[str, object]) -> None:
    """Недопустимые значения полей отвергаются."""
    with pytest.raises(InvalidStockEvent):
        parse_stock_event(_message(**overrides))
