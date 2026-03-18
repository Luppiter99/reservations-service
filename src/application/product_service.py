"""Use case: управление товарами."""

import structlog

from src.domain.entities import Product
from src.domain.unit_of_work import UnitOfWork
from src.application.dto import CreateProductDTO

logger = structlog.get_logger()


class ProductService:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def create_product(self, dto: CreateProductDTO) -> Product:
        async with self._uow:
            product = Product(sku=dto.sku, name=dto.name)
            product = await self._uow.products.add(product)
            await self._uow.commit()
            logger.info("product_created", product_id=str(product.id), sku=product.sku)
            return product
