"""report a person, review crew jobs, remember a declined crew

Revision ID: c8e4a2b97d31
Revises: b7d3f1a86c20
Create Date: 2027-01-01 17:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c8e4a2b97d31"
down_revision: str | Sequence[str] | None = "b7d3f1a86c20"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UUID = postgresql.UUID(as_uuid=True)
ONE_WORK = "(job_id IS NULL) <> (crew_order_id IS NULL)"


def upgrade() -> None:
    op.add_column(
        "crew_orders", sa.Column("declined_at", sa.DateTime(timezone=True), nullable=True)
    )

    op.alter_column("reviews", "job_id", existing_type=UUID, nullable=True)
    op.add_column("reviews", sa.Column("crew_order_id", UUID, nullable=True))
    op.create_foreign_key(
        "reviews_crew_order_id_fkey", "reviews", "crew_orders", ["crew_order_id"], ["id"]
    )
    op.create_check_constraint("check_review_one_work", "reviews", ONE_WORK)
    op.create_unique_constraint(
        "uq_reviews_crew_order_direction", "reviews", ["crew_order_id", "direction"]
    )

    op.create_table(
        "person_reports",
        sa.Column("id", UUID, primary_key=True),
        sa.Column("job_id", UUID, sa.ForeignKey("jobs.id"), nullable=True),
        sa.Column("crew_order_id", UUID, sa.ForeignKey("crew_orders.id"), nullable=True),
        sa.Column("reporter_id", UUID, sa.ForeignKey("persons.id"), nullable=False),
        sa.Column("subject_id", UUID, sa.ForeignKey("persons.id"), nullable=False),
        sa.Column("reason", sa.String(20), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "closed_by", UUID, sa.ForeignKey("persons.id", ondelete="SET NULL"), nullable=True
        ),
        sa.Column("outcome", sa.String(20), nullable=True),
        sa.Column("staff_note", sa.String(500), nullable=True),
        sa.CheckConstraint(ONE_WORK, name="check_person_report_one_work"),
    )
    op.create_index("ix_person_reports_subject_id", "person_reports", ["subject_id"])
    for work in ("job", "crew_order"):
        op.create_index(
            f"uq_person_reports_open_{work}",
            "person_reports",
            ["reporter_id", f"{work}_id"],
            unique=True,
            postgresql_where=sa.text("closed_at IS NULL"),
        )


def downgrade() -> None:
    op.drop_table("person_reports")
    op.drop_constraint("uq_reviews_crew_order_direction", "reviews", type_="unique")
    op.drop_constraint("check_review_one_work", "reviews", type_="check")
    # The older table can only hold reviews of ordinary jobs.
    op.execute("DELETE FROM reviews WHERE job_id IS NULL")
    op.drop_column("reviews", "crew_order_id")
    op.alter_column("reviews", "job_id", existing_type=UUID, nullable=False)
    op.drop_column("crew_orders", "declined_at")
