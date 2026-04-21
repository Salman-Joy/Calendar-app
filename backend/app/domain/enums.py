from enum import StrEnum


class AvailabilityExceptionType(StrEnum):
    blackout = "blackout"
    override = "override"


class BookingStatus(StrEnum):
    confirmed = "confirmed"
    canceled = "canceled"


class RecurrenceFrequency(StrEnum):
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"


class RecurrenceExceptionAction(StrEnum):
    canceled = "canceled"
    modified = "modified"
