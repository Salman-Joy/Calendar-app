from app.api.routes.api_keys import router as api_keys_router
from app.api.routes.availability import router as availability_router
from app.api.routes.bookings import router as bookings_router
from app.api.routes.calendars import router as calendars_router
from app.api.routes.health import router as health_router
from app.api.routes.series import router as series_router

__all__ = [
    "api_keys_router",
    "availability_router",
    "bookings_router",
    "calendars_router",
    "health_router",
    "series_router",
]
