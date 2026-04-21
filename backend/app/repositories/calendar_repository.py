from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.models import Calendar


class CalendarRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, *, name: str, description: str | None, timezone: str) -> Calendar:
        calendar = Calendar(name=name, description=description, timezone=timezone)
        self.db.add(calendar)
        self.db.flush()
        return calendar

    def list(self) -> list[Calendar]:
        stmt = select(Calendar).order_by(Calendar.created_at.desc())
        return list(self.db.scalars(stmt))

    def get(self, calendar_id: UUID) -> Calendar | None:
        return self.db.get(Calendar, calendar_id)
