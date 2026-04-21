from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class GuestInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=5, max_length=255)


class RecurrenceInput(BaseModel):
    frequency: Literal["daily", "weekly", "monthly"]
    interval: int = Field(default=1, ge=1, le=52)
    byweekday: list[int] = Field(default_factory=list)
    count: int | None = Field(default=None, ge=1, le=1000)
    until: datetime | None = None


class BookingCreateRequest(BaseModel):
    calendar_id: UUID
    title: str = Field(min_length=1, max_length=200)
    start_at: datetime
    end_at: datetime
    timezone: str = Field(max_length=80)
    is_all_day: bool = False
    guest: GuestInput
    policy_version: str = Field(min_length=1, max_length=40)
    metadata: dict = Field(default_factory=dict)
    recurrence: RecurrenceInput | None = None

    @model_validator(mode="after")
    def validate_window(self) -> "BookingCreateRequest":
        if self.end_at <= self.start_at:
            raise ValueError("end_at must be after start_at")
        return self


class BookingUpdateRequest(BaseModel):
    version: int = Field(ge=1)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    start_at: datetime | None = None
    end_at: datetime | None = None
    timezone: str | None = Field(default=None, max_length=80)
    metadata: dict | None = None

    @model_validator(mode="after")
    def validate_window(self) -> "BookingUpdateRequest":
        if self.start_at and self.end_at and self.end_at <= self.start_at:
            raise ValueError("end_at must be after start_at")
        return self


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    calendar_id: UUID
    series_id: UUID | None
    occurrence_start_at: datetime | None
    title: str
    timezone: str
    is_all_day: bool
    start_at: datetime
    end_at: datetime
    status: str
    guest_name: str
    guest_email: str
    policy_version: str
    metadata_json: dict
    version: int
    created_at: datetime
    updated_at: datetime


class BookingListResponse(BaseModel):
    items: list[BookingResponse]


class BookingActionResponse(BaseModel):
    booking: BookingResponse
