"""FastAPI Depends — инъекция зависимостей.

Все функции связаны через Depends(), чтобы dependency_overrides
(используемые в тестах) корректно пробрасывались по цепочке.

get_uow() — единственное место, где adapters знают про SqlAlchemy.
Все сервисы получают абстрактный UnitOfWork.
"""

from functools import lru_cache

from fastapi import Depends
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from src.domain.unit_of_work import UnitOfWork
from src.infrastructure.database import build_engine, build_session_factory
from src.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from src.application.product_service import ProductService
from src.application.warehouse_service import WarehouseService
from src.application.stock_service import StockService
from src.application.reservation_service import ReservationService
from src.application.report_service import ReportService


@lru_cache
def get_session_factory() -> async_sessionmaker[AsyncSession]:
    engine = build_engine()
    return build_session_factory(engine)


def get_uow(
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
) -> UnitOfWork:
    return SqlAlchemyUnitOfWork(session_factory)


def get_product_service(
    uow: UnitOfWork = Depends(get_uow),
) -> ProductService:
    return ProductService(uow)


def get_warehouse_service(
    uow: UnitOfWork = Depends(get_uow),
) -> WarehouseService:
    return WarehouseService(uow)


def get_stock_service(
    uow: UnitOfWork = Depends(get_uow),
) -> StockService:
    return StockService(uow)


def get_reservation_service(
    uow: UnitOfWork = Depends(get_uow),
) -> ReservationService:
    return ReservationService(uow)


def get_report_service() -> ReportService:
    return ReportService()
