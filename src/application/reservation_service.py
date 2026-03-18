"""Use cases: создание, подтверждение, отмена резервов.

Ключевая часть системы. Здесь:
  - явные транзакции (async with uow)
  - SELECT ... FOR UPDATE (через get_for_update)
  - идемпотентность confirm/cancel
  - бизнес-правила делегированы в domain entities
"""

from uuid import UUID

import structlog

from src.domain.entities import Reservation
from src.domain.exceptions import (
    ReservationNotFoundError,
    StockNotFoundError,
)
from src.domain.unit_of_work import UnitOfWork
from src.application.dto import CreateReservationDTO

logger = structlog.get_logger()


class ReservationService:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def create_reservation(self, dto: CreateReservationDTO) -> Reservation:
        """Создать резерв.

        1. Блокируем строку Stock через FOR UPDATE
        2. Вызываем stock.reserve(qty) — домен проверяет доступность
        3. Создаём Reservation(NEW)
        4. Коммитим транзакцию
        """
        async with self._uow:
            stock = await self._uow.stocks.get_for_update(
                dto.product_id, dto.warehouse_id
            )
            if stock is None:
                raise StockNotFoundError(
                    f"Остаток не найден: product={dto.product_id}, warehouse={dto.warehouse_id}"
                )

            # Бизнес-правило: reserve() кинет InsufficientStockError если не хватает
            stock.reserve(dto.qty)
            await self._uow.stocks.update(stock)

            reservation = Reservation(
                product_id=dto.product_id,
                warehouse_id=dto.warehouse_id,
                qty=dto.qty,
            )
            reservation = await self._uow.reservations.add(reservation)
            await self._uow.commit()

            logger.info(
                "reservation_created",
                reservation_id=str(reservation.id),
                product_id=str(dto.product_id),
                warehouse_id=str(dto.warehouse_id),
                qty=dto.qty,
            )
            return reservation

    async def confirm_reservation(self, reservation_id: UUID) -> tuple[Reservation, bool]:
        """Подтвердить резерв.

        Идемпотентность: повторный confirm на CONFIRMED → просто вернёт резерв.

        Returns:
            (reservation, changed) — changed=False означает идемпотентный вызов.
        """
        async with self._uow:
            # FOR UPDATE на резерв — защита от двойного confirm
            reservation = await self._uow.reservations.get_for_update(reservation_id)
            if reservation is None:
                raise ReservationNotFoundError(f"Резерв {reservation_id} не найден")

            changed = reservation.confirm()  # домен: проверка статуса

            if changed:
                stock = await self._uow.stocks.get_for_update(
                    reservation.product_id, reservation.warehouse_id
                )
                stock.confirm(reservation.qty)
                await self._uow.stocks.update(stock)
                await self._uow.reservations.update(reservation)
                await self._uow.commit()
                logger.info(
                    "reservation_confirmed",
                    reservation_id=str(reservation_id),
                )
            else:
                logger.info(
                    "reservation_confirm_idempotent",
                    reservation_id=str(reservation_id),
                )

            return reservation, changed

    async def cancel_reservation(self, reservation_id: UUID) -> tuple[Reservation, bool]:
        """Отменить резерв.

        Идемпотентность: повторный cancel на CANCELLED → просто вернёт резерв.

        Returns:
            (reservation, changed) — changed=False означает идемпотентный вызов.
        """
        async with self._uow:
            # FOR UPDATE на резерв — защита от двойного cancel
            reservation = await self._uow.reservations.get_for_update(reservation_id)
            if reservation is None:
                raise ReservationNotFoundError(f"Резерв {reservation_id} не найден")

            changed = reservation.cancel()  # домен: проверка статуса

            if changed:
                stock = await self._uow.stocks.get_for_update(
                    reservation.product_id, reservation.warehouse_id
                )
                stock.release(reservation.qty)
                await self._uow.stocks.update(stock)
                await self._uow.reservations.update(reservation)
                await self._uow.commit()
                logger.info(
                    "reservation_cancelled",
                    reservation_id=str(reservation_id),
                )
            else:
                logger.info(
                    "reservation_cancel_idempotent",
                    reservation_id=str(reservation_id),
                )

            return reservation, changed

    async def get_reservation(self, reservation_id: UUID) -> Reservation:
        """Получить резерв по ID. Read-only — commit не нужен."""
        async with self._uow:
            reservation = await self._uow.reservations.get_by_id(reservation_id)
            if reservation is None:
                raise ReservationNotFoundError(f"Резерв {reservation_id} не найден")
            return reservation
