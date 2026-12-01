# Складские операции

Два процесса в одном репозитории. `inventory_api` принимает приход и списание. `analytics_worker` обновляет остатки. Сервисы обмениваются событиями через Redis, данные хранятся в PostgreSQL.

## Требования

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- GNU make
- Docker

## Подготовка

Команды ниже выполняются в каталоге проекта. Сначала скачайте файлы из git-репозитория:

```bash
git clone https://github.com/szubkovwork/test_assignment_2026_11_28.git
cd test_assignment_2026_11_28
```

Скопируйте `.env.example` в `.env`. В примере уже указаны локальные Postgres, Redis и рабочая база `warehouse`.

Установите зависимости и поднимите Postgres с Redis:

```bash
make sync
make up-deps
```

## Миграции

```bash
make migrate
```

Команда поднимает Postgres и Redis, если они ещё не запущены, читает `DATABASE_URL` из `.env` и применяет миграции к рабочей базе `warehouse`.

## Запуск

```bash
make app
```

Команда поднимает Postgres и Redis, если они ещё не запущены, затем локально стартует `analytics_worker` и `inventory_api`. API доступен на `http://127.0.0.1:8080`, Swagger UI — на `http://127.0.0.1:8080/docs`.

Ctrl+C останавливает оба процесса Python. Контейнеры Postgres и Redis при этом продолжают работать.

## Тесты

```bash
make test
```

Команда создаёт пустую базу `warehouse_test`, прогоняет все тесты и удаляет её. Если такая база уже есть, она удаляется и создаётся заново. Рабочая база `warehouse` не используется.

Перед запуском должны работать Postgres и Redis (`make up-deps`). Приложение в этот момент должно быть остановлено: тест и `make app` делят один Redis, и занятый канал `inventory.receipt` останавливает сквозной тест.

## Команды Make

| Команда | Действие |
| --- | --- |
| `make lock` | Обновить `uv.lock` по `pyproject.toml`. |
| `make sync` | Поставить зависимости из `uv.lock`, включая тестовые. |
| `make up-deps` | Запустить контейнеры Postgres и Redis и дождаться их готовности. |
| `make down-deps` | Остановить и удалить контейнеры Postgres и Redis. Том с данными Postgres сохраняется. |
| `make migrate` | Выполнить `make up-deps` и применить миграции к рабочей базе `warehouse`. |
| `make app` | Выполнить `make up-deps` и запустить `analytics_worker` вместе с `inventory_api`. |
| `make test` | Прогнать все тесты на пустой базе `warehouse_test` и удалить её. |
