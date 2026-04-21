from uuid import UUID

from sqlalchemy.orm import Session

from app.domain.models import RecurrenceException, RecurrenceSeries


class SeriesRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, series: RecurrenceSeries) -> RecurrenceSeries:
        self.db.add(series)
        self.db.flush()
        return series

    def get(self, series_id: UUID) -> RecurrenceSeries | None:
        return self.db.get(RecurrenceSeries, series_id)

    def add_exception(self, exception: RecurrenceException) -> RecurrenceException:
        self.db.add(exception)
        self.db.flush()
        return exception
