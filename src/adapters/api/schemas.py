"""Pydantic-схемы для HTTP API.

Pydantic живёт ТОЛЬКО здесь — application и domain от него не зависят.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


# ──── Requests ──────────────────────────────────────────────────

class CreateProductRequest(BaseModel):
    sku: str = Field(..., min_length=1, max_length=100)
    name: str = Field(..., min_length=1, max_length=255)

    @field_validator("sku", "name", mode="before")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        if isinstance(v, str):
            v = v.strip()
        return v


class CreateWarehouseRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)

    @field_validator("name", mode="before")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        if isinstance(v, str):
            v = v.strip()
        return v


class InboundStockRequest(BaseModel):
    product_id: UUID
    warehouse_id: UUID
    qty: int = Field(..., gt=0)


class CreateReservationRequest(BaseModel):
    product_id: UUID
    warehouse_id: UUID
    qty: int = Field(..., gt=0)


# ──── Responses ─────────────────────────────────────────────────

class ProductResponse(BaseModel):
    id: UUID
    sku: str
    name: str


class WarehouseResponse(BaseModel):
    id: UUID
    name: str


class StockResponse(BaseModel):
    id: UUID
    product_id: UUID
    warehouse_id: UUID
    available_qty: int
    reserved_qty: int


class ReservationResponse(BaseModel):
    id: UUID
    product_id: UUID
    warehouse_id: UUID
    qty: int
    status: str
    created_at: datetime
    updated_at: datetime


class ReportResponse(BaseModel):
    by_status: dict[str, int]
    by_warehouse: dict[str, int]
    top_skus: list[dict]