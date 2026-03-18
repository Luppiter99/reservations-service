"""POST /warehouses — создание склада."""

from fastapi import APIRouter, Depends

from src.adapters.api.schemas import CreateWarehouseRequest, WarehouseResponse
from src.adapters.api.dependencies import get_warehouse_service
from src.application.warehouse_service import WarehouseService
from src.application.dto import CreateWarehouseDTO

router = APIRouter(tags=["warehouses"])


@router.post("/warehouses", response_model=WarehouseResponse, status_code=201)
async def create_warehouse(
    body: CreateWarehouseRequest,
    service: WarehouseService = Depends(get_warehouse_service),
):
    warehouse = await service.create_warehouse(
        CreateWarehouseDTO(name=body.name)
    )
    return WarehouseResponse(id=warehouse.id, name=warehouse.name)
