import re
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.apps.billing.domain.entities import BillingSettings, CommissionKindEnum, MyBilling
from app.shared_kernel.enums import CurrencyEnum, TradeEnum
from app.shared_kernel.text import strip_tags

_PHONE = re.compile(r"^\+263\d{9}$")


class _Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MyBillingOut(BaseModel):
    """Nothing is charged, and Premium isn't sold, while `is_live` is false."""

    is_live: bool
    commission_percent: Decimal
    owing_limit: Decimal
    owed: Decimal
    is_blocked: bool
    premium_price: Decimal
    premium_until: datetime | None
    pay_to_phone: str | None
    pay_to_name: str | None

    @classmethod
    def of(cls, mine: MyBilling) -> "MyBillingOut":
        settings = mine.settings
        return cls(
            is_live=settings.is_live,
            commission_percent=settings.commission_percent,
            owing_limit=settings.owing_limit,
            owed=mine.owed,
            is_blocked=mine.is_blocked,
            premium_price=settings.premium_price,
            premium_until=mine.premium_until,
            pay_to_phone=settings.pay_to_phone,
            pay_to_name=settings.pay_to_name,
        )


class CommissionEntryOut(_Out):
    id: uuid.UUID
    kind: CommissionKindEnum
    amount: Decimal
    note: str | None
    created_at: datetime
    job_id: uuid.UUID | None
    crew_order_id: uuid.UUID | None
    price: Decimal | None
    percent: Decimal | None


class MyCommissionEntryOut(_Out):
    """Without `note`: staff write waiver reasons for each other."""

    id: uuid.UUID
    kind: CommissionKindEnum
    amount: Decimal
    created_at: datetime
    job_id: uuid.UUID | None
    crew_order_id: uuid.UUID | None
    price: Decimal | None
    percent: Decimal | None


class SpendingLineOut(_Out):
    finished_at: datetime
    trade: TradeEnum
    suburb: str
    worker_name: str | None
    is_crew: bool
    labor_amount: Decimal
    materials_amount: Decimal
    total_amount: Decimal
    currency: CurrencyEnum


class BillingSettingsOut(_Out):
    commission_percent: Decimal
    owing_limit: Decimal
    premium_price: Decimal
    pay_to_phone: str | None
    pay_to_name: str | None


class BillingSettingsIn(BaseModel):
    commission_percent: Decimal = Field(ge=0, le=50, decimal_places=2)
    owing_limit: Decimal = Field(ge=1, le=10000, decimal_places=2)
    premium_price: Decimal = Field(gt=0, le=10000, decimal_places=2)
    pay_to_phone: str | None = None
    pay_to_name: str | None = Field(default=None, max_length=100)

    @field_validator("pay_to_phone")
    @classmethod
    def check_phone(cls, value: str | None) -> str | None:
        if value is not None and not _PHONE.match(value):
            raise ValueError("Write the phone number like +263771234567")
        return value

    @field_validator("pay_to_name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        return (strip_tags(value).strip() or None) if value is not None else None

    def to_entity(self) -> BillingSettings:
        return BillingSettings(**self.model_dump())


class OwingWorkerOut(_Out):
    person_id: uuid.UUID
    name: str | None
    phone: str
    owed: Decimal
    is_blocked: bool


class BillingOverviewOut(_Out):
    settings: BillingSettingsOut
    owed_total: Decimal
    commission_paid: Decimal
    premium_paid: Decimal
    premium_people: int
    owing: list[OwingWorkerOut]


class PremiumPeriodOut(_Out):
    id: uuid.UUID
    starts_at: datetime
    ends_at: datetime
    amount: Decimal
    reference: str
    created_at: datetime
    cancelled_at: datetime | None


class PersonBillingOut(_Out):
    owed: Decimal
    is_blocked: bool
    premium_until: datetime | None
    entries: list[CommissionEntryOut]
    premium: list[PremiumPeriodOut]


def _clean_note(value: str) -> str:
    cleaned = strip_tags(value).strip()
    if len(cleaned) < 3:
        raise ValueError("Write the payment reference, or a few words on why")
    return cleaned


class CommissionRecordCreate(BaseModel):
    kind: Literal["PAYMENT", "WAIVER", "CORRECTION"]
    amount: Decimal = Field(gt=0, le=100000, decimal_places=2)
    note: str = Field(min_length=3, max_length=200)

    _clean = field_validator("note")(_clean_note)


class PremiumCreate(BaseModel):
    months: int = Field(ge=1, le=12)
    reference: str = Field(min_length=3, max_length=200)

    _clean = field_validator("reference")(_clean_note)
