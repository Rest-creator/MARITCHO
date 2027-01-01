"""a worker joins a crew only after accepting

Revision ID: b7d3f1a86c20
Revises: e5a92d7c4b18
Create Date: 2027-01-01 14:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7d3f1a86c20"
down_revision: str | Sequence[str] | None = "e5a92d7c4b18"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Rows from before this were added without asking the worker, so they stay
    # NULL: invitations the worker still has to answer.
    op.add_column(
        "crew_members", sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("crew_members", "accepted_at")
