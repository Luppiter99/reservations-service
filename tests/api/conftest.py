"""Фикстуры для API-тестов — AsyncClient поверх FastAPI app.

session_factory берётся из корневого conftest.py (pytest находит автоматически).
"""

import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from src.adapters.api.app import create_app
from src.adapters.api.dependencies import get_session_factory


@pytest_asyncio.fixture(autouse=True)
async def _clean(clean_tables):
    """Прокси: включает clean_tables как autouse для этой папки."""
    yield


@pytest_asyncio.fixture
async def client(session_factory):
    """HTTP-клиент, подключённый к тестовой БД."""
    app = create_app()

    # Подменяем session factory на тестовую
    app.dependency_overrides[get_session_factory] = lambda: session_factory

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
