"""Сущность Stock — остаток товара на конкретном складе.

Хранит два числа:
  available_qty — сколько можно зарезервировать
  reserved_qty — сколько уже зарезервировано

Бизнес-правила:
  - reserve(qty): available -= qty, reserved += qty
  - release(qty): reserved -= qty, available += qty  (отмена резерва)
  - confirm(qty): reserved -= qty  (товар ушёл окончательно)
  - inbound(qty): available += qty  (пополнение)
"""

from dataclasses import dataclass
from uuid import UUID, uuid4

from src.domain.exceptions import InsufficientStockError


@dataclass
class Stock:
    product_id: UUID
    warehouse_id: UUID
    available_qty: int = 0
    reserved_qty: int = 0
    id: UUID | None = None

    def __post_init__(self) -> None:
        if self.id is None:
            self.id = uuid4()
        if self.available_qty < 0:
            raise ValueError(f"available_qty не может быть < 0, получено {self.available_qty}")
        if self.reserved_qty < 0:
            raise ValueError(f"reserved_qty не может быть < 0, получено {self.reserved_qty}")

    def inbound(self, qty: int) -> None:
        """Пополнение остатка."""
        if qty <= 0:
            raise ValueError("Количество пополнения должно быть > 0")
        self.available_qty += qty

    def reserve(self, qty: int) -> None:
        """Зарезервировать qty единиц. Кидает InsufficientStockError если не хватает."""
        if qty <= 0:
            raise ValueError("Количество резерва должно быть > 0")
        if qty > self.available_qty:
            raise InsufficientStockError(
                available=self.available_qty, requested=qty
            )
        self.available_qty -= qty
        self.reserved_qty += qty

    def release(self, qty: int) -> None:
        """Вернуть qty единиц из резерва обратно в доступные (отмена резерва)."""
        if qty <= 0:
            raise ValueError("Количество возврата должно быть > 0")
        if qty > self.reserved_qty:
            raise ValueError(
                f"Нельзя вернуть {qty}: в резерве только {self.reserved_qty}"
            )
        self.reserved_qty -= qty
        self.available_qty += qty

    def confirm(self, qty: int) -> None:
        """Подтвердить уход qty единиц со склада (подтверждение резерва)."""
        if qty <= 0:
            raise ValueError("Количество подтверждения должно быть > 0")
        if qty > self.reserved_qty:
            raise ValueError(
                f"Нельзя подтвердить {qty}: в резерве только {self.reserved_qty}"
            )
        self.reserved_qty -= qty
