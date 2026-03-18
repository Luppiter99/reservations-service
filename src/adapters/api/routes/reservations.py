"""Роуты резервов — ядро API."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from src.adapters.api.schemas import CreateReservationRequest, ReservationResponse
from src.adapters.api.dependencies import get_reservation_service
from src.adapters.observability.metrics import (
    RESERVATIONS_CREATED,
    RESERVATIONS_CONFIRMED,
    RESERVATIONS_CANCELLED,
    RESERVATION_CONFLICTS,
    RESERVATIONS_FAILED,
)
from src.application.reservation_service import ReservationService
from src.application.dto import CreateReservationDTO
from src.domain.entities import Reservation
from src.domain.exceptions import (
    InsufficientStockError,
    InvalidStateTransitionError,
    ReservationNotFoundError,
    StockNotFoundError,
)

router = APIRouter(tags=["reservations"])


def _to_response(r: Reservation) -> ReservationResponse:
    return ReservationResponse(
        id=r.id,
        product_id=r.product_id,
        warehouse_id=r.warehouse_id,
        qty=r.qty,
        status=r.status,
        created_at=r.created_at,
        updated_at=r.updated_at,
    )


@router.post("/reservations", response_model=ReservationResponse, status_code=201)
async def create_reservation(
    body: CreateReservationRequest,
    service: ReservationService = Depends(get_reservation_service),
):
    try:
        reservation = await service.create_reservation(
            CreateReservationDTO(
                product_id=body.product_id,
                warehouse_id=body.warehouse_id,
                qty=body.qty,
            )
        )
    except StockNotFoundError as e:
        RESERVATIONS_FAILED.inc()
        raise HTTPException(status_code=404, detail=str(e))
    except InsufficientStockError as e:
        RESERVATIONS_FAILED.inc()
        RESERVATION_CONFLICTS.inc()
        raise HTTPException(
            status_code=409,
            detail=f"Недостаточно товара: доступно {e.available}, запрошено {e.requested}",
        )

    RESERVATIONS_CREATED.inc()
    return _to_response(reservation)


@router.post(
    "/reservations/{reservation_id}/confirm",
    response_model=ReservationResponse,
)
async def confirm_reservation(
    reservation_id: UUID,
    service: ReservationService = Depends(get_reservation_service),
):
    try:
        reservation, changed = await service.confirm_reservation(reservation_id)
    except ReservationNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidStateTransitionError as e:
        raise HTTPException(status_code=409, detail=str(e))

    if changed:
        RESERVATIONS_CONFIRMED.inc()
    return _to_response(reservation)


@router.post(
    "/reservations/{reservation_id}/cancel",
    response_model=ReservationResponse,
)
async def cancel_reservation(
    reservation_id: UUID,
    service: ReservationService = Depends(get_reservation_service),
):
    try:
        reservation, changed = await service.cancel_reservation(reservation_id)
    except ReservationNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidStateTransitionError as e:
        raise HTTPException(status_code=409, detail=str(e))

    if changed:
        RESERVATIONS_CANCELLED.inc()
    return _to_response(reservation)


@router.get(
    "/reservations/{reservation_id}",
    response_model=ReservationResponse,
)
async def get_reservation(
    reservation_id: UUID,
    service: ReservationService = Depends(get_reservation_service),
):
    try:
        reservation = await service.get_reservation(reservation_id)
    except ReservationNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return _to_response(reservation)
