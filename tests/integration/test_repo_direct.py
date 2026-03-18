"""Интеграционные тесты: прямая работа репозиториев с PostgreSQL.

Тестируем CRUD и FOR UPDATE без service layer.
"""

from uuid import uuid4

from src.domain.entities import Product, Warehouse, Stock, Reservation
from src.domain.enums import ReservationStatus


class TestProductRepository:
    async def test_add_and_get(self, uow):
        async with uow:
            product = Product(sku="REPO-001", name="Test Product")
            saved = await uow.products.add(product)
            await uow.commit()

        async with uow:
            found = await uow.products.get_by_id(saved.id)
            assert found is not None
            assert found.sku == "REPO-001"
            assert found.name == "Test Product"

    async def test_get_nonexistent_returns_none(self, uow):
        async with uow:
            result = await uow.products.get_by_id(uuid4())
            assert result is None


class TestWarehouseRepository:
    async def test_add_and_get(self, uow):
        async with uow:
            warehouse = Warehouse(name="Repo Warehouse")
            saved = await uow.warehouses.add(warehouse)
            await uow.commit()

        async with uow:
            found = await uow.warehouses.get_by_id(saved.id)
            assert found is not None
            assert found.name == "Repo Warehouse"


class TestStockRepository:
    async def _create_product_and_warehouse(self, uow):
        product = Product(sku=f"S-{uuid4().hex[:6]}", name="T")
        warehouse = Warehouse(name="W")
        product = await uow.products.add(product)
        warehouse = await uow.warehouses.add(warehouse)
        await uow.commit()
        return product, warehouse

    async def test_add_and_get(self, uow):
        async with uow:
            product, warehouse = await self._create_product_and_warehouse(uow)

        async with uow:
            stock = Stock(product_id=product.id, warehouse_id=warehouse.id, available_qty=50)
            saved = await uow.stocks.add(stock)
            await uow.commit()

        async with uow:
            found = await uow.stocks.get(product.id, warehouse.id)
            assert found is not None
            assert found.available_qty == 50
            assert found.reserved_qty == 0

    async def test_get_for_update(self, uow):
        async with uow:
            product, warehouse = await self._create_product_and_warehouse(uow)

        async with uow:
            stock = Stock(product_id=product.id, warehouse_id=warehouse.id, available_qty=100)
            await uow.stocks.add(stock)
            await uow.commit()

        async with uow:
            locked = await uow.stocks.get_for_update(product.id, warehouse.id)
            assert locked is not None
            assert locked.available_qty == 100

    async def test_update(self, uow):
        async with uow:
            product, warehouse = await self._create_product_and_warehouse(uow)

        async with uow:
            stock = Stock(product_id=product.id, warehouse_id=warehouse.id, available_qty=100)
            saved = await uow.stocks.add(stock)
            await uow.commit()

        async with uow:
            stock = await uow.stocks.get_for_update(product.id, warehouse.id)
            stock.reserve(30)
            await uow.stocks.update(stock)
            await uow.commit()

        async with uow:
            updated = await uow.stocks.get(product.id, warehouse.id)
            assert updated.available_qty == 70
            assert updated.reserved_qty == 30

    async def test_get_all_with_filters(self, uow):
        async with uow:
            p1 = await uow.products.add(Product(sku="FILTER-A", name="A"))
            p2 = await uow.products.add(Product(sku="FILTER-B", name="B"))
            w1 = await uow.warehouses.add(Warehouse(name="W1"))
            w2 = await uow.warehouses.add(Warehouse(name="W2"))
            await uow.stocks.add(Stock(product_id=p1.id, warehouse_id=w1.id, available_qty=10))
            await uow.stocks.add(Stock(product_id=p1.id, warehouse_id=w2.id, available_qty=20))
            await uow.stocks.add(Stock(product_id=p2.id, warehouse_id=w1.id, available_qty=30))
            await uow.commit()

        async with uow:
            # Без фильтров
            all_stocks = await uow.stocks.get_all()
            assert len(all_stocks) == 3

            # По SKU
            by_sku = await uow.stocks.get_all(sku="FILTER-A")
            assert len(by_sku) == 2

            # По складу
            by_wh = await uow.stocks.get_all(warehouse_id=w1.id)
            assert len(by_wh) == 2

            # По SKU + складу
            by_both = await uow.stocks.get_all(sku="FILTER-A", warehouse_id=w1.id)
            assert len(by_both) == 1
            assert by_both[0].available_qty == 10


class TestReservationRepository:
    async def test_add_and_get(self, uow):
        pid, wid = uuid4(), uuid4()
        # Создаём product и warehouse для FK
        async with uow:
            await uow.products.add(Product(id=pid, sku=f"R-{uuid4().hex[:6]}", name="T"))
            await uow.warehouses.add(Warehouse(id=wid, name="W"))
            await uow.commit()

        async with uow:
            reservation = Reservation(product_id=pid, warehouse_id=wid, qty=10)
            saved = await uow.reservations.add(reservation)
            await uow.commit()

        async with uow:
            found = await uow.reservations.get_by_id(saved.id)
            assert found is not None
            assert found.qty == 10
            assert found.status == ReservationStatus.NEW

    async def test_get_for_update(self, uow):
        pid, wid = uuid4(), uuid4()
        async with uow:
            await uow.products.add(Product(id=pid, sku=f"R-{uuid4().hex[:6]}", name="T"))
            await uow.warehouses.add(Warehouse(id=wid, name="W"))
            await uow.commit()

        async with uow:
            reservation = Reservation(product_id=pid, warehouse_id=wid, qty=5)
            saved = await uow.reservations.add(reservation)
            await uow.commit()

        async with uow:
            locked = await uow.reservations.get_for_update(saved.id)
            assert locked is not None
            assert locked.status == ReservationStatus.NEW

    async def test_update_status(self, uow):
        pid, wid = uuid4(), uuid4()
        async with uow:
            await uow.products.add(Product(id=pid, sku=f"R-{uuid4().hex[:6]}", name="T"))
            await uow.warehouses.add(Warehouse(id=wid, name="W"))
            await uow.commit()

        async with uow:
            reservation = Reservation(product_id=pid, warehouse_id=wid, qty=5)
            saved = await uow.reservations.add(reservation)
            await uow.commit()

        async with uow:
            r = await uow.reservations.get_for_update(saved.id)
            r.confirm()
            await uow.reservations.update(r)
            await uow.commit()

        async with uow:
            confirmed = await uow.reservations.get_by_id(saved.id)
            assert confirmed.status == ReservationStatus.CONFIRMED
