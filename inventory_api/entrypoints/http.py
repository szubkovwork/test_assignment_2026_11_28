"""Маршруты POST /receipts, POST /issues, GET /stock, GET /stock/summary. Зависимости через FromDishka."""

import json
from dataclasses import asdict

from aiohttp import web
from dishka.integrations.aiohttp import FromDishka
from sqlalchemy.ext.asyncio import AsyncConnection

from inventory_api.application.commands import IssueStock, ReceiveStock
from inventory_api.application.services import StockOperationService
from inventory_api.domain.operation import InvalidStockOperation
from inventory_api.infrastructure.queries import fetch_stock, fetch_stock_summary


async def receive_stock(
    request: web.Request,
    service: FromDishka[StockOperationService],
) -> web.Response:
    command = _read_command(await _read_json(request), ReceiveStock)
    try:
        event = await service.receive(command)
    except InvalidStockOperation as exc:
        raise web.HTTPBadRequest(text=str(exc)) from exc
    return web.json_response({"id": event.operation_id}, status=201)


async def issue_stock(
    request: web.Request,
    service: FromDishka[StockOperationService],
) -> web.Response:
    command = _read_command(await _read_json(request), IssueStock)
    try:
        event = await service.issue(command)
    except InvalidStockOperation as exc:
        raise web.HTTPBadRequest(text=str(exc)) from exc
    return web.json_response({"id": event.operation_id}, status=201)


async def get_stock(
    request: web.Request,
    connection: FromDishka[AsyncConnection],
) -> web.Response:
    warehouse = request.query.get("warehouse", "")
    if warehouse.strip() == "":
        raise web.HTTPBadRequest(text="warehouse обязателен")
    sku = request.query.get("sku")
    rows = await fetch_stock(connection, warehouse=warehouse, sku=sku or None)
    return web.json_response([asdict(row) for row in rows])


async def get_stock_summary(
    request: web.Request,
    connection: FromDishka[AsyncConnection],
) -> web.Response:
    summary = await fetch_stock_summary(connection, top_n=_read_top_n(request))
    return web.json_response(
        {
            "warehouses": [asdict(row) for row in summary.warehouses],
            "top_skus": [asdict(row) for row in summary.top_skus],
        }
    )


async def _read_json(request: web.Request) -> dict[str, object]:
    try:
        payload = await request.json()
    except json.JSONDecodeError as exc:
        raise web.HTTPBadRequest(text="тело запроса должно быть JSON-объектом") from exc
    if not isinstance(payload, dict):
        raise web.HTTPBadRequest(text="тело запроса должно быть JSON-объектом")
    return payload


def _read_command(
    payload: dict[str, object],
    command_type: type[ReceiveStock] | type[IssueStock],
) -> ReceiveStock | IssueStock:
    sku = payload.get("sku")
    warehouse = payload.get("warehouse")
    qty = payload.get("qty")
    if not isinstance(sku, str) or not isinstance(warehouse, str) or isinstance(qty, bool) or not isinstance(qty, int):
        raise web.HTTPBadRequest(text="нужны поля sku, qty и warehouse")
    return command_type(sku=sku, warehouse=warehouse, qty=qty)


def _read_top_n(request: web.Request) -> int:
    raw = request.query.get("top_n", "5")
    try:
        top_n = int(raw)
    except ValueError as exc:
        raise web.HTTPBadRequest(text="top_n должен быть целым числом больше нуля") from exc
    if top_n <= 0:
        raise web.HTTPBadRequest(text="top_n должен быть целым числом больше нуля")
    return top_n
