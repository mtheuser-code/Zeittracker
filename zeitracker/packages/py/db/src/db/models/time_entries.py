from datetime import date, datetime

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel


class TimeEntry(SQLModel, table=True):
    """One started-and-stopped work block on one calendar day."""

    __tablename__ = "time_entries"

    id: int | None = Field(default=None, primary_key=True)
    entry_date: date = Field(index=True)
    started_at: datetime = Field(sa_type=DateTime(timezone=True))
    ended_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
