"""Чтение .env не затирает уже заданные переменные."""

import os
from pathlib import Path

from shared.settings import load_dotenv


def test_load_dotenv_keeps_existing_value(tmp_path: Path, monkeypatch) -> None:
    """Уже заданная переменная остаётся, отсутствующая берётся из файла."""
    env_file = tmp_path / ".env"
    env_file.write_text("\n# comment\nDATABASE_URL=from-file\nREDIS_URL=from-file\n", encoding="utf-8")
    monkeypatch.setenv("DATABASE_URL", "from-env")
    monkeypatch.delenv("REDIS_URL", raising=False)
    load_dotenv(env_file)
    assert os.environ["DATABASE_URL"] == "from-env"
    assert os.environ["REDIS_URL"] == "from-file"


def test_load_dotenv_ignores_missing_file(tmp_path: Path, monkeypatch) -> None:
    """Отсутствующий файл не меняет окружение."""
    monkeypatch.setenv("DATABASE_URL", "from-env")
    load_dotenv(tmp_path / "missing.env")
    assert os.environ["DATABASE_URL"] == "from-env"
