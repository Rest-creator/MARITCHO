import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.apps.billing.domain.entities import CommissionKindEnum
from app.core.database import Base


class BillingSettingsModel(Base):
    """Rates and where to pay (ADR-017). A change adds a row; the newest applies."""

    __tablename__ = "billing_settings"
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    commission_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    owing_limit: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    premium_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    pay_to_phone: Mapped[str | None] = mapped_column(String(20))
    pay_to_name: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id", ondelete="SET NULL")
    )


class CommissionEntryModel(Base):
    """What each worker owes Maritcho, line by line (ADR-017). Insert-only."""

    __tablename__ = "commission_entries"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    worker_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id"), nullable=False, index=True
    )
    kind: Mapped[CommissionKindEnum] = mapped_column(
        Enum(CommissionKindEnum, native_enum=False, length=20), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    job_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.id"))
    crew_order_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("crew_orders.id")
    )
    price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    # The EcoCash reference of a payment, or why staff changed the amount.
    note: Mapped[str | None] = mapped_column(String(200))
    recorded_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "(kind IN ('CHARGE', 'CORRECTION') AND amount > 0)"
            " OR (kind IN ('PAYMENT', 'WAIVER') AND amount < 0)",
            name="check_commission_amount_sign",
        ),
        CheckConstraint(
            "(kind = 'CHARGE') = ((job_id IS NULL) <> (crew_order_id IS NULL))",
            name="check_commission_charge_has_work",
        ),
        Index("uq_commission_entries_job", "job_id", unique=True),
        Index("uq_commission_entries_crew_order", "crew_order_id", unique=True),
        Index(
            "uq_commission_entries_payment",
            "note",
            unique=True,
            postgresql_where=text("kind = 'PAYMENT'"),
        ),
    )


class PremiumPeriodModel(Base):
    """Premium an employer paid for (ADR-017)."""

    __tablename__ = "premium_periods"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    person_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id"), nullable=False, index=True
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    reference: Mapped[str] = mapped_column(String(200), nullable=False)
    recorded_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id")
    )

    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="check_premium_period_order"),
        Index(
            "uq_premium_periods_reference",
            "reference",
            unique=True,
            postgresql_where=text("cancelled_at IS NULL"),
        ),
    )
