import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.apps.reports.domain.entities import (
    PersonReport,
    ReportKindEnum,
    ReportOutcomeEnum,
    StaffReport,
)
from app.shared_kernel.enums import CurrencyEnum, ReportReasonEnum, TradeEnum
from app.shared_kernel.text import strip_tags


class PersonReportCreate(BaseModel):
    reason: ReportReasonEnum
    details: str | None = Field(default=None, max_length=1000)
    # Which crew leader, when an order had more than one. Otherwise the other side.
    about: uuid.UUID | None = None

    @field_validator("details")
    @classmethod
    def clean_details(cls, value: str | None) -> str | None:
        return strip_tags(value) if value is not None else value


class ContentReportCreate(BaseModel):
    """Someone's job post, message, or profile. With only `job_id`, it's about
    the client who posted that job."""

    person_id: uuid.UUID | None = None
    job_id: uuid.UUID | None = None
    reason: ReportReasonEnum
    details: str | None = Field(default=None, max_length=1000)

    @field_validator("details")
    @classmethod
    def clean_details(cls, value: str | None) -> str | None:
        return strip_tags(value) if value is not None else value

    @model_validator(mode="after")
    def names_someone(self) -> "ContentReportCreate":
        if self.person_id is None and self.job_id is None:
            raise ValueError("Give person_id, job_id or both")
        return self


class MyReportOut(BaseModel):
    """What the person who reported sees. The staff note and decision stay with staff."""

    id: uuid.UUID
    reason: ReportReasonEnum
    details: str | None
    created_at: datetime
    is_closed: bool

    @classmethod
    def of(cls, report: PersonReport) -> "MyReportOut":
        return cls(
            id=report.id,
            reason=report.reason,
            details=report.details,
            created_at=report.created_at,
            is_closed=report.closed_at is not None,
        )


class ReportPersonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str | None
    phone: str


class StaffReportOut(BaseModel):
    id: uuid.UUID
    kind: ReportKindEnum
    job_id: uuid.UUID | None
    crew_order_id: uuid.UUID | None
    reason: ReportReasonEnum
    details: str | None
    created_at: datetime
    closed_at: datetime | None
    outcome: ReportOutcomeEnum | None
    staff_note: str | None
    trade: TradeEnum | None
    suburb: str | None
    quote_amount: Decimal | None
    currency: CurrencyEnum | None
    reporter: ReportPersonOut
    subject: ReportPersonOut
    is_subject_worker: bool
    is_subject_frozen: bool
    upheld_before: int

    @classmethod
    def of(cls, row: StaffReport) -> "StaffReportOut":
        report = row.report
        return cls(
            id=report.id,
            kind=report.kind,
            job_id=report.work.job_id if report.work else None,
            crew_order_id=report.work.crew_order_id if report.work else None,
            reason=report.reason,
            details=report.details,
            created_at=report.created_at,
            closed_at=report.closed_at,
            outcome=report.outcome,
            staff_note=report.staff_note,
            trade=row.trade,
            suburb=row.suburb,
            quote_amount=row.quote_amount,
            currency=row.currency,
            reporter=ReportPersonOut.model_validate(row.reporter),
            subject=ReportPersonOut.model_validate(row.subject),
            is_subject_worker=row.is_subject_worker,
            is_subject_frozen=row.is_subject_frozen,
            upheld_before=row.upheld_before,
        )


class ReportCloseCreate(BaseModel):
    outcome: ReportOutcomeEnum
    note: str = Field(min_length=3, max_length=500)

    @field_validator("note")
    @classmethod
    def clean_note(cls, value: str) -> str:
        cleaned = strip_tags(value)
        if len(cleaned) < 3:
            raise ValueError("Say what you found, in a few words")
        return cleaned
