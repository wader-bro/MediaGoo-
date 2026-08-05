"""MediaGo — SQLAlchemy Async engine va sessiyalar.

Asosiy baza — **PostgreSQL** (`postgresql+asyncpg://…`).
`DATABASE_URL` ko'rsatilmagan bo'lsa, bot ishdan to'xtamasligi uchun
avtomatik ravishda SQLite (aiosqlite) zaxirasiga tushadi.
"""
from __future__ import annotations

import contextlib
import logging
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from config import DB_ECHO, db_url, uses_postgres

log = logging.getLogger("mediago.db")


class Base(DeclarativeBase):
    """Barcha modellar uchun asosiy klass."""


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        url = db_url()
        kwargs: dict = {"echo": DB_ECHO, "pool_pre_ping": True}
        if uses_postgres():
            kwargs |= {"pool_size": 10, "max_overflow": 20, "pool_recycle": 1800}
        _engine = create_async_engine(url, **kwargs)
    return _engine


def session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            engine(), class_=AsyncSession, expire_on_commit=False, autoflush=False
        )
    return _session_factory


@contextlib.asynccontextmanager
async def session_scope() -> AsyncIterator[AsyncSession]:
    """Tranzaksiyali sessiya: xatoda avtomatik rollback."""
    async with session_factory()() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_session() -> AsyncIterator[AsyncSession]:
    async with session_factory()() as session:
        yield session


async def init_db(*, create_all: bool = True) -> bool:
    """Bazani tayyorlaydi. Ulanib bo'lmasa — False (bot baribir ishlaydi)."""
    from database import models  # noqa: F401  — modellar ro'yxatga olinishi uchun

    try:
        if create_all:
            # Alembic ishlatilsa ham, bu xavfsiz: mavjud jadvallarga tegmaydi.
            async with engine().begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        kind = "PostgreSQL" if uses_postgres() else "SQLite (zaxira)"
        log.info("Baza tayyor: %s", kind)
        return True
    except Exception as e:
        log.error("Bazaga ulanib bo'lmadi (%s). Admin panel vaqtincha ishlamaydi: %s",
                  db_url().split("@")[-1], e)
        return False


async def shutdown_db() -> None:
    global _engine, _session_factory
    if _engine is not None:
        with contextlib.suppress(Exception):
            await _engine.dispose()
    _engine = None
    _session_factory = None
