from datetime import date, datetime, time
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class AvailabilityRuleInput(BaseModel):
    weekday: int = Field(ge=0, le=6)
    start_local_time: time
    end_local_time: time
    timezone: str = Field(max_length=80)
    effective_start: date
    effective_end: date | None = None

    @model_validator(mode="after")
    def validate_window(self) -> "AvailabilityRuleInput":
        if self.end_local_time <= self.start_local_time:
            raise ValueError("end_local_time must be after start_local_time")
        if self.effective_end and self.effective_end < self.effective_start:
            raise ValueError("effective_end must be greater than effective_start")
        return self


class AvailabilityRulesUpsertRequest(BaseModel):
    rules: list[AvailabilityRuleInput]


class AvailabilityExceptionInput(BaseModel):
    start_at: datetime
    end_at: datetime
    timezone: str = Field(max_length=80)
    exception_type: Literal["blackout", "override"] = "blackout"
    reason: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def validate_window(self) -> "AvailabilityExceptionInput":
        if self.end_at <= self.start_at:
            raise ValueError("end_at must be after start_at")
        return self


class AvailabilityExceptionsUpsertRequest(BaseModel):
    exceptions: list[AvailabilityExceptionInput]


class AvailabilitySearchResponseSlot(BaseModel):
    start_at: datetime
    end_at: datetime
    timezone: str


class AvailabilitySearchResponse(BaseModel):
    calendar_id: UUID
    slots: list[AvailabilitySearchResponseSlot]
