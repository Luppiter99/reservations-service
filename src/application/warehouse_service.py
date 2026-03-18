"""Use case: управление складами."""

import structlog

from src.domain.entities import Warehouse
from src.domain.unit_of_work import UnitOfWork
from src.application.dto import CreateWarehouseDTO

logger = structlog.get_logger()


class WarehouseService:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def create_warehouse(self, dto: CreateWarehouseDTO) -> Warehouse:
        async with self._uow:
            warehouse = Warehouse(name=dto.name)
            warehouse = await self._uow.warehouses.add(warehouse)
            await self._uow.commit()
            logger.info("warehouse_created", warehouse_id=str(warehouse.id))
            return warehouse
