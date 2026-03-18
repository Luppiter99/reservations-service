"""POST /stocks/inbound — пополнение. GET /stocks — остатки с фильтрами."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from src.adapters.api.schemas import InboundStockRequest, StockResponse
from src.adapters.api.dependencies import get_stock_service
from src.application.stock_service import StockService
from src.application.dto import InboundStockDTO
from src.domain.exceptions import StockNotFoundError

router = APIRouter(tags=["stocks"])


@router.post("/stocks/inbound", response_model=StockResponse, status_code=200)
async def inbound_stock(
    body: InboundStockRequest,
    service: StockService = Depends(get_stock_service),
):
    try:
        stock = await service.inbound(
            InboundStockDTO(
                product_id=body.product_id,
                warehouse_id=body.warehouse_id,
                qty=body.qty,
            )
        )
    except StockNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return StockResponse(
        id=stock.id,
        product_id=stock.product_id,
        warehouse_id=stock.warehouse_id,
        available_qty=stock.available_qty,
        reserved_qty=stock.reserved_qty,
    )


@router.get("/stocks", response_model=list[StockResponse])
async def get_stocks(
    sku: str | None = Query(None),
    warehouse_id: UUID | None = Query(None),
    service: StockService = Depends(get_stock_service),
):
    stocks = await service.get_stocks(sku=sku, warehouse_id=warehouse_id)
    return [
        StockResponse(
            id=s.id,
            product_id=s.product_id,
            warehouse_id=s.warehouse_id,
            available_qty=s.available_qty,
            reserved_qty=s.reserved_qty,
        )
        for s in stocks
    ]
