"""Создание async engine и session factory для SQLAlchemy."""

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.infrastructure.config import get_settings


def build_engine():
    settings = get_settings()
    return create_async_engine(
        settings.database_url,
        echo=False,
        pool_size=10,
        max_overflow=5,
        # Явно задаём READ COMMITTED — обоснование в README.md
        # Конкурентная защита обеспечивается через SELECT ... FOR UPDATE
        execution_options={"isolation_level": "READ COMMITTED"},
    )


def build_session_factory(engine=None):
    if engine is None:
        engine = build_engine()
    return async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
