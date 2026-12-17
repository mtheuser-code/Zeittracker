"""The timesheet: one row per calendar day, built from the stored work blocks.

Everything here is timezone-aware: moments are stored in UTC and days follow
``LOCAL_TZ``, so a block that runs past midnight lands on the day it started,
the way a work day is understood.
"""

from collections.abc import Iterable, Sequence
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from db.models.time_entries import TimeEntry
from pydantic import BaseModel

LOCAL_TZ = ZoneInfo("Europe/Berlin")
UTC = ZoneInfo("UTC")


class BlockOut(BaseModel):
    id: int
    entry_date: date
    started_at: datetime
    ended_at: datetime | None = None
    duration_seconds: int = 0


class DayOut(BaseModel):
    day: date
    blocks: list[BlockOut]
    total_seconds: int


class TimesheetOut(BaseModel):
    today: date
    open_entry_id: int | None
    days: list[DayOut]
    week_total_seconds: int
    month_total_seconds: int


class EntryRefusedError(ValueError):
    pass


def local_day(moment: datetime) -> date:
    return moment.astimezone(LOCAL_TZ).date()


def now_utc() -> datetime:
    return datetime.now(tz=UTC)


def entry_duration_seconds(entry: TimeEntry) -> int:
    if entry.ended_at is None:
        return 0
    seconds = (entry.ended_at - entry.started_at).total_seconds()
    return max(0, int(seconds))


def to_block_out(entry: TimeEntry) -> BlockOut:
    return BlockOut(
        id=entry.id or 0,
        entry_date=entry.entry_date,
        started_at=entry.started_at,
        ended_at=entry.ended_at,
        duration_seconds=entry_duration_seconds(entry),
    )


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def build_day(day: date, entries: Sequence[TimeEntry]) -> DayOut:
    blocks = sorted(
        (to_block_out(entry) for entry in entries), key=lambda block: block.started_at
    )
    return DayOut(
        day=day,
        blocks=blocks,
        total_seconds=sum(block.duration_seconds for block in blocks),
    )


def build_timesheet(entries: Iterable[TimeEntry], today: date) -> TimesheetOut:
    by_day: dict[date, list[TimeEntry]] = {}
    for entry in entries:
        by_day.setdefault(entry.entry_date, []).append(entry)

    open_entries = [
        entry
        for entries in by_day.values()
        for entry in entries
        if entry.ended_at is None
    ]
    open_entry_id = open_entries[0].id if open_entries else None

    days_in_use = set(by_day) | {today}
    first, last = min(days_in_use), max(days_in_use)
    days = [
        build_day(first + timedelta(offset), by_day.get(first + timedelta(offset), []))
        for offset in range((last - first).days + 1)
    ]

    current_week_start = week_start(today)
    week_total = sum(
        day.total_seconds for day in days if current_week_start <= day.day <= today
    )
    month_total = sum(
        day.total_seconds
        for day in days
        if day.day.year == today.year and day.day.month == today.month
    )

    return TimesheetOut(
        today=today,
        open_entry_id=open_entry_id,
        days=days,
        week_total_seconds=week_total,
        month_total_seconds=month_total,
    )


def check_block(started_at: datetime, ended_at: datetime | None) -> None:
    if ended_at is not None and ended_at <= started_at:
        raise EntryRefusedError("Das Ende muss nach dem Start liegen")
