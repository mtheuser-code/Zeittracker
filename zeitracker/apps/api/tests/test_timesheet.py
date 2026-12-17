from datetime import UTC, date, datetime, timedelta

import pytest
from api.timesheet import (
    LOCAL_TZ,
    EntryRefusedError,
    build_timesheet,
    check_block,
    local_day,
)
from db.models.time_entries import TimeEntry


def entry(entry_id: int, day: date, start: datetime, end: datetime | None) -> TimeEntry:
    return TimeEntry(id=entry_id, entry_date=day, started_at=start, ended_at=end)


def utc_at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime(
        day.year, day.month, day.day, hour, minute, tzinfo=LOCAL_TZ
    ).astimezone(UTC)


def test_every_calendar_day_between_first_entry_and_today_is_listed() -> None:
    monday = date(2025, 12, 15)
    friday = date(2025, 12, 19)
    sheet = build_timesheet(
        [
            entry(1, monday, utc_at(monday, 9), utc_at(monday, 17)),
            entry(2, friday, utc_at(friday, 9), utc_at(friday, 12)),
        ],
        today=friday,
    )
    assert [day.day for day in sheet.days] == [
        date(2025, 12, 15),
        date(2025, 12, 16),
        date(2025, 12, 17),
        date(2025, 12, 18),
        date(2025, 12, 19),
    ]
    assert [day.total_seconds for day in sheet.days] == [8 * 3600, 0, 0, 0, 3 * 3600]


def test_a_day_without_entries_is_zero_and_blocks_are_sorted() -> None:
    day = date(2025, 12, 18)
    sheet = build_timesheet(
        [
            entry(1, day, utc_at(day, 14), utc_at(day, 15)),
            entry(2, day, utc_at(day, 8), utc_at(day, 12)),
        ],
        today=day,
    )
    assert [block.id for block in sheet.days[0].blocks] == [2, 1]
    assert sheet.days[0].total_seconds == 5 * 3600


def test_a_block_is_counted_on_the_day_it_started_in_berlin() -> None:
    moment = datetime(2025, 12, 18, 23, 30, tzinfo=LOCAL_TZ).astimezone(UTC)
    assert local_day(moment) == date(2025, 12, 18)


def test_week_and_month_totals_only_count_the_current_period() -> None:
    in_week_and_month = date(2025, 12, 17)
    earlier_in_month = date(2025, 12, 3)
    previous_month = date(2025, 11, 28)
    sheet = build_timesheet(
        [
            entry(
                1,
                in_week_and_month,
                utc_at(in_week_and_month, 8),
                utc_at(in_week_and_month, 16),
            ),
            entry(
                2,
                earlier_in_month,
                utc_at(earlier_in_month, 8),
                utc_at(earlier_in_month, 16),
            ),
            entry(
                3, previous_month, utc_at(previous_month, 8), utc_at(previous_month, 16)
            ),
        ],
        today=date(2025, 12, 19),
    )
    assert sheet.week_total_seconds == 8 * 3600
    assert sheet.month_total_seconds == 16 * 3600


def test_an_open_block_is_reported_and_counts_zero() -> None:
    day = date(2025, 12, 18)
    sheet = build_timesheet([entry(7, day, utc_at(day, 9), None)], today=day)
    assert sheet.open_entry_id == 7
    assert sheet.days[0].blocks[0].duration_seconds == 0
    assert sheet.days[0].total_seconds == 0


def test_an_open_block_on_an_edited_past_day_is_still_found() -> None:
    past = date(2025, 12, 10)
    sheet = build_timesheet(
        [entry(7, past, utc_at(past, 9), None)], today=date(2025, 12, 18)
    )
    assert sheet.open_entry_id == 7


def test_an_empty_sheet_shows_only_today_with_zero() -> None:
    today = date(2025, 12, 18)
    sheet = build_timesheet([], today=today)
    assert sheet.open_entry_id is None
    assert [day.day for day in sheet.days] == [today]
    assert sheet.days[0].total_seconds == 0


def test_check_block_rejects_an_end_before_the_start() -> None:
    start = utc_at(date(2025, 12, 18), 10)
    with pytest.raises(EntryRefusedError):
        check_block(start, start - timedelta(minutes=1))
    with pytest.raises(EntryRefusedError):
        check_block(start, start)
    check_block(start, start + timedelta(hours=1))
    check_block(start, None)
