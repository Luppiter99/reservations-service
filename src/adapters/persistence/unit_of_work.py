"""SQLAlchemy-реализация Unit of Work.

Каждый `async with uow` создаёт новую сессию.
Транзакция начинается автоматически при первой DB-операции (autobegin).
rollback() вызывается ВСЕГДА в __aexit__ — commit() единственный способ зафиксировать данные.
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.domain.unit_of_work import UnitOfWork
from src.adapters.persistence.repositories import (
    SqlProductRepository,
    SqlWarehouseRepository,
    SqlStockRepository,
    SqlReservationRepository,
)


class SqlAlchemyUnitOfWork(UnitOfWork):
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        self._session: AsyncSession = self._session_factory()
        self.products = SqlProductRepository(self._session)
        self.warehouses = SqlWarehouseRepository(self._session)
        self.stocks = SqlStockRepository(self._session)
        self.reservations = SqlReservationRepository(self._session)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        # Rollback всегда — commit() единственный способ зафиксировать данные.
        # Если commit() был вызван, rollback() ничего не сделает.
        # Если commit() не был вызван — изменения откатятся явно.
        await self.rollback()
        await self._session.close()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()
