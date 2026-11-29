# Команды проекта. Зависимости через uv, Postgres и Redis через Docker. Позже — запуск сервисов.

.PHONY: lock sync up-deps down-deps

lock:
	uv lock

sync:
	uv sync --frozen --extra dev

up-deps:
	docker compose up -d --wait postgres redis

down-deps:
	docker compose rm --force --stop postgres redis
