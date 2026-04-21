# SLO Dashboard Baseline

## SLOs

- API availability: 99.9% monthly (`/health/ready` uptime).
- Booking create p95 latency: < 300ms.
- Availability search p95 latency: < 500ms.
- Conflict rejection correctness: 100% overlap attempts return `409`.

## Key Metrics

- `http_server_duration_ms{route,status}`
- `booking_create_total{result}`
- `availability_search_seconds`
- Database connection pool saturation.
- 5xx rate by endpoint.

## Alerts

- p95 booking latency > 600ms for 10m.
- 5xx rate > 2% for 5m.
- readiness failing for 3 consecutive checks.
