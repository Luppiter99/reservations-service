"""FastAPI middleware: request_id, логирование запросов, метрики latency."""

import time
import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from src.adapters.observability.metrics import HTTP_REQUESTS_TOTAL, HTTP_REQUEST_DURATION

logger = structlog.get_logger()


def _get_route_template(request: Request) -> str:
    """Получить шаблон роута (например /reservations/{reservation_id}/confirm)
    вместо реального пути с UUID. Без этого Prometheus умрёт от unbounded cardinality."""
    route = request.scope.get("route")
    if route and hasattr(route, "path"):
        return route.path
    return request.url.path


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        start = time.perf_counter()
        method = request.method
        path = request.url.path  # реальный путь — для логов

        logger.info("request_started", method=method, path=path)

        try:
            response = await call_next(request)
        except Exception:
            duration = time.perf_counter() - start
            route_template = _get_route_template(request)
            HTTP_REQUESTS_TOTAL.labels(method=method, endpoint=route_template, status_code=500).inc()
            HTTP_REQUEST_DURATION.labels(method=method, endpoint=route_template).observe(duration)
            logger.exception("request_failed", method=method, path=path)
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error"},
                headers={"X-Request-ID": request_id},
            )

        duration = time.perf_counter() - start
        status = response.status_code

        # Для метрик — шаблон роута, НЕ реальный путь с UUID
        route_template = _get_route_template(request)
        HTTP_REQUESTS_TOTAL.labels(method=method, endpoint=route_template, status_code=status).inc()
        HTTP_REQUEST_DURATION.labels(method=method, endpoint=route_template).observe(duration)

        logger.info(
            "request_finished",
            method=method,
            path=path,
            status_code=status,
            duration_ms=round(duration * 1000, 2),
        )

        response.headers["X-Request-ID"] = request_id
        return response
