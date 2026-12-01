# Команды проекта. Зависимости через uv, Postgres и Redis через Docker, приложение локально.

ifeq ($(OS),Windows_NT)
PYTHON = .venv/Scripts/python.exe
else
PYTHON = .venv/bin/python
endif

.PHONY: lock sync up-deps down-deps migrate app test

lock:
	uv lock

sync:
	uv sync --frozen --extra dev

up-deps:
	docker compose up -d --wait postgres redis

down-deps:
	docker compose rm --force --stop postgres redis

# Применить миграции к рабочей базе
migrate: up-deps
	$(PYTHON) -m alembic upgrade head

# Запустить inventory_api и analytics_worker
app: up-deps
	$(PYTHON) run_app.py

# Прогнать все тесты на пустой базе warehouse_test и удалить её
test:
	$(PYTHON) run_tests.py
