"""Общие фикстуры для всех тестов.

Интеграционные и API-тесты используют тестовую PostgreSQL.
Unit-тесты не трогают БД вообще.
"""

import os

import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from src.adapters.persistence.models import Base
from src.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork

TEST_DB_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/reservations_test",
)


@pytest_asyncio.fixture(scope="session")
async def engine():
    """Async engine на тестовую БД. Создаёт таблицы в начале, дропает в конце."""
    eng = create_async_engine(TEST_DB_URL, echo=False)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await eng.dispose()


@pytest_asyncio.fixture
async def session_factory(engine):
    """Session factory, привязанная к тестовому engine."""
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    yield factory


@pytest_asyncio.fixture
async def uow(session_factory):
    """UnitOfWork для тестов."""
    return SqlAlchemyUnitOfWork(session_factory)


@pytest_asyncio.fixture
async def clean_tables(engine):
    """Очищаем все таблицы после каждого теста. НЕ autouse — подключается в integration и api."""
    yield
    async with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(table.delete())
