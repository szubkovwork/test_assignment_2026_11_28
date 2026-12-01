"""Адреса Postgres и Redis из окружения и файла .env."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MissingSetting(RuntimeError):
    """В окружении нет адреса Postgres или Redis."""


def load_dotenv(path: Path | None = None) -> None:
    """Заполняет окружение из .env, не затирая уже заданные переменные."""
    env_path = ROOT / ".env" if path is None else path
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def database_url() -> str:
    """Возвращает DATABASE_URL."""
    return _required("DATABASE_URL")


def redis_url() -> str:
    """Возвращает REDIS_URL."""
    return _required("REDIS_URL")


def _required(name: str) -> str:
    """Читает обязательную переменную после загрузки .env."""
    load_dotenv()
    value = os.environ.get(name)
    if not value:
        raise MissingSetting(f"{name} не задан. Скопируйте .env.example в .env и выполните make up-deps.")
    return value
