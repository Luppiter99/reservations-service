"""Тест конкурентного доступа.

Сценарий из задания:
  Есть 10 единиц товара.
  Два параллельных запроса пытаются зарезервировать по 8.
  Корректный результат: успешен только один, суммарно НЕ 16.
"""

import asyncio

from uuid import uuid4

from src.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from src.application.dto import CreateProductDTO, CreateWarehouseDTO, InboundStockDTO, CreateReservationDTO
from src.application.product_service import ProductService
from src.application.warehouse_service import WarehouseService
from src.application.stock_service import StockService
from src.application.reservation_service import ReservationService
from src.domain.exceptions import InsufficientStockError


async def test_concurrent_reservation_does_not_overbook(session_factory):
    """Два одновременных резерва по 8 из 10 — только один должен пройти."""

    # Setup: создаём продукт, склад, пополняем 10 единиц
    uow = SqlAlchemyUnitOfWork(session_factory)
    product = await ProductService(uow).create_product(
        CreateProductDTO(sku=f"RACE-{uuid4().hex[:6]}", name="Race Test")
    )
    warehouse = await WarehouseService(uow).create_warehouse(
        CreateWarehouseDTO(name="Race Warehouse")
    )
    await StockService(uow).inbound(
        InboundStockDTO(product_id=product.id, warehouse_id=warehouse.id, qty=10)
    )

    # Два параллельных резерва по 8 — каждый на СВОЁМ UoW (= своя транзакция)
    results = []
    errors = []

    async def try_reserve():
        uow_local = SqlAlchemyUnitOfWork(session_factory)
        try:
            r = await ReservationService(uow_local).create_reservation(
                CreateReservationDTO(
                    product_id=product.id,
                    warehouse_id=warehouse.id,
                    qty=8,
                )
            )
            results.append(r)
        except InsufficientStockError as e:
            errors.append(e)

    await asyncio.gather(try_reserve(), try_reserve())

    # Ровно один успешен, один упал
    assert len(results) == 1, f"Ожидался 1 успешный резерв, получили {len(results)}"
    assert len(errors) == 1, f"Ожидалась 1 ошибка, получили {len(errors)}"

    # Проверяем итоговое состояние остатка
    uow_check = SqlAlchemyUnitOfWork(session_factory)
    stocks = await StockService(uow_check).get_stocks(warehouse_id=warehouse.id)
    stock = stocks[0]
    assert stock.available_qty == 2  # 10 - 8
    assert stock.reserved_qty == 8
    assert stock.available_qty + stock.reserved_qty == 10  # инвариант


async def test_concurrent_first_inbound_no_500(session_factory):
    """Два одновременных inbound на несуществующий stock — оба должны пройти.

    Один создаст Stock, второй получит IntegrityError от unique constraint,
    откатится и пополнит уже созданный Stock через retry.
    """
    uow = SqlAlchemyUnitOfWork(session_factory)
    product = await ProductService(uow).create_product(
        CreateProductDTO(sku=f"INB-{uuid4().hex[:6]}", name="Inbound Race")
    )
    warehouse = await WarehouseService(uow).create_warehouse(
        CreateWarehouseDTO(name="Inbound Warehouse")
    )

    results = []
    errors = []

    async def try_inbound():
        uow_local = SqlAlchemyUnitOfWork(session_factory)
        try:
            stock = await StockService(uow_local).inbound(
                InboundStockDTO(
                    product_id=product.id,
                    warehouse_id=warehouse.id,
                    qty=50,
                )
            )
            results.append(stock)
        except Exception as e:
            errors.append(e)

    await asyncio.gather(try_inbound(), try_inbound())

    # Оба должны пройти — ни одного 500
    assert len(errors) == 0, f"Ожидалось 0 ошибок, получили: {errors}"
    assert len(results) == 2

    # Итоговый остаток = 50 + 50 = 100
    uow_check = SqlAlchemyUnitOfWork(session_factory)
    stocks = await StockService(uow_check).get_stocks(warehouse_id=warehouse.id)
    assert len(stocks) == 1
    assert stocks[0].available_qty == 100
