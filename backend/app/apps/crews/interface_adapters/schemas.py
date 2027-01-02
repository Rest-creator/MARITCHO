import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.apps.crews.domain.entities import CrewOrderStatusEnum
from app.shared_kernel.enums import CurrencyEnum, DistanceBandEnum, LedgerEntryTypeEnum, TradeEnum
from app.shared_kernel.text import strip_tags


class CrewCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def sanitize_name(cls, value: str) -> str:
        sanitized = strip_tags(value)
        if not sanitized:
            raise ValueError("must contain non-empty text")
        return sanitized


class CrewMemberAdd(BaseModel):
    """The worker, by phone number (how a lead knows them) or by id."""

    worker_id: uuid.UUID | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=20)

    @model_validator(mode="after")
    def exactly_one(self) -> "CrewMemberAdd":
        if (self.worker_id is None) == (self.phone is None):
            raise ValueError("Give either a phone number or a worker_id")
        return self


class CrewMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    worker_id: uuid.UUID
    display_name: str | None
    is_accepted: bool


class CrewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    lead_id: uuid.UUID
    name: str | None
    # Accepted members only; `members` also lists open invitations.
    member_ids: list[uuid.UUID]
    members: list[CrewMemberOut]


class CrewMembershipOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    crew_id: uuid.UUID
    crew_name: str | None
    lead_name: str | None
    is_accepted: bool


class CrewOrderCreate(BaseModel):
    trade: TradeEnum
    suburb: str = Field(min_length=1, max_length=100)
    address: str = Field(min_length=1, max_length=500)
    landmark_narrative: str | None = Field(default=None, max_length=500)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    workers_needed: int = Field(gt=0, le=1000)
    problem_description: str | None = Field(default=None, max_length=2000)

    @field_validator("suburb", "address")
    @classmethod
    def sanitize_text(cls, value: str) -> str:
        sanitized = strip_tags(value)
        if not sanitized:
            raise ValueError("must contain non-empty text")
        return sanitized

    @field_validator("problem_description", "landmark_narrative")
    @classmethod
    def sanitize_description(cls, value: str | None) -> str | None:
        return strip_tags(value) if value is not None else value


class CrewOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    buyer_id: uuid.UUID
    crew_id: uuid.UUID | None
    status: CrewOrderStatusEnum
    trade: TradeEnum
    suburb: str
    address: str
    landmark_narrative: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    workers_needed: int
    problem_description: str | None
    currency: CurrencyEnum | None
    labor_amount: Decimal | None
    materials_amount: Decimal | None
    quote_amount: Decimal | None
    completion_note: str | None
    commission_percent: Decimal | None = None
    created_at: datetime
    updated_at: datetime


class DeclinedCrewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    lead_id: uuid.UUID
    crew_name: str | None
    lead_name: str | None


class StaffDeclinedCrewOut(DeclinedCrewOut):
    lead_phone: str


class CrewOrderDetailOut(CrewOrderOut):
    crew_name: str | None
    # The other side's name and number, only while a crew is booked.
    contact_name: str | None
    contact_phone: str | None
    was_declined: bool
    # Crews that were booked and turned it down. Empty for the crew leader.
    declined_crews: list[DeclinedCrewOut]


class StaffCrewOrderOut(BaseModel):
    id: uuid.UUID
    status: CrewOrderStatusEnum
    trade: TradeEnum
    suburb: str
    workers_needed: int
    quote_amount: Decimal | None
    currency: CurrencyEnum | None
    created_at: datetime | None
    crew_name: str | None
    buyer_id: uuid.UUID
    buyer_name: str | None
    buyer_phone: str
    lead_name: str | None
    lead_phone: str | None
    declined_crews: list[StaffDeclinedCrewOut]


class CrewBookingCreate(BaseModel):
    crew_id: uuid.UUID
    # Older apps still send a deposit. Nobody holds money (ADR-016), so it is ignored.
    deposit_amount: Decimal | None = Field(default=None, max_digits=10, decimal_places=2)
    # How the two agreed to pay each other.
    currency: CurrencyEnum = CurrencyEnum.USD


class CrewOrderQuoteCreate(BaseModel):
    labor_amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    materials_amount: Decimal = Field(ge=0, max_digits=10, decimal_places=2)


class CrewOrderCompletionCreate(BaseModel):
    what_was_done: str = Field(min_length=1, max_length=2000)

    @field_validator("what_was_done")
    @classmethod
    def sanitize_what_was_done(cls, value: str) -> str:
        sanitized = strip_tags(value)
        if not sanitized:
            raise ValueError("must contain non-empty text")
        return sanitized


class CrewOrderLedgerEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    crew_order_id: uuid.UUID
    amount: Decimal
    entry_type: LedgerEntryTypeEnum
    currency: CurrencyEnum
    external_reference: str | None
    created_at: datetime


class CrewMatchCandidateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    crew_id: uuid.UUID
    crew_name: str | None
    lead_id: uuid.UUID
    qualifying_members: int
    total_members: int
    distance_band: DistanceBandEnum
    distance_km: float
    reason: str


class WorkCloseCreate(BaseModel):
    """Why staff ended work under way. Only staff see it."""

    note: str = Field(min_length=3, max_length=500)

    @field_validator("note")
    @classmethod
    def clean_note(cls, value: str) -> str:
        cleaned = strip_tags(value).strip()
        if len(cleaned) < 3:
            raise ValueError("Say why, in a few words")
        return cleaned
