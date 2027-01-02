"""remember every crew booking, and work staff closed

Revision ID: f1c7d3a85e40
Revises: d4b6e1f09a52
Create Date: 2027-01-02 12:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f1c7d3a85e40"
down_revision: str | Sequence[str] | None = "d4b6e1f09a52"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UUID = postgresql.UUID(as_uuid=True)
TIME = sa.DateTime(timezone=True)
OPEN_REPORT = "uq_person_reports_open_crew_order"


def upgrade() -> None:
    op.create_table(
        "crew_bookings",
        sa.Column("id", UUID, primary_key=True),
        sa.Column("crew_order_id", UUID, sa.ForeignKey("crew_orders.id"), nullable=False),
        sa.Column("crew_id", UUID, sa.ForeignKey("crews.id"), nullable=False),
        sa.Column("lead_id", UUID, sa.ForeignKey("persons.id"), nullable=False),
        sa.Column("booked_at", TIME, nullable=False),
        sa.Column("declined_at", TIME, nullable=True),
    )
    op.create_index("ix_crew_bookings_crew_order_id", "crew_bookings", ["crew_order_id"])
    # Crews booked before this. When is not known exactly; the last change is close.
    op.execute("""
        INSERT INTO crew_bookings (id, crew_order_id, crew_id, lead_id, booked_at)
        SELECT gen_random_uuid(), o.id, c.id, c.lead_id,
               COALESCE(o.updated_at, o.created_at, now())
        FROM crew_orders o JOIN crews c ON c.id = o.crew_id
    """)

    # One open report per person reported, so a second leader can be reported too.
    op.drop_index(OPEN_REPORT, table_name="person_reports")
    op.create_index(
        OPEN_REPORT,
        "person_reports",
        ["reporter_id", "crew_order_id", "subject_id"],
        unique=True,
        postgresql_where=sa.text("closed_at IS NULL"),
    )

    for table in ("jobs", "crew_orders"):
        op.add_column(table, sa.Column("closed_by_id", UUID, nullable=True))
        op.create_foreign_key(
            f"{table}_closed_by_id_fkey", table, "persons", ["closed_by_id"], ["id"]
        )
        op.add_column(table, sa.Column("closed_at", TIME, nullable=True))
        op.add_column(table, sa.Column("staff_note", sa.String(500), nullable=True))


def downgrade() -> None:
    for table in ("crew_orders", "jobs"):
        op.drop_column(table, "staff_note")
        op.drop_column(table, "closed_at")
        op.drop_constraint(f"{table}_closed_by_id_fkey", table, type_="foreignkey")
        op.drop_column(table, "closed_by_id")
    op.drop_index(OPEN_REPORT, table_name="person_reports")
    # The older rule allows one open report per order: keep the newest open.
    op.execute("""
        UPDATE person_reports r SET closed_at = now()
        WHERE r.closed_at IS NULL AND r.crew_order_id IS NOT NULL AND EXISTS (
            SELECT 1 FROM person_reports n
            WHERE n.closed_at IS NULL AND n.reporter_id = r.reporter_id
              AND n.crew_order_id = r.crew_order_id
              AND (n.created_at, n.id) > (r.created_at, r.id))
    """)
    op.create_index(
        OPEN_REPORT,
        "person_reports",
        ["reporter_id", "crew_order_id"],
        unique=True,
        postgresql_where=sa.text("closed_at IS NULL"),
    )
    op.drop_table("crew_bookings")
