"""Сущность Reservation — резерв товара.

Жизненный цикл:
  NEW → CONFIRMED  (подтверждение)
  NEW → CANCELLED  (отмена)

Идемпотентность:
  confirm() на CONFIRMED → ничего не делает, возвращает False
  cancel() на CANCELLED → ничего не делает, возвращает False
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.domain.enums import ReservationStatus
from src.domain.exceptions import InvalidStateTransitionError


def utc_now():
    return datetime.now(timezone.utc)


@dataclass
class Reservation:
    product_id: UUID
    warehouse_id: UUID
    qty: int
    status: ReservationStatus = ReservationStatus.NEW
    id: UUID | None = None
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if self.id is None:
            self.id = uuid4()
        if self.qty <= 0:
            raise ValueError(f"Количество резерва должно быть > 0, получено {self.qty}")

    def confirm(self) -> bool:
        """Подтвердить резерв.

        Returns:
            True — статус реально изменился.
            False — уже был CONFIRMED (идемпотентность).

        Raises:
            InvalidStateTransitionError — если статус CANCELLED.
        """
        if self.status == ReservationStatus.CONFIRMED:
            return False  # идемпотентность
        if self.status != ReservationStatus.NEW:
            raise InvalidStateTransitionError(self.status, ReservationStatus.CONFIRMED)
        self.status = ReservationStatus.CONFIRMED
        self.updated_at = datetime.now(timezone.utc)
        return True

    def cancel(self) -> bool:
        """Отменить резерв.

        Returns:
            True — статус реально изменился.
            False — уже был CANCELLED (идемпотентность).

        Raises:
            InvalidStateTransitionError — если статус CONFIRMED.
        """
        if self.status == ReservationStatus.CANCELLED:
            return False  # идемпотентность
        if self.status != ReservationStatus.NEW:
            raise InvalidStateTransitionError(self.status, ReservationStatus.CANCELLED)
        self.status = ReservationStatus.CANCELLED
        self.updated_at = datetime.now(timezone.utc)
        return True
