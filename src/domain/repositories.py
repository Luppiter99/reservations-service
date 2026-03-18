"""Абстрактные репозитории (порты).

Домен определяет ЧТО ему нужно, но не знает КАК это реализовано.
Реализации живут в adapters/persistence/repositories.py.
"""

from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.entities import Product, Warehouse, Stock, Reservation


class ProductRepository(ABC):
    @abstractmethod
    async def add(self, product: Product) -> Product: ...

    @abstractmethod
    async def get_by_id(self, product_id: UUID) -> Product | None: ...


class WarehouseRepository(ABC):
    @abstractmethod
    async def add(self, warehouse: Warehouse) -> Warehouse: ...

    @abstractmethod
    async def get_by_id(self, warehouse_id: UUID) -> Warehouse | None: ...


class StockRepository(ABC):
    @abstractmethod
    async def add(self, stock: Stock) -> Stock: ...

    @abstractmethod
    async def get(self, product_id: UUID, warehouse_id: UUID) -> Stock | None:
        """Получить остаток без блокировки."""
        ...

    @abstractmethod
    async def get_for_update(self, product_id: UUID, warehouse_id: UUID) -> Stock | None:
        """Получить остаток с SELECT ... FOR UPDATE (блокировка строки)."""
        ...

    @abstractmethod
    async def get_all(
        self,
        sku: str | None = None,
        warehouse_id: UUID | None = None,
    ) -> list[Stock]:
        """Получить остатки с опциональными фильтрами."""
        ...

    @abstractmethod
    async def update(self, stock: Stock) -> None: ...


class ReservationRepository(ABC):
    @abstractmethod
    async def add(self, reservation: Reservation) -> Reservation: ...

    @abstractmethod
    async def get_by_id(self, reservation_id: UUID) -> Reservation | None: ...

    @abstractmethod
    async def get_for_update(self, reservation_id: UUID) -> Reservation | None:
        """Получить резерв с SELECT ... FOR UPDATE (блокировка строки)."""
        ...

    @abstractmethod
    async def update(self, reservation: Reservation) -> None: ...
