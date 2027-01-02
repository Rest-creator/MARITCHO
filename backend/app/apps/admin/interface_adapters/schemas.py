import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.apps.admin.domain.entities import AccountActionEnum, HiredThroughEnum
from app.shared_kernel.enums import (
    CurrencyEnum,
    GradeEnum,
    RoleEnum,
    TradeEnum,
    VerificationStatusEnum,
)
from app.shared_kernel.text import strip_tags


class _Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UserTotalsOut(_Out):
    total: int
    hiring: int
    working: int
    both: int
    staff: int
    frozen: int


class DailyCountOut(_Out):
    day: date
    count: int


class JobFunnelOut(_Out):
    posted: int
    got_offer: int
    hired: int
    completed: int
    cancelled: int
    hired_through_offer: int
    hired_picked_by_client: int


class TradeActivityOut(_Out):
    trade: TradeEnum
    posted: int
    hired: int


class MoneyTotalOut(_Out):
    currency: CurrencyEnum
    amount: Decimal


class WorkerActivityOut(_Out):
    worker_id: uuid.UUID
    display_name: str | None
    jobs_won: int
    jobs_completed: int
    through_offer: int


class WaitingWorkOut(_Out):
    identity_documents: int
    reported_reviews: int
    open_disputes: int
    open_reports: int


class VisitsOut(_Out):
    since: date | None
    people: int
    logins: int
    by_day: list[DailyCountOut]


class AnalyticsOut(_Out):
    days: int
    users: UserTotalsOut
    signups: int
    signups_previous: int
    signups_by_day: list[DailyCountOut]
    active_people: int
    visits: VisitsOut
    jobs: JobFunnelOut
    jobs_posted_previous: int
    completed_value: list[MoneyTotalOut]
    trades: list[TradeActivityOut]
    top_workers: list[WorkerActivityOut]
    waiting: WaitingWorkOut


class AdminUserOut(_Out):
    id: uuid.UUID
    phone: str
    display_name: str | None
    roles: list[RoleEnum]
    home_suburb: str | None
    created_at: datetime | None
    frozen_at: datetime | None
    jobs_posted: int
    jobs_won: int


class AdminUserPageOut(_Out):
    total: int
    users: list[AdminUserOut]


class AdminUserJobOut(_Out):
    job_id: uuid.UUID
    trade: TradeEnum
    suburb: str
    status: str
    created_at: datetime | None
    is_worker: bool
    hired_through: HiredThroughEnum | None


class AccountActionOut(_Out):
    action: AccountActionEnum
    reason: str
    actor_name: str | None
    created_at: datetime


class AdminUserDetailOut(_Out):
    summary: AdminUserOut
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
    recent_jobs: list[AdminUserJobOut]
    actions: list[AccountActionOut]


class AccountActionCreate(BaseModel):
    """Every freeze and unfreeze says why, for whoever looks at it later."""

    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        cleaned = strip_tags(value).strip()
        if len(cleaned) < 3:
            raise ValueError("Say why, in a few words")
        return cleaned
