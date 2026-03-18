"""Интеграционные тесты use cases — полный цикл через сервисы."""

import pytest
from uuid import uuid4

from src.domain.enums import ReservationStatus
from src.application.dto import CreateProductDTO, CreateWarehouseDTO, InboundStockDTO, CreateReservationDTO
from src.application.product_service import ProductService
from src.application.warehouse_service import WarehouseService
from src.application.stock_service import StockService
from src.application.reservation_service import ReservationService
from src.domain.exceptions import InsufficientStockError


class TestProductService:
    async def test_create_product(self, uow):
        service = ProductService(uow)
        product = await service.create_product(CreateProductDTO(sku="SKU-001", name="Гвозди"))

        assert product.id is not None
        assert product.sku == "SKU-001"


class TestWarehouseService:
    async def test_create_warehouse(self, uow):
        service = WarehouseService(uow)
        warehouse = await service.create_warehouse(CreateWarehouseDTO(name="Склад Москва"))

        assert warehouse.id is not None
        assert warehouse.name == "Склад Москва"


class TestReservationFlow:
    """Полный цикл: продукт → склад → пополнение → резерв → confirm/cancel."""

    async def _setup_stock(self, uow, qty: int = 100):
        """Создаёт продукт, склад, пополняет остаток."""
        product = await ProductService(uow).create_product(
            CreateProductDTO(sku=f"SKU-{uuid4().hex[:6]}", name="Test")
        )
        warehouse = await WarehouseService(uow).create_warehouse(
            CreateWarehouseDTO(name="Test Warehouse")
        )
        stock = await StockService(uow).inbound(
            InboundStockDTO(product_id=product.id, warehouse_id=warehouse.id, qty=qty)
        )
        return product, warehouse, stock

    async def test_create_reservation(self, uow):
        product, warehouse, stock = await self._setup_stock(uow, qty=100)

        reservation = await ReservationService(uow).create_reservation(
            CreateReservationDTO(
                product_id=product.id,
                warehouse_id=warehouse.id,
                qty=10,
            )
        )

        assert reservation.status == ReservationStatus.NEW
        assert reservation.qty == 10

        # Проверяем что остаток обновился
        stocks = await StockService(uow).get_stocks(warehouse_id=warehouse.id)
        assert stocks[0].available_qty == 90
        assert stocks[0].reserved_qty == 10

    async def test_confirm_reservation(self, uow):
        product, warehouse, _ = await self._setup_stock(uow, qty=100)
        rsvc = ReservationService(uow)

        reservation = await rsvc.create_reservation(
            CreateReservationDTO(product_id=product.id, warehouse_id=warehouse.id, qty=10)
        )
        confirmed, changed = await rsvc.confirm_reservation(reservation.id)

        assert changed is True
        assert confirmed.status == ReservationStatus.CONFIRMED

        stocks = await StockService(uow).get_stocks(warehouse_id=warehouse.id)
        assert stocks[0].available_qty == 90
        assert stocks[0].reserved_qty == 0  # reserved ушёл в 0

    async def test_cancel_reservation(self, uow):
        product, warehouse, _ = await self._setup_stock(uow, qty=100)
        rsvc = ReservationService(uow)

        reservation = await rsvc.create_reservation(
            CreateReservationDTO(product_id=product.id, warehouse_id=warehouse.id, qty=10)
        )
        cancelled, changed = await rsvc.cancel_reservation(reservation.id)

        assert changed is True
        assert cancelled.status == ReservationStatus.CANCELLED

        stocks = await StockService(uow).get_stocks(warehouse_id=warehouse.id)
        assert stocks[0].available_qty == 100  # вернулось
        assert stocks[0].reserved_qty == 0

    async def test_insufficient_stock_raises(self, uow):
        product, warehouse, _ = await self._setup_stock(uow, qty=5)

        with pytest.raises(InsufficientStockError):
            await ReservationService(uow).create_reservation(
                CreateReservationDTO(product_id=product.id, warehouse_id=warehouse.id, qty=10)
            )
