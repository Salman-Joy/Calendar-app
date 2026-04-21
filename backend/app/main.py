import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from app.api.routes import (
    api_keys_router,
    availability_router,
    bookings_router,
    calendars_router,
    health_router,
    series_router,
)
from app.core.config import get_settings
from app.core.errors import install_error_handlers
from app.core.logging import configure_logging
from app.observability.metrics import render_metrics
from app.observability.tracing import install_tracing

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name, version="0.1.0", openapi_url=f"{settings.api_v1_prefix}/openapi.json")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

install_error_handlers(app)
install_tracing(app)

app.include_router(health_router)
app.include_router(api_keys_router, prefix=settings.api_v1_prefix)
app.include_router(calendars_router, prefix=settings.api_v1_prefix)
app.include_router(availability_router, prefix=settings.api_v1_prefix)
app.include_router(bookings_router, prefix=settings.api_v1_prefix)
app.include_router(series_router, prefix=settings.api_v1_prefix)


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    content, content_type = render_metrics()
    return Response(content=content, media_type=content_type)


@app.on_event("startup")
def startup_log() -> None:
    logger.info("Application startup completed")
