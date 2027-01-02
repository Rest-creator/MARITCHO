"""commission workers owe, and Premium for employers

Revision ID: d4b6e1f09a52
Revises: c8e4a2b97d31
Create Date: 2027-01-01 19:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d4b6e1f09a52"
down_revision: str | Sequence[str] | None = "c8e4a2b97d31"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UUID = postgresql.UUID(as_uuid=True)
MONEY = sa.Numeric(10, 2)
TIME = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.add_column("jobs", sa.Column("required_check", sa.String(20), nullable=True))
    # Work hired before this has no rate, so it is never charged.
    op.add_column("jobs", sa.Column("commission_percent", sa.Numeric(5, 2), nullable=True))
    op.add_column("crew_orders", sa.Column("commission_percent", sa.Numeric(5, 2), nullable=True))

    op.create_table(
        "billing_settings",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("commission_percent", sa.Numeric(5, 2), nullable=False),
        sa.Column("owing_limit", MONEY, nullable=False),
        sa.Column("premium_price", MONEY, nullable=False),
        sa.Column("pay_to_phone", sa.String(20), nullable=True),
        sa.Column("pay_to_name", sa.String(100), nullable=True),
        sa.Column("created_at", TIME, nullable=False),
        sa.Column(
            "created_by", UUID, sa.ForeignKey("persons.id", ondelete="SET NULL"), nullable=True
        ),
    )

    op.create_table(
        "commission_entries",
        sa.Column("id", UUID, primary_key=True),
        sa.Column("worker_id", UUID, sa.ForeignKey("persons.id"), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("amount", MONEY, nullable=False),
        sa.Column("job_id", UUID, sa.ForeignKey("jobs.id"), nullable=True),
        sa.Column("crew_order_id", UUID, sa.ForeignKey("crew_orders.id"), nullable=True),
        sa.Column("price", MONEY, nullable=True),
        sa.Column("percent", sa.Numeric(5, 2), nullable=True),
        sa.Column("note", sa.String(200), nullable=True),
        sa.Column("recorded_by", UUID, sa.ForeignKey("persons.id"), nullable=True),
        sa.Column("created_at", TIME, nullable=False),
        sa.CheckConstraint(
            "(kind IN ('CHARGE', 'CORRECTION') AND amount > 0)"
            " OR (kind IN ('PAYMENT', 'WAIVER') AND amount < 0)",
            name="check_commission_amount_sign",
        ),
        sa.CheckConstraint(
            "(kind = 'CHARGE') = ((job_id IS NULL) <> (crew_order_id IS NULL))",
            name="check_commission_charge_has_work",
        ),
    )
    op.create_index("ix_commission_entries_worker_id", "commission_entries", ["worker_id"])
    op.create_index("uq_commission_entries_job", "commission_entries", ["job_id"], unique=True)
    op.create_index(
        "uq_commission_entries_crew_order", "commission_entries", ["crew_order_id"], unique=True
    )
    op.create_index(
        "uq_commission_entries_payment",
        "commission_entries",
        ["note"],
        unique=True,
        postgresql_where=sa.text("kind = 'PAYMENT'"),
    )
    op.execute("""
        CREATE TRIGGER commission_entries_immutable
        BEFORE UPDATE OR DELETE ON commission_entries
        FOR EACH ROW EXECUTE FUNCTION prevent_mutation();
    """)

    op.create_table(
        "premium_periods",
        sa.Column("id", UUID, primary_key=True),
        sa.Column("person_id", UUID, sa.ForeignKey("persons.id"), nullable=False),
        sa.Column("starts_at", TIME, nullable=False),
        sa.Column("ends_at", TIME, nullable=False),
        sa.Column("amount", MONEY, nullable=False),
        sa.Column("reference", sa.String(200), nullable=False),
        sa.Column("recorded_by", UUID, sa.ForeignKey("persons.id"), nullable=False),
        sa.Column("created_at", TIME, nullable=False),
        sa.Column("cancelled_at", TIME, nullable=True),
        sa.Column("cancelled_by", UUID, sa.ForeignKey("persons.id"), nullable=True),
        sa.CheckConstraint("ends_at > starts_at", name="check_premium_period_order"),
    )
    op.create_index("ix_premium_periods_person_id", "premium_periods", ["person_id"])
    op.create_index(
        "uq_premium_periods_reference",
        "premium_periods",
        ["reference"],
        unique=True,
        postgresql_where=sa.text("cancelled_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_table("premium_periods")
    op.drop_table("commission_entries")
    op.drop_table("billing_settings")
    op.drop_column("crew_orders", "commission_percent")
    op.drop_column("jobs", "commission_percent")
    op.drop_column("jobs", "required_check")
