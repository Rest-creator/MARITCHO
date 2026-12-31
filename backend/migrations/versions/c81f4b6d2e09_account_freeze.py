"""freeze accounts, with a record of who did it and why

Revision ID: c81f4b6d2e09
Revises: a3c5e7f90b12
Create Date: 2026-12-31 14:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c81f4b6d2e09"
down_revision: str | Sequence[str] | None = "a3c5e7f90b12"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("persons", sa.Column("frozen_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "account_actions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "person_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("persons.id"),
            nullable=False,
        ),
        sa.Column(
            "actor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("persons.id"),
            nullable=False,
        ),
        sa.Column("action", sa.String(length=20), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_account_actions_person_id", "account_actions", ["person_id"])


def downgrade() -> None:
    op.drop_index("ix_account_actions_person_id", table_name="account_actions")
    op.drop_table("account_actions")
    op.drop_column("persons", "frozen_at")
