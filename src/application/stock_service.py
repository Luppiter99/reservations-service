"""Use cases: пополнение остатков, получение остатков."""

from uuid import UUID

import structlog
from sqlalchemy.exc import IntegrityError

from src.domain.entities import Stock
from src.domain.exceptions import StockNotFoundError
from src.domain.unit_of_work import UnitOfWork
from src.application.dto import InboundStockDTO

logger = structlog.get_logger()


class StockService:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def inbound(self, dto: InboundStockDTO) -> Stock:
        """Пополнить остаток. Если записи Stock ещё нет — создать.

        При конкурентном первом inbound на одну пару (product_id, warehouse_id)
        один запрос создаст Stock, второй получит IntegrityError от unique constraint.
        В этом случае делаем retry: читаем уже созданный Stock и пополняем его.
        """
        async with self._uow:
            product = await self._uow.products.get_by_id(dto.product_id)
            if product is None:
                raise StockNotFoundError(f"Товар {dto.product_id} не найден")

            warehouse = await self._uow.warehouses.get_by_id(dto.warehouse_id)
            if warehouse is None:
                raise StockNotFoundError(f"Склад {dto.warehouse_id} не найден")

            stock = await self._uow.stocks.get_for_update(
                dto.product_id, dto.warehouse_id
            )
            if stock is None:
                try:
                    stock = Stock(
                        product_id=dto.product_id,
                        warehouse_id=dto.warehouse_id,
                    )
                    stock.inbound(dto.qty)
                    stock = await self._uow.stocks.add(stock)
                    await self._uow.commit()
                except IntegrityError:
                    # Конкурентный запрос уже создал Stock — откатываем и читаем заново
                    await self._uow.rollback()
                    stock = await self._uow.stocks.get_for_update(
                        dto.product_id, dto.warehouse_id
                    )
                    stock.inbound(dto.qty)
                    await self._uow.stocks.update(stock)
                    await self._uow.commit()
            else:
                stock.inbound(dto.qty)
                await self._uow.stocks.update(stock)
                await self._uow.commit()

            logger.info(
                "stock_inbound",
                product_id=str(dto.product_id),
                warehouse_id=str(dto.warehouse_id),
                qty=dto.qty,
                available_qty=stock.available_qty,
            )
            return stock

    async def get_stocks(
        self,
        sku: str | None = None,
        warehouse_id: UUID | None = None,
    ) -> list[Stock]:
        async with self._uow:
            return await self._uow.stocks.get_all(
                sku=sku, warehouse_id=warehouse_id
            )
