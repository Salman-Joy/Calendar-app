from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

booking_create_total = Counter(
    "booking_create_total",
    "Total booking create attempts",
    ["result"],
)

availability_search_seconds = Histogram(
    "availability_search_seconds",
    "Availability search latency",
)


def render_metrics() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
