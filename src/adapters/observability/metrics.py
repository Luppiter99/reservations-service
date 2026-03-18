"""Prometheus-метрики."""

from prometheus_client import Counter, Histogram

# HTTP
HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status_code"],
)

HTTP_REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["method", "endpoint"],
)

# Business
RESERVATIONS_CREATED = Counter(
    "reservations_created_total",
    "Total reservations created",
)

RESERVATIONS_CONFIRMED = Counter(
    "reservations_confirmed_total",
    "Total reservations confirmed",
)

RESERVATIONS_CANCELLED = Counter(
    "reservations_cancelled_total",
    "Total reservations cancelled",
)

RESERVATION_CONFLICTS = Counter(
    "reservation_conflicts_total",
    "Concurrent reservation conflicts (insufficient stock)",
)

RESERVATIONS_FAILED = Counter(
    "reservations_failed_total",
    "Total failed reservation attempts (any reason)",
)
