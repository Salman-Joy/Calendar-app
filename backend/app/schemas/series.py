from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class SeriesPatchRequest(BaseModel):
    scope: Literal["single", "future", "all"]
    occurrence_start_at: datetime | None = None
    action: Literal["cancel", "reschedule", "update_title"]
    start_shift_minutes: int | None = Field(default=None, ge=-1440, le=1440)
    end_shift_minutes: int | None = Field(default=None, ge=-1440, le=1440)
    title: str | None = Field(default=None, min_length=1, max_length=200)


class SeriesPatchResponse(BaseModel):
    series_id: UUID
    affected_booking_ids: list[UUID]
