"""delete your own account

Revision ID: a6e2c94b7d13
Revises: f1c7d3a85e40
Create Date: 2027-01-02 14:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a6e2c94b7d13"
down_revision: str | Sequence[str] | None = "f1c7d3a85e40"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("persons", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("person_reports", sa.Column("subject_name", sa.String(100), nullable=True))
    op.add_column("person_reports", sa.Column("subject_phone", sa.String(20), nullable=True))


def downgrade() -> None:
    op.drop_column("person_reports", "subject_phone")
    op.drop_column("person_reports", "subject_name")
    op.drop_column("persons", "deleted_at")
