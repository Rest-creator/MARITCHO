import uuid
from datetime import datetime
from decimal import Decimal

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.dialects.postgresql.base import ischema_names
from sqlalchemy.orm import Mapped, mapped_column

from app.apps.jobs.domain.entities import DisputeStatusEnum, JobStatusEnum
from app.core.database import Base
from app.shared_kernel.embeddings import EMBEDDING_DIM
from app.shared_kernel.enums import (
    CurrencyEnum,
    LedgerEntryTypeEnum,
    NeededByEnum,
    PricingModeEnum,
    TradeEnum,
    WorkerCheckEnum,
)

ischema_names["vector"] = Vector


class JobModel(Base):
    __tablename__ = "jobs"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    buyer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id"), nullable=False, index=True
    )
    worker_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id"), index=True
    )
    status: Mapped[JobStatusEnum] = mapped_column(Enum(JobStatusEnum), nullable=False)
    trade: Mapped[TradeEnum] = mapped_column(Enum(TradeEnum), nullable=False)
    suburb: Mapped[str] = mapped_column(String(100), ForeignKey("suburbs.name"), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    landmark_narrative: Mapped[str | None] = mapped_column(Text)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    problem_description: Mapped[str | None] = mapped_column(Text)
    problem_embedding: Mapped[list[float] | None] = mapped_column(
        Vector(EMBEDDING_DIM), nullable=True
    )
    problem_photo_url: Mapped[str | None] = mapped_column(String(255))
    # Buyer's optional stated budget at request time — informational only,
    # never enforced against the eventual deposit/quote amounts.
    budget_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    pricing_mode: Mapped[PricingModeEnum] = mapped_column(
        Enum(PricingModeEnum, native_enum=False, length=20),
        nullable=False,
        default=PricingModeEnum.NEGOTIABLE,
        server_default="NEGOTIABLE",
    )
    needed_by: Mapped[NeededByEnum] = mapped_column(
        Enum(NeededByEnum), nullable=False, default=NeededByEnum.FLEXIBLE
    )
    # Only workers with this check may take it (Premium, ADR-017).
    required_check: Mapped[WorkerCheckEnum | None] = mapped_column(
        Enum(WorkerCheckEnum, native_enum=False, length=20)
    )
    # Fixed at booking, so a later change of rate never touches agreed work.
    commission_percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    # Ended by staff before sign-off (ADR-014).
    closed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id")
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    staff_note: Mapped[str | None] = mapped_column(String(500))
    # Set once at booking (ADR-002); nullable until then. Every ledger entry
    # written afterward (BALANCE_COMMITTED, RELEASED) reuses this value.
    currency: Mapped[CurrencyEnum | None] = mapped_column(Enum(CurrencyEnum))
    labor_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    materials_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    quote_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    __table_args__ = (
        CheckConstraint(
            "(quote_amount IS NULL AND labor_amount IS NULL AND materials_amount IS NULL)"
            " OR (quote_amount IS NOT NULL AND labor_amount IS NOT NULL"
            " AND materials_amount IS NOT NULL"
            " AND quote_amount = labor_amount + materials_amount)",
            name="check_job_quote_equals_labor_plus_materials",
        ),
        Index(
            "ix_jobs_problem_embedding_hnsw",
            "problem_embedding",
            postgresql_using="hnsw",
            postgresql_ops={"problem_embedding": "vector_cosine_ops"},
        ),
    )


class LedgerEntryModel(Base):
    __tablename__ = "ledger_entries"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False, index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    entry_type: Mapped[LedgerEntryTypeEnum] = mapped_column(
        Enum(LedgerEntryTypeEnum), nullable=False
    )
    currency: Mapped[CurrencyEnum] = mapped_column(
        Enum(CurrencyEnum), nullable=False, default=CurrencyEnum.USD
    )
    external_reference: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )

    __table_args__ = (CheckConstraint("amount > 0", name="check_amount_positive"),)


class DisputeModel(Base):
    __tablename__ = "disputes"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False, index=True
    )
    raised_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id"), nullable=False, index=True
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[DisputeStatusEnum] = mapped_column(Enum(DisputeStatusEnum), nullable=False)
    worker_response: Mapped[str | None] = mapped_column(Text)
    before_photo_url: Mapped[str | None] = mapped_column(String(255))
    after_photo_url: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Set when staff settle it by phone (ADR-014); the note is for staff only.
    closed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id")
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    staff_note: Mapped[str | None] = mapped_column(String(500))


class RecordEntryModel(Base):
    __tablename__ = "record_entries"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id"), unique=True, nullable=False
    )
    worker_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id"), nullable=False, index=True
    )
    what_was_done: Mapped[str] = mapped_column(Text, nullable=False)
    client_words: Mapped[str | None] = mapped_column(Text)
    before_photo_url: Mapped[str | None] = mapped_column(String(255))
    after_photo_url: Mapped[str | None] = mapped_column(String(255))
    signed_off_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class JobOfferModel(Base):
    """A worker's own price + availability for a specific job, submitted
    before any booking (hybrid matching extension) — distinct from
    Job.labor_amount/materials_amount/quote_amount, which are set once by
    the single already-booked worker (see SubmitQuoteUseCase)."""

    __tablename__ = "job_offers"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False, index=True
    )
    worker_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id"), nullable=False, index=True
    )
    quoted_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    availability_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    __table_args__ = (
        UniqueConstraint("job_id", "worker_id", name="uq_job_offers_job_worker"),
        CheckConstraint("quoted_amount > 0", name="check_job_offer_amount_positive"),
    )
