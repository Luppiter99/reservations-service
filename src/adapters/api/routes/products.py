"""POST /products — создание товара."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError

from src.adapters.api.schemas import CreateProductRequest, ProductResponse
from src.adapters.api.dependencies import get_product_service
from src.application.product_service import ProductService
from src.application.dto import CreateProductDTO

router = APIRouter(tags=["products"])


@router.post("/products", response_model=ProductResponse, status_code=201)
async def create_product(
    body: CreateProductRequest,
    service: ProductService = Depends(get_product_service),
):
    try:
        product = await service.create_product(
            CreateProductDTO(sku=body.sku, name=body.name)
        )
    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail=f"Товар с SKU '{body.sku}' уже существует",
        )
    return ProductResponse(id=product.id, sku=product.sku, name=product.name)
