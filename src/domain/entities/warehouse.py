"""Сущность Warehouse — склад."""

from dataclasses import dataclass
from uuid import UUID, uuid4


@dataclass
class Warehouse:
    name: str
    id: UUID | None = None

    def __post_init__(self) -> None:
        if self.id is None:
            self.id = uuid4()
        if not self.name or not self.name.strip():
            raise ValueError("Название склада не может быть пустым")
