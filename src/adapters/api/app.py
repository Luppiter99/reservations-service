"""FastAPI application factory.

Собирает всё вместе: роуты, middleware, observability.
Запуск: uvicorn src.adapters.api.app:create_app --factory
"""

from fastapi import FastAPI

from src.adapters.api.routes import (
    products,
    warehouses,
    stocks,
    reservations,
    reports,
    health,
)
from src.adapters.observability.logging import setup_logging
from src.adapters.observability.middleware import RequestContextMiddleware


def create_app() -> FastAPI:
    setup_logging()

    app = FastAPI(
        title="Reservations Service",
        description="Backend-сервис управления резервированием товаров",
        version="0.1.0",
    )

    # Middleware
    app.add_middleware(RequestContextMiddleware)

    # Routes
    app.include_router(health.router)
    app.include_router(products.router)
    app.include_router(warehouses.router)
    app.include_router(stocks.router)
    app.include_router(reservations.router)
    app.include_router(reports.router)

    return app
