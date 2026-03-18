"""Перечисления доменного слоя."""

from enum import StrEnum


class ReservationStatus(StrEnum):
    """Жизненный цикл резерва: NEW → CONFIRMED или NEW → CANCELLED."""

    NEW = "NEW"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
