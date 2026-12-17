"""Create the time_entries table

Revision ID: c4d81a97e2b5
Revises:
Create Date: 2025-12-18

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c4d81a97e2b5"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "time_entries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_time_entries_entry_date"), "time_entries", ["entry_date"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_time_entries_entry_date"), table_name="time_entries")
    op.drop_table("time_entries")
