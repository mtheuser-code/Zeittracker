from datetime import date, datetime
from typing import Annotated

from db.models.time_entries import TimeEntry
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import get_session
from api.timesheet import (
    EntryRefusedError,
    TimesheetOut,
    build_timesheet,
    check_block,
    local_day,
    now_utc,
)

router = APIRouter()

SessionDep = Annotated[AsyncSession, Depends(get_session)]


class EntryUpdate(BaseModel):
    entry_date: date | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None


async def _load_timesheet(session: AsyncSession) -> TimesheetOut:
    result = await session.execute(
        select(TimeEntry).order_by(TimeEntry.entry_date, TimeEntry.started_at)
    )
    entries = list(result.scalars())
    return build_timesheet(entries, today=local_day(now_utc()))


async def _entry_or_404(session: AsyncSession, entry_id: int) -> TimeEntry:
    entry = await session.get(TimeEntry, entry_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Zeiteintrag nicht gefunden"
        )
    return entry


@router.get(
    "", operation_id="timesheet", summary="Alle Tage mit Zeitblöcken und Summen"
)
async def read_timesheet(session: SessionDep) -> TimesheetOut:
    return await _load_timesheet(session)


@router.post(
    "/start",
    operation_id="start_time",
    summary="Einen neuen Zeitblock starten",
    responses={409: {"description": "Es läuft bereits ein Zeitblock"}},
)
async def start_time(session: SessionDep) -> TimesheetOut:
    result = await session.execute(
        select(TimeEntry).where(TimeEntry.ended_at.is_(None))
    )
    if result.scalars().first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Es läuft bereits ein Zeitblock",
        )
    moment = now_utc()
    session.add(TimeEntry(entry_date=local_day(moment), started_at=moment))
    await session.commit()
    return await _load_timesheet(session)


@router.post(
    "/entries/{entry_id}/stop",
    operation_id="stop_time",
    summary="Einen laufenden Zeitblock stoppen",
    responses={409: {"description": "Der Zeitblock läuft nicht"}},
)
async def stop_time(entry_id: int, session: SessionDep) -> TimesheetOut:
    entry = await _entry_or_404(session, entry_id)
    if entry.ended_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Der Zeitblock läuft nicht"
        )
    entry.ended_at = now_utc()
    await session.commit()
    return await _load_timesheet(session)


@router.patch(
    "/entries/{entry_id}",
    operation_id="update_time_entry",
    summary="Start, Ende oder Tag eines Zeitblocks korrigieren",
    responses={422: {"description": "Das Ende liegt vor dem Start"}},
)
async def update_time_entry(
    entry_id: int, update: EntryUpdate, session: SessionDep
) -> TimesheetOut:
    entry = await _entry_or_404(session, entry_id)
    started_at = (
        update.started_at if update.started_at is not None else entry.started_at
    )
    ended_at = update.ended_at if update.ended_at is not None else entry.ended_at
    try:
        check_block(started_at, ended_at)
    except EntryRefusedError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)
        ) from error
    if update.entry_date is not None:
        entry.entry_date = update.entry_date
    if update.started_at is not None:
        entry.started_at = update.started_at
    if update.ended_at is not None:
        entry.ended_at = update.ended_at
    await session.commit()
    return await _load_timesheet(session)


@router.delete(
    "/entries/{entry_id}",
    operation_id="delete_time_entry",
    summary="Einen Zeitblock löschen",
    status_code=status.HTTP_200_OK,
)
async def delete_time_entry(entry_id: int, session: SessionDep) -> TimesheetOut:
    entry = await _entry_or_404(session, entry_id)
    await session.delete(entry)
    await session.commit()
    return await _load_timesheet(session)
