"""SQLAlchemy-реализации репозиториев.

Конвертируют ORM-модели ↔ доменные сущности.
Вся SQL-специфика скрыта здесь.
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities import Product, Warehouse, Stock, Reservation
from src.domain.enums import ReservationStatus
from src.domain.repositories import (
    ProductRepository,
    WarehouseRepository,
    StockRepository,
    ReservationRepository,
)
from src.adapters.persistence.models import (
    ProductModel,
    WarehouseModel,
    StockModel,
    ReservationModel,
)


# ──── Маппинг: ORM ↔ Domain ────────────────────────────────────

def _product_to_domain(m: ProductModel) -> Product:
    return Product(id=m.id, sku=m.sku, name=m.name)


def _warehouse_to_domain(m: WarehouseModel) -> Warehouse:
    return Warehouse(id=m.id, name=m.name)


def _stock_to_domain(m: StockModel) -> Stock:
    return Stock(
        id=m.id,
        product_id=m.product_id,
        warehouse_id=m.warehouse_id,
        available_qty=m.available_qty,
        reserved_qty=m.reserved_qty,
    )


def _reservation_to_domain(m: ReservationModel) -> Reservation:
    return Reservation(
        id=m.id,
        product_id=m.product_id,
        warehouse_id=m.warehouse_id,
        qty=m.qty,
        status=ReservationStatus(m.status),
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


# ──── Repositories ──────────────────────────────────────────────

class SqlProductRepository(ProductRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, product: Product) -> Product:
        model = ProductModel(id=product.id, sku=product.sku, name=product.name)
        self._session.add(model)
        await self._session.flush()
        return _product_to_domain(model)

    async def get_by_id(self, product_id: UUID) -> Product | None:
        model = await self._session.get(ProductModel, product_id)
        return _product_to_domain(model) if model else None


class SqlWarehouseRepository(WarehouseRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, warehouse: Warehouse) -> Warehouse:
        model = WarehouseModel(id=warehouse.id, name=warehouse.name)
        self._session.add(model)
        await self._session.flush()
        return _warehouse_to_domain(model)

    async def get_by_id(self, warehouse_id: UUID) -> Warehouse | None:
        model = await self._session.get(WarehouseModel, warehouse_id)
        return _warehouse_to_domain(model) if model else None


class SqlStockRepository(StockRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, stock: Stock) -> Stock:
        model = StockModel(
            id=stock.id,
            product_id=stock.product_id,
            warehouse_id=stock.warehouse_id,
            available_qty=stock.available_qty,
            reserved_qty=stock.reserved_qty,
        )
        self._session.add(model)
        await self._session.flush()
        return _stock_to_domain(model)

    async def get(self, product_id: UUID, warehouse_id: UUID) -> Stock | None:
        stmt = select(StockModel).where(
            StockModel.product_id == product_id,
            StockModel.warehouse_id == warehouse_id,
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return _stock_to_domain(model) if model else None

    async def get_for_update(self, product_id: UUID, warehouse_id: UUID) -> Stock | None:
        """SELECT ... FOR UPDATE — блокирует строку до конца транзакции."""
        stmt = (
            select(StockModel)
            .where(
                StockModel.product_id == product_id,
                StockModel.warehouse_id == warehouse_id,
            )
            .with_for_update()
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return _stock_to_domain(model) if model else None

    async def get_all(
        self,
        sku: str | None = None,
        warehouse_id: UUID | None = None,
    ) -> list[Stock]:
        stmt = select(StockModel)
        if sku is not None:
            # JOIN с products чтобы фильтровать по SKU
            stmt = stmt.join(
                ProductModel, StockModel.product_id == ProductModel.id
            ).where(ProductModel.sku == sku)
        if warehouse_id is not None:
            stmt = stmt.where(StockModel.warehouse_id == warehouse_id)
        result = await self._session.execute(stmt)
        return [_stock_to_domain(m) for m in result.scalars().all()]

    async def update(self, stock: Stock) -> None:
        model = await self._session.get(StockModel, stock.id)
        if model:
            model.available_qty = stock.available_qty
            model.reserved_qty = stock.reserved_qty
            await self._session.flush()


class SqlReservationRepository(ReservationRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, reservation: Reservation) -> Reservation:
        model = ReservationModel(
            id=reservation.id,
            product_id=reservation.product_id,
            warehouse_id=reservation.warehouse_id,
            qty=reservation.qty,
            status=reservation.status.value,
            created_at=reservation.created_at,
            updated_at=reservation.updated_at,
        )
        self._session.add(model)
        await self._session.flush()
        return _reservation_to_domain(model)

    async def get_by_id(self, reservation_id: UUID) -> Reservation | None:
        model = await self._session.get(ReservationModel, reservation_id)
        return _reservation_to_domain(model) if model else None

    async def get_for_update(self, reservation_id: UUID) -> Reservation | None:
        """SELECT ... FOR UPDATE — блокирует строку резерва до конца транзакции."""
        stmt = (
            select(ReservationModel)
            .where(ReservationModel.id == reservation_id)
            .with_for_update()
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return _reservation_to_domain(model) if model else None

    async def update(self, reservation: Reservation) -> None:
        model = await self._session.get(ReservationModel, reservation.id)
        if model:
            model.status = reservation.status.value
            model.updated_at = reservation.updated_at
            await self._session.flush()
