"""MediaGo — Alembic muhiti.

Baza manzili `.env` dagi `DATABASE_URL` dan olinadi.
Faqat `mg_` prefiksli jadvallar kuzatiladi — eski SQLite jadvallariga tegilmaydi.
"""
from __future__ import annotations

import asyncio
import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import db_url  # noqa: E402
from database.base import Base  # noqa: E402
from database import models  # noqa: E402,F401  — modellar ro'yxatga olinishi uchun

config = context.config
config.set_main_option("sqlalchemy.url", db_url())

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

MANAGED_PREFIX = "mg_"


def include_object(obj, name, type_, reflected, compare_to) -> bool:
    """Faqat MediaGo admin jadvallari (mg_*) migratsiya qilinadi."""
    if type_ == "table":
        return bool(name and name.startswith(MANAGED_PREFIX))
    return True


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
        compare_type=True,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_object=include_object,
        compare_type=True,
        render_as_batch=True,   # SQLite uchun ham xavfsiz ALTER
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
