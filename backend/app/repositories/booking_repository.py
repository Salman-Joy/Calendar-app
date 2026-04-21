from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.domain.models import Booking


class BookingRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, booking: Booking) -> Booking:
        self.db.add(booking)
        self.db.flush()
        return booking

    def get(self, booking_id: UUID) -> Booking | None:
        return self.db.get(Booking, booking_id)

    def list_in_range(self, calendar_id: UUID, start_at: datetime, end_at: datetime) -> list[Booking]:
        stmt = (
            select(Booking)
            .where(
                Booking.calendar_id == calendar_id,
                Booking.status == "confirmed",
                Booking.end_at > start_at,
                Booking.start_at < end_at,
            )
            .order_by(Booking.start_at)
        )
        return list(self.db.scalars(stmt))

    def list_series(self, series_id: UUID) -> list[Booking]:
        stmt = select(Booking).where(Booking.series_id == series_id).order_by(Booking.start_at)
        return list(self.db.scalars(stmt))

    def lock_calendar(self, calendar_id: UUID) -> None:
        lock_id = int(calendar_id.int % (2**31 - 1))
        self.db.execute(select(func.pg_advisory_xact_lock(lock_id)))
