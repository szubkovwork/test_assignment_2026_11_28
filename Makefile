# Команды проекта. Сейчас — зависимости через uv. Позже — контейнеры и запуск сервисов.

.PHONY: lock sync

lock:
	uv lock

sync:
	uv sync --frozen --extra dev
