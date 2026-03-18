"""Доменные исключения.

Бизнес-ошибки, которые не зависят от инфраструктуры.
"""


class DomainError(Exception):
    """Базовое доменное исключение."""


class InsufficientStockError(DomainError):
    """Попытка зарезервировать больше товара, чем доступно."""

    def __init__(self, available: int, requested: int) -> None:
        self.available = available
        self.requested = requested
        super().__init__(
            f"Недостаточно товара: доступно {available}, запрошено {requested}"
        )


class InvalidStateTransitionError(DomainError):
    """Недопустимый переход статуса резерва (например, CANCELLED → CONFIRMED)."""

    def __init__(self, current_status: str, target_status: str) -> None:
        self.current_status = current_status
        self.target_status = target_status
        super().__init__(
            f"Нельзя перейти из {current_status} в {target_status}"
        )


class StockNotFoundError(DomainError):
    """Остаток по данному товару/складу не найден."""


class ReservationNotFoundError(DomainError):
    """Резерв не найден."""
