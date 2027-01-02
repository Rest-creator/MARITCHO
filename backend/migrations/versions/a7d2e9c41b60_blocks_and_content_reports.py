"""blocking people, and reports about what someone wrote

Revision ID: a7d2e9c41b60
Revises: f1c7d3a85e40
Create Date: 2027-01-02 15:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a7d2e9c41b60"
down_revision: str | Sequence[str] | None = "f1c7d3a85e40"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UUID = postgresql.UUID(as_uuid=True)
REPORTS = "person_reports"
ONE_WORK = "check_person_report_one_work"
OPEN_JOB = "uq_person_reports_open_job"


def _open_job_index(where: str) -> None:
    op.drop_index(OPEN_JOB, table_name=REPORTS)
    op.create_index(
        OPEN_JOB,
        REPORTS,
        ["reporter_id", "job_id"],
        unique=True,
        postgresql_where=sa.text(where),
    )


def upgrade() -> None:
    op.create_table(
        "person_blocks",
        sa.Column(
            "blocker_id", UUID, sa.ForeignKey("persons.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column(
            "blocked_id", UUID, sa.ForeignKey("persons.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("job_id", UUID, sa.ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("blocker_id <> blocked_id", name="check_person_blocks_not_self"),
    )
    op.create_index("ix_person_blocks_blocked_id", "person_blocks", ["blocked_id"])

    op.add_column(
        REPORTS, sa.Column("kind", sa.String(10), nullable=False, server_default="WORK")
    )
    op.drop_constraint(ONE_WORK, REPORTS, type_="check")
    op.create_check_constraint(
        ONE_WORK,
        REPORTS,
        "(kind = 'WORK' AND (job_id IS NULL) <> (crew_order_id IS NULL))"
        " OR (kind = 'CONTENT' AND crew_order_id IS NULL)",
    )
    _open_job_index("closed_at IS NULL AND kind = 'WORK'")
    op.create_index(
        "uq_person_reports_open_content",
        REPORTS,
        ["reporter_id", "subject_id"],
        unique=True,
        postgresql_where=sa.text("closed_at IS NULL AND kind = 'CONTENT'"),
    )


def downgrade() -> None:
    op.drop_index("uq_person_reports_open_content", table_name=REPORTS)
    # The older tables have no place for these, and the older code can't read them.
    op.execute("DELETE FROM person_reports WHERE kind = 'CONTENT'")
    _open_job_index("closed_at IS NULL")
    op.drop_constraint(ONE_WORK, REPORTS, type_="check")
    op.create_check_constraint(
        ONE_WORK, REPORTS, "(job_id IS NULL) <> (crew_order_id IS NULL)"
    )
    op.drop_column(REPORTS, "kind")
    op.drop_table("person_blocks")
