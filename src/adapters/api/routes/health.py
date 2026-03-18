"""GET /health — healthcheck. GET /metrics — Prometheus."""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, PlainTextResponse
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from src.adapters.api.dependencies import get_session_factory

router = APIRouter(tags=["ops"])


@router.get("/health")
async def healthcheck(
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
):
    try:
        async with session_factory() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception:
        return JSONResponse(
            status_code=503,
            content={"status": "unavailable"},
        )


@router.get("/metrics", response_class=PlainTextResponse)
async def metrics():
    return PlainTextResponse(
        content=generate_latest().decode("utf-8"),
        media_type=CONTENT_TYPE_LATEST,
    )
