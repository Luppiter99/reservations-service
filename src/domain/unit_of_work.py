"""Абстрактный Unit of Work.

Управляет транзакцией и предоставляет доступ к репозиториям.
Реализация живёт в adapters/persistence/unit_of_work.py.
"""

from abc import ABC, abstractmethod

from src.domain.repositories import (
    ProductRepository,
    WarehouseRepository,
    StockRepository,
    ReservationRepository,
)


class UnitOfWork(ABC):
    products: ProductRepository
    warehouses: WarehouseRepository
    stocks: StockRepository
    reservations: ReservationRepository

    @abstractmethod
    async def __aenter__(self) -> "UnitOfWork": ...

    @abstractmethod
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None: ...

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...
