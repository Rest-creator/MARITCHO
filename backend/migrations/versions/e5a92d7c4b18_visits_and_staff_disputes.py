"""record the days people use Maritcho, and disputes closed by staff

Revision ID: e5a92d7c4b18
Revises: c81f4b6d2e09
Create Date: 2026-12-31 18:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e5a92d7c4b18"
down_revision: str | Sequence[str] | None = "c81f4b6d2e09"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "activity_days",
        sa.Column(
            "person_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("persons.id"),
            primary_key=True,
        ),
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("logins", sa.Integer(), nullable=False),
    )
    op.create_index("ix_activity_days_day", "activity_days", ["day"])
    op.add_column(
        "disputes",
        sa.Column("closed_by_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "disputes_closed_by_id_fkey", "disputes", "persons", ["closed_by_id"], ["id"]
    )
    op.add_column("disputes", sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("disputes", sa.Column("staff_note", sa.String(length=500), nullable=True))


def downgrade() -> None:
    op.drop_column("disputes", "staff_note")
    op.drop_column("disputes", "closed_at")
    op.drop_constraint("disputes_closed_by_id_fkey", "disputes", type_="foreignkey")
    op.drop_column("disputes", "closed_by_id")
    op.drop_index("ix_activity_days_day", table_name="activity_days")
    op.drop_table("activity_days")
