"""Страницы /docs и /openapi.json со статической схемой."""

import json
from pathlib import Path

from aiohttp import web

# Схема в openapi.json дополняется вручную вместе с новой ручкой.
# На Python 3.13 этот модуль заменяется пакетом aiohttp-docs:
# декоратор на обработчике и setup_docs() собирают OpenAPI и Swagger UI сами.
SCHEMA_PATH = Path(__file__).with_name("openapi.json")
PAGE_PATH = Path(__file__).with_name("swagger.html")


async def openapi_schema(_request: web.Request) -> web.Response:
    payload = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return web.json_response(payload)


async def swagger_ui(_request: web.Request) -> web.Response:
    return web.Response(text=PAGE_PATH.read_text(encoding="utf-8"), content_type="text/html")
