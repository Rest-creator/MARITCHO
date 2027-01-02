"""One side of a job reporting the other to Maritcho (ADR-016). Framework-free."""

import enum
import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.shared_kernel.enums import CurrencyEnum, ReportReasonEnum, TradeEnum
from app.shared_kernel.work import WorkRef


class ReportOutcomeEnum(str, enum.Enum):
    UPHELD = "UPHELD"
    DISMISSED = "DISMISSED"


@dataclass
class PersonReport:
    id: uuid.UUID
    work: WorkRef
    reporter_id: uuid.UUID
    subject_id: uuid.UUID
    reason: ReportReasonEnum
    details: str | None
    created_at: datetime
    closed_at: datetime | None = None
    outcome: ReportOutcomeEnum | None = None
    staff_note: str | None = None


@dataclass(frozen=True)
class ReportContext:
    """Who the two sides are. For a crew job the worker is the crew's leader."""

    buyer_id: uuid.UUID
    # Everyone hired for it, latest first. Crews that declined stay in the list.
    worker_ids: tuple[uuid.UUID, ...]


@dataclass(frozen=True)
class ReportPerson:
    id: uuid.UUID
    name: str | None
    phone: str


@dataclass(frozen=True)
class StaffReport:
    """A report with what staff need to phone both people and decide."""

    report: PersonReport
    trade: TradeEnum
    suburb: str
    quote_amount: Decimal | None
    currency: CurrencyEnum | None
    reporter: ReportPerson
    subject: ReportPerson
    is_subject_worker: bool
    is_subject_frozen: bool
    # Earlier reports about the same person that staff found to be true.
    upheld_before: int
