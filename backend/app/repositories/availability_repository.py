from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.domain.models import AvailabilityException, AvailabilityRule


class AvailabilityRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def replace_rules(self, calendar_id: UUID, rules: list[AvailabilityRule]) -> list[AvailabilityRule]:
        self.db.execute(delete(AvailabilityRule).where(AvailabilityRule.calendar_id == calendar_id))
        for rule in rules:
            self.db.add(rule)
        self.db.flush()
        return rules

    def replace_exceptions(
        self,
        calendar_id: UUID,
        exceptions: list[AvailabilityException],
    ) -> list[AvailabilityException]:
        self.db.execute(delete(AvailabilityException).where(AvailabilityException.calendar_id == calendar_id))
        for item in exceptions:
            self.db.add(item)
        self.db.flush()
        return exceptions

    def list_rules(self, calendar_id: UUID) -> list[AvailabilityRule]:
        stmt = select(AvailabilityRule).where(AvailabilityRule.calendar_id == calendar_id)
        return list(self.db.scalars(stmt))

    def list_exceptions(
        self,
        calendar_id: UUID,
        range_start: datetime,
        range_end: datetime,
    ) -> list[AvailabilityException]:
        stmt = select(AvailabilityException).where(
            AvailabilityException.calendar_id == calendar_id,
            AvailabilityException.end_at > range_start,
            AvailabilityException.start_at < range_end,
        )
        return list(self.db.scalars(stmt))
