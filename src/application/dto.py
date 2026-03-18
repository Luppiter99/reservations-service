"""DTO для application-слоя.

Чистые dataclass'ы — application не зависит от Pydantic.
Конвертация Pydantic ↔ DTO происходит в adapters/api/.
"""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class CreateProductDTO:
    sku: str
    name: str


@dataclass(frozen=True)
class CreateWarehouseDTO:
    name: str


@dataclass(frozen=True)
class InboundStockDTO:
    product_id: UUID
    warehouse_id: UUID
    qty: int


@dataclass(frozen=True)
class CreateReservationDTO:
    product_id: UUID
    warehouse_id: UUID
    qty: int
