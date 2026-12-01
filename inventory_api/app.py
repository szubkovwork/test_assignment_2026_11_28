"""Фабрика aiohttp-приложения: контейнер dishka, setup_dishka и регистрация маршрутов."""

from aiohttp import web
from dishka import make_async_container
from dishka.integrations.aiohttp import setup_dishka

from inventory_api.di import InventoryProvider
from inventory_api.entrypoints.docs import openapi_schema, swagger_ui
from inventory_api.entrypoints.http import get_stock, get_stock_summary, issue_stock, receive_stock


def create_app() -> web.Application:
    app = web.Application()
    app.router.add_post("/receipts", receive_stock)
    app.router.add_post("/issues", issue_stock)
    app.router.add_get("/stock", get_stock)
    app.router.add_get("/stock/summary", get_stock_summary)
    app.router.add_get("/openapi.json", openapi_schema)
    app.router.add_get("/docs", swagger_ui)
    setup_dishka(
        container=make_async_container(InventoryProvider()),
        app=app,
        auto_inject=True,
    )
    return app
