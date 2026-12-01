"""Прогон тестов на пустой базе warehouse_test и её удаление."""

import asyncio
import os
import subprocess
import sys
from pathlib import Path

import asyncpg
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parent
TEST_DATABASE = "warehouse_test"
ADMIN_DATABASE = "postgres"


def _load_dotenv() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def _database_urls() -> tuple[str, dict[str, object]]:
    _load_dotenv()
    raw = os.environ.get("DATABASE_URL")
    if not raw:
        raise SystemExit("DATABASE_URL не задан. Скопируйте .env.example в .env и выполните make up-deps.")
    url = make_url(raw)
    if url.database == TEST_DATABASE:
        raise SystemExit("DATABASE_URL не должен указывать на базу тестов.")
    if not url.host or not url.username:
        raise SystemExit("DATABASE_URL должен содержать хост и пользователя Postgres.")
    test_url = url.set(database=TEST_DATABASE).render_as_string(hide_password=False)
    admin = {
        "host": url.host,
        "port": url.port or 5432,
        "user": url.username,
        "password": url.password,
        "database": ADMIN_DATABASE,
    }
    return test_url, admin


async def _drop(connection: asyncpg.Connection) -> None:
    await connection.execute(
        """
        SELECT pg_terminate_backend(pid)
        FROM pg_stat_activity
        WHERE datname = $1 AND pid <> pg_backend_pid()
        """,
        TEST_DATABASE,
    )
    for _ in range(10):
        exists = await connection.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", TEST_DATABASE)
        if exists is None:
            return
        try:
            await connection.execute(f"DROP DATABASE {TEST_DATABASE}")
            return
        except asyncpg.ObjectInUseError:
            await asyncio.sleep(0.1)
    await connection.execute(f"DROP DATABASE IF EXISTS {TEST_DATABASE}")


async def _recreate(admin: dict[str, object]) -> None:
    connection = await asyncpg.connect(**admin)
    try:
        await _drop(connection)
        await connection.execute(f"CREATE DATABASE {TEST_DATABASE}")
    finally:
        await connection.close()


async def _remove(admin: dict[str, object]) -> None:
    connection = await asyncpg.connect(**admin)
    try:
        await _drop(connection)
    finally:
        await connection.close()


def main() -> None:
    test_url, admin = _database_urls()
    try:
        asyncio.run(_recreate(admin))
    except (OSError, asyncpg.PostgresError) as exc:
        raise SystemExit(f"Не удалось подготовить {TEST_DATABASE}: {exc}. Запустите Postgres: make up-deps.") from exc
    print(f"База для тестов: {TEST_DATABASE}", flush=True)
    env = os.environ.copy()
    env["DATABASE_URL"] = test_url
    code = 1
    try:
        code = subprocess.run([sys.executable, "-m", "pytest"], cwd=ROOT, env=env).returncode
    finally:
        try:
            asyncio.run(_remove(admin))
        except (OSError, asyncpg.PostgresError) as exc:
            print(f"Не удалось удалить {TEST_DATABASE}: {exc}", file=sys.stderr)
            code = code or 1
        else:
            print(f"База {TEST_DATABASE} удалена", flush=True)
    raise SystemExit(code)


if __name__ == "__main__":
    main()
