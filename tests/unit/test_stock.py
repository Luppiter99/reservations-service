"""Unit-тесты сущности Stock.

Тестируем чистую бизнес-логику без БД.
"""

import pytest
from uuid import uuid4

from src.domain.entities.stock import Stock
from src.domain.exceptions import InsufficientStockError


class TestStockInvariants:
    def test_negative_available_qty_raises(self):
        with pytest.raises(ValueError, match="available_qty"):
            Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=-1)

    def test_negative_reserved_qty_raises(self):
        with pytest.raises(ValueError, match="reserved_qty"):
            Stock(product_id=uuid4(), warehouse_id=uuid4(), reserved_qty=-1)

    def test_zero_values_ok(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=0, reserved_qty=0)
        assert stock.available_qty == 0
        assert stock.reserved_qty == 0


class TestStockInbound:
    def test_inbound_increases_available(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=0)
        stock.inbound(100)
        assert stock.available_qty == 100

    def test_inbound_adds_to_existing(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=50)
        stock.inbound(30)
        assert stock.available_qty == 80

    def test_inbound_zero_raises(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4())
        with pytest.raises(ValueError):
            stock.inbound(0)

    def test_inbound_negative_raises(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4())
        with pytest.raises(ValueError):
            stock.inbound(-5)


class TestStockReserve:
    def test_reserve_success(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=100)
        stock.reserve(10)
        assert stock.available_qty == 90
        assert stock.reserved_qty == 10

    def test_reserve_exact_amount(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=10)
        stock.reserve(10)
        assert stock.available_qty == 0
        assert stock.reserved_qty == 10

    def test_reserve_insufficient_raises(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=5)
        with pytest.raises(InsufficientStockError) as exc_info:
            stock.reserve(10)
        assert exc_info.value.available == 5
        assert exc_info.value.requested == 10

    def test_reserve_zero_raises(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=100)
        with pytest.raises(ValueError):
            stock.reserve(0)

    def test_reserve_negative_raises(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=100)
        with pytest.raises(ValueError):
            stock.reserve(-1)

    def test_reserve_does_not_mutate_on_failure(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=5, reserved_qty=0)
        with pytest.raises(InsufficientStockError):
            stock.reserve(10)
        assert stock.available_qty == 5
        assert stock.reserved_qty == 0


class TestStockRelease:
    def test_release_returns_to_available(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=90, reserved_qty=10)
        stock.release(10)
        assert stock.available_qty == 100
        assert stock.reserved_qty == 0

    def test_release_more_than_reserved_raises(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=90, reserved_qty=5)
        with pytest.raises(ValueError, match="в резерве только 5"):
            stock.release(10)

    def test_release_zero_raises(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=90, reserved_qty=10)
        with pytest.raises(ValueError):
            stock.release(0)

    def test_release_does_not_mutate_on_failure(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=90, reserved_qty=5)
        with pytest.raises(ValueError):
            stock.release(10)
        assert stock.available_qty == 90
        assert stock.reserved_qty == 5


class TestStockConfirm:
    def test_confirm_decreases_reserved(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=90, reserved_qty=10)
        stock.confirm(10)
        assert stock.reserved_qty == 0
        assert stock.available_qty == 90  # available не меняется при confirm

    def test_confirm_more_than_reserved_raises(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=90, reserved_qty=5)
        with pytest.raises(ValueError, match="в резерве только 5"):
            stock.confirm(10)

    def test_confirm_zero_raises(self):
        stock = Stock(product_id=uuid4(), warehouse_id=uuid4(), available_qty=90, reserved_qty=10)
        with pytest.raises(ValueError):
            stock.confirm(0)
