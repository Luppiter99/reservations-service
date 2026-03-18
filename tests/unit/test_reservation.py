"""Unit-тесты сущности Reservation.

Тестируем переходы статусов и идемпотентность.
"""

import pytest
from uuid import uuid4

from src.domain.entities.reservation import Reservation
from src.domain.enums import ReservationStatus
from src.domain.exceptions import InvalidStateTransitionError


class TestReservationConfirm:
    def test_confirm_from_new(self):
        r = Reservation(product_id=uuid4(), warehouse_id=uuid4(), qty=10)
        assert r.status == ReservationStatus.NEW

        changed = r.confirm()

        assert changed is True
        assert r.status == ReservationStatus.CONFIRMED

    def test_confirm_idempotent(self):
        """Повторный confirm на CONFIRMED — ничего не ломает, возвращает False."""
        r = Reservation(product_id=uuid4(), warehouse_id=uuid4(), qty=10)
        r.confirm()

        changed = r.confirm()

        assert changed is False
        assert r.status == ReservationStatus.CONFIRMED

    def test_confirm_from_cancelled_raises(self):
        r = Reservation(product_id=uuid4(), warehouse_id=uuid4(), qty=10)
        r.cancel()

        with pytest.raises(InvalidStateTransitionError) as exc_info:
            r.confirm()
        assert exc_info.value.current_status == ReservationStatus.CANCELLED
        assert exc_info.value.target_status == ReservationStatus.CONFIRMED


class TestReservationCancel:
    def test_cancel_from_new(self):
        r = Reservation(product_id=uuid4(), warehouse_id=uuid4(), qty=10)
        changed = r.cancel()
        assert changed is True
        assert r.status == ReservationStatus.CANCELLED

    def test_cancel_idempotent(self):
        """Повторный cancel на CANCELLED — ничего не ломает, возвращает False."""
        r = Reservation(product_id=uuid4(), warehouse_id=uuid4(), qty=10)
        r.cancel()

        changed = r.cancel()

        assert changed is False
        assert r.status == ReservationStatus.CANCELLED

    def test_cancel_from_confirmed_raises(self):
        r = Reservation(product_id=uuid4(), warehouse_id=uuid4(), qty=10)
        r.confirm()

        with pytest.raises(InvalidStateTransitionError) as exc_info:
            r.cancel()
        assert exc_info.value.current_status == ReservationStatus.CONFIRMED
        assert exc_info.value.target_status == ReservationStatus.CANCELLED


class TestReservationCreation:
    def test_default_status_is_new(self):
        r = Reservation(product_id=uuid4(), warehouse_id=uuid4(), qty=5)
        assert r.status == ReservationStatus.NEW

    def test_id_auto_generated(self):
        r = Reservation(product_id=uuid4(), warehouse_id=uuid4(), qty=5)
        assert r.id is not None

    def test_timestamps_set(self):
        r = Reservation(product_id=uuid4(), warehouse_id=uuid4(), qty=5)
        assert r.created_at is not None
        assert r.updated_at is not None

    def test_zero_qty_raises(self):
        with pytest.raises(ValueError, match="> 0"):
            Reservation(product_id=uuid4(), warehouse_id=uuid4(), qty=0)

    def test_negative_qty_raises(self):
        with pytest.raises(ValueError, match="> 0"):
            Reservation(product_id=uuid4(), warehouse_id=uuid4(), qty=-5)
