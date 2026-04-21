from collections.abc import Iterable
from datetime import datetime

Interval = tuple[datetime, datetime]


def merge_intervals(intervals: Iterable[Interval]) -> list[Interval]:
    ordered = sorted(intervals, key=lambda item: item[0])
    if not ordered:
        return []

    merged: list[Interval] = [ordered[0]]
    for start, end in ordered[1:]:
        current_start, current_end = merged[-1]
        if start <= current_end:
            merged[-1] = (current_start, max(current_end, end))
        else:
            merged.append((start, end))
    return merged


def subtract_interval(base: list[Interval], blocked: Interval) -> list[Interval]:
    result: list[Interval] = []
    b_start, b_end = blocked

    for start, end in base:
        if b_end <= start or b_start >= end:
            result.append((start, end))
            continue
        if b_start > start:
            result.append((start, b_start))
        if b_end < end:
            result.append((b_end, end))
    return result


def subtract_many(base: list[Interval], blocked_intervals: Iterable[Interval]) -> list[Interval]:
    slots = base
    for blocked in merge_intervals(blocked_intervals):
        slots = subtract_interval(slots, blocked)
        if not slots:
            break
    return slots
