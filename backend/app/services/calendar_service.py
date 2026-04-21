from uuid import UUID

from app.core.errors import APIError
from app.repositories.calendar_repository import CalendarRepository


class CalendarService:
    def __init__(self, repo: CalendarRepository) -> None:
        self.repo = repo

    def create(self, *, name: str, description: str | None, timezone: str) -> object:
        return self.repo.create(name=name, description=description, timezone=timezone)

    def list(self) -> list[object]:
        return self.repo.list()

    def update(
        self,
        calendar_id: UUID,
        *,
        name: str | None,
        description: str | None,
        timezone: str | None,
        is_active: bool | None,
    ) -> object:
        calendar = self.repo.get(calendar_id)
        if not calendar:
            raise APIError(404, "calendar_not_found", "Calendar not found")

        if name is not None:
            calendar.name = name
        if description is not None:
            calendar.description = description
        if timezone is not None:
            calendar.timezone = timezone
        if is_active is not None:
            calendar.is_active = is_active

        return calendar

    def get_or_404(self, calendar_id: UUID) -> object:
        calendar = self.repo.get(calendar_id)
        if not calendar:
            raise APIError(404, "calendar_not_found", "Calendar not found")
        return calendar
