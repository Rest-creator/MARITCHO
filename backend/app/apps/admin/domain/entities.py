import enum
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

from app.shared_kernel.enums import (
    CurrencyEnum,
    GradeEnum,
    RoleEnum,
    TradeEnum,
    VerificationStatusEnum,
)


class AccountActionEnum(str, enum.Enum):
    FREEZE = "FREEZE"
    UNFREEZE = "UNFREEZE"


class UserTypeFilter(str, enum.Enum):
    HIRING = "HIRING"
    WORKING = "WORKING"
    STAFF = "STAFF"


class UserStatusFilter(str, enum.Enum):
    ACTIVE = "ACTIVE"
    FROZEN = "FROZEN"


class HiredThroughEnum(str, enum.Enum):
    """How a worker got a job: they sent an offer first, or the client picked
    them from the suggested workers without one."""

    OFFER = "OFFER"
    PICKED_BY_CLIENT = "PICKED_BY_CLIENT"


@dataclass(frozen=True)
class UserTotals:
    total: int
    hiring: int
    working: int
    both: int
    staff: int
    frozen: int


@dataclass(frozen=True)
class DailyCount:
    day: date
    count: int


@dataclass(frozen=True)
class JobFunnel:
    """What became of the jobs posted in the period."""

    posted: int
    got_offer: int
    hired: int
    completed: int
    cancelled: int
    hired_through_offer: int
    hired_picked_by_client: int


@dataclass(frozen=True)
class TradeActivity:
    trade: TradeEnum
    posted: int
    hired: int


@dataclass(frozen=True)
class MoneyTotal:
    currency: CurrencyEnum
    amount: Decimal


@dataclass(frozen=True)
class WorkerActivity:
    worker_id: uuid.UUID
    display_name: str | None
    jobs_won: int
    jobs_completed: int
    through_offer: int


@dataclass(frozen=True)
class WaitingWork:
    identity_documents: int
    reported_reviews: int
    open_disputes: int
    open_reports: int


@dataclass(frozen=True)
class Visits:
    """People who opened Maritcho signed in. Counting began on `since`."""

    since: date | None
    people: int
    logins: int
    by_day: list[DailyCount]


@dataclass(frozen=True)
class Analytics:
    days: int
    users: UserTotals
    signups: int
    signups_previous: int
    signups_by_day: list[DailyCount]
    active_people: int
    visits: Visits
    jobs: JobFunnel
    jobs_posted_previous: int
    completed_value: list[MoneyTotal]
    trades: list[TradeActivity]
    top_workers: list[WorkerActivity]
    waiting: WaitingWork


@dataclass(frozen=True)
class UserSummary:
    id: uuid.UUID
    phone: str
    display_name: str | None
    roles: list[RoleEnum]
    home_suburb: str | None
    created_at: datetime | None
    frozen_at: datetime | None
    jobs_posted: int
    jobs_won: int


@dataclass(frozen=True)
class UserPage:
    total: int
    users: list[UserSummary]


@dataclass(frozen=True)
class UserJob:
    job_id: uuid.UUID
    trade: TradeEnum
    suburb: str
    status: str
    created_at: datetime | None
    is_worker: bool
    hired_through: HiredThroughEnum | None


@dataclass(frozen=True)
class AccountActionRecord:
    action: AccountActionEnum
    reason: str
    actor_name: str | None
    created_at: datetime


@dataclass(frozen=True)
class UserDetail:
    summary: UserSummary
    trades: list[TradeEnum]
    grade: GradeEnum | None
    id_status: VerificationStatusEnum | None
    police_clearance_status: VerificationStatusEnum | None
    rating_average: float | None
    rating_count: int
    offers_sent: int
    jobs_completed_as_worker: int
    jobs_completed_as_client: int
    disputes: int
    active_jobs: int
    last_visit_on: date | None
    logins: int
    recent_jobs: list[UserJob] = field(default_factory=list)
    actions: list[AccountActionRecord] = field(default_factory=list)
