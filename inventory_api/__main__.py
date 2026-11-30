"""Точка входа: запуск aiohttp-приложения inventory_api."""

from aiohttp import web

from inventory_api.app import create_app


def main() -> None:
    web.run_app(create_app(), host="127.0.0.1", port=8080)


if __name__ == "__main__":
    main()
