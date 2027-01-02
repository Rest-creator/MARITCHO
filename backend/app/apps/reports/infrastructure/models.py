import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.apps.reports.domain.entities import ReportKindEnum, ReportOutcomeEnum
from app.core.database import Base
from app.shared_kernel.enums import ReportReasonEnum


class PersonReportModel(Base):
    """One side of a job or crew job reporting the other (ADR-016), or anyone
    reporting what someone wrote, posted or showed (ADR-019)."""

    __tablename__ = "person_reports"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    job_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.id"))
    crew_order_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("crew_orders.id")
    )
    reporter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id"), nullable=False
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id"), nullable=False, index=True
    )
    kind: Mapped[ReportKindEnum] = mapped_column(
        Enum(ReportKindEnum, native_enum=False, length=10),
        nullable=False,
        default=ReportKindEnum.WORK,
        server_default=ReportKindEnum.WORK.value,
    )
    reason: Mapped[ReportReasonEnum] = mapped_column(
        Enum(ReportReasonEnum, native_enum=False, length=20), nullable=False
    )
    details: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id", ondelete="SET NULL")
    )
    outcome: Mapped[ReportOutcomeEnum | None] = mapped_column(
        Enum(ReportOutcomeEnum, native_enum=False, length=20)
    )
    staff_note: Mapped[str | None] = mapped_column(String(500))
    # Only while open, and only when the person deleted their account (ADR-018).
    subject_name: Mapped[str | None] = mapped_column(String(100))
    subject_phone: Mapped[str | None] = mapped_column(String(20))

    __table_args__ = (
        CheckConstraint(
            "(kind = 'WORK' AND (job_id IS NULL) <> (crew_order_id IS NULL))"
            " OR (kind = 'CONTENT' AND crew_order_id IS NULL)",
            name="check_person_report_one_work",
        ),
        # One open report per person and job; another is possible once it's closed.
        Index(
            "uq_person_reports_open_job",
            "reporter_id",
            "job_id",
            unique=True,
            postgresql_where=text("closed_at IS NULL AND kind = 'WORK'"),
        ),
        Index(
            "uq_person_reports_open_crew_order",
            "reporter_id",
            "crew_order_id",
            "subject_id",
            unique=True,
            postgresql_where=text("closed_at IS NULL"),
        ),
        Index(
            "uq_person_reports_open_content",
            "reporter_id",
            "subject_id",
            unique=True,
            postgresql_where=text("closed_at IS NULL AND kind = 'CONTENT'"),
        ),
    )
