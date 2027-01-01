import enum
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from app.shared_kernel.enums import CurrencyEnum, TradeEnum


class CommissionKindEnum(str, enum.Enum):
    CHARGE = "CHARGE"  # a finished job
    PAYMENT = "PAYMENT"  # the worker paid Maritcho
    WAIVER = "WAIVER"  # staff took some off, e.g. the client never paid
    CORRECTION = "CORRECTION"  # staff added some back after a mistake


@dataclass(frozen=True)
class BillingSettings:
    """What Maritcho charges. The newest row applies; older ones are history."""

    commission_percent: Decimal = Decimal("10.00")
    owing_limit: Decimal = Decimal("20.00")
    premium_price: Decimal = Decimal("10.00")
    pay_to_phone: str | None = None
    pay_to_name: str | None = None

    @property
    def is_live(self) -> bool:
        """Nobody can be asked to pay before there is somewhere to pay."""
        return self.pay_to_phone is not None


@dataclass(frozen=True)
class CommissionEntry:
    """One line of a worker's commission. `amount` adds to what they owe, so
    payments and waivers are negative."""

    id: uuid.UUID
    kind: CommissionKindEnum
    amount: Decimal
    note: str | None
    created_at: datetime
    job_id: uuid.UUID | None = None
    crew_order_id: uuid.UUID | None = None
    price: Decimal | None = None
    percent: Decimal | None = None


@dataclass(frozen=True)
class PremiumPeriod:
    id: uuid.UUID
    starts_at: datetime
    ends_at: datetime
    amount: Decimal
    reference: str
    created_at: datetime
    cancelled_at: datetime | None = None


@dataclass(frozen=True)
class MyBilling:
    settings: BillingSettings
    owed: Decimal
    is_blocked: bool
    premium_until: datetime | None


@dataclass(frozen=True)
class PersonBilling:
    """One person as staff see them."""

    owed: Decimal
    is_blocked: bool
    premium_until: datetime | None
    entries: list[CommissionEntry] = field(default_factory=list)
    premium: list[PremiumPeriod] = field(default_factory=list)


@dataclass(frozen=True)
class OwingWorker:
    person_id: uuid.UUID
    name: str | None
    phone: str
    owed: Decimal
    is_blocked: bool


@dataclass(frozen=True)
class BillingOverview:
    settings: BillingSettings
    owed_total: Decimal
    commission_paid: Decimal
    premium_paid: Decimal
    premium_people: int
    owing: list[OwingWorker]


@dataclass(frozen=True)
class SpendingLine:
    """One finished job in an employer's monthly report."""

    finished_at: datetime
    trade: TradeEnum
    suburb: str
    worker_name: str | None
    is_crew: bool
    labor_amount: Decimal
    materials_amount: Decimal
    total_amount: Decimal
    currency: CurrencyEnum
