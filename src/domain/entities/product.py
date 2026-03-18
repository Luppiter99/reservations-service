"""Сущность Product — товар в справочнике."""

from dataclasses import dataclass
from uuid import UUID, uuid4


@dataclass
class Product:
    sku: str
    name: str
    id: UUID | None = None

    def __post_init__(self) -> None:
        if self.id is None:
            self.id = uuid4()
        if not self.sku or not self.sku.strip():
            raise ValueError("SKU не может быть пустым")
        if not self.name or not self.name.strip():
            raise ValueError("Название товара не может быть пустым")
