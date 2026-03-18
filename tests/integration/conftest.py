"""Интеграционные тесты — autouse очистка таблиц после каждого теста."""

import pytest_asyncio


@pytest_asyncio.fixture(autouse=True)
async def _clean(clean_tables):
    """Прокси-фикстура: включает clean_tables как autouse для этой папки."""
    yield
