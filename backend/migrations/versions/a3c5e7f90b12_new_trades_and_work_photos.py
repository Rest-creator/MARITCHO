"""trades for every listed skill, and evidence-of-work photos

Revision ID: a3c5e7f90b12
Revises: f28b6c913d57
Create Date: 2026-12-31 09:00:00.000000

Gives the skills the web app could only show as "soon" a real trade, and adds
the photos of completed work a worker shows clients.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a3c5e7f90b12"
down_revision: str | Sequence[str] | None = "f28b6c913d57"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NEW_TRADES = (
    "FARM_WORK",
    "TRENCHING",
    "HOUSE_HELP",
    "LAUNDRY",
    "DOG_WALKING",
    "MECHANIC",
    "PANEL_BEATING",
    "CAR_WASH",
)


def upgrade() -> None:
    for trade in _NEW_TRADES:
        op.execute(f"ALTER TYPE tradeenum ADD VALUE IF NOT EXISTS '{trade}'")

    op.create_table(
        "worker_work_photos",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "worker_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("persons.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "media_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("media_files.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("media_id", name="uq_worker_work_photos_media_id"),
    )
    op.create_index("ix_worker_work_photos_worker_id", "worker_work_photos", ["worker_id"])


def downgrade() -> None:
    op.drop_index("ix_worker_work_photos_worker_id", table_name="worker_work_photos")
    op.drop_table("worker_work_photos")
    # PostgreSQL cannot remove enum values; the extra trades stay, unused.
