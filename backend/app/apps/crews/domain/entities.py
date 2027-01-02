import enum
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from app.shared_kernel.enums import CurrencyEnum, DistanceBandEnum, LedgerEntryTypeEnum, TradeEnum


class CrewOrderStatusEnum(str, enum.Enum):
    REQUESTED = "REQUESTED"
    MATCHED = "MATCHED"
    BOOKED = "BOOKED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


# A crew already tied to one of these order states can't take on a new one.
CREW_BUSY_STATUSES = (CrewOrderStatusEnum.BOOKED, CrewOrderStatusEnum.IN_PROGRESS)


@dataclass
class Crew:
    id: uuid.UUID
    lead_id: uuid.UUID
    name: str | None = None


@dataclass
class CrewMember:
    """An invitation until the worker accepts it. Only accepted members are in
    the crew: nobody is offered to clients without having agreed."""

    crew_id: uuid.UUID
    worker_id: uuid.UUID
    accepted_at: datetime | None = None

    @property
    def is_accepted(self) -> bool:
        return self.accepted_at is not None


@dataclass
class CrewMemberView:
    worker_id: uuid.UUID
    display_name: str | None
    is_accepted: bool


@dataclass
class CrewMembership:
    """A crew as one of its (invited or accepted) workers sees it."""

    crew_id: uuid.UUID
    crew_name: str | None
    lead_name: str | None
    is_accepted: bool


@dataclass
class CrewView:
    """Crew plus its current roster — the shape every crews/me endpoint
    returns, computed from Crew + CrewMember rows, never stored."""

    id: uuid.UUID
    lead_id: uuid.UUID
    name: str | None
    # Accepted members only; `members` also lists open invitations.
    member_ids: list[uuid.UUID]
    members: list[CrewMemberView]


@dataclass
class CrewOrder:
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
    declined_at: datetime | None = None
    # The leader's commission, fixed at booking; None means no charge (ADR-017).
    commission_percent: Decimal | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class DeclinedCrew:
    """A crew that was booked and then turned the order down."""

    lead_id: uuid.UUID
    crew_name: str | None
    lead_name: str | None
    # For staff only.
    lead_phone: str


@dataclass
class CrewOrderDetail:
    """An order plus what the two sides need to get going. The other side's
    phone number is filled in only while a crew is booked."""

    order: CrewOrder
    crew_name: str | None = None
    contact_name: str | None = None
    contact_phone: str | None = None
    was_declined: bool = False
    # For the client and staff only: one crew is not told about another.
    declined_crews: list[DeclinedCrew] = field(default_factory=list)


@dataclass
class StaffCrewOrder:
    """An order as staff see it: both people, so either can be phoned."""

    order: CrewOrder
    crew_name: str | None
    buyer_name: str | None
    buyer_phone: str
    lead_name: str | None
    lead_phone: str | None
    declined_crews: list[DeclinedCrew] = field(default_factory=list)


@dataclass
class CrewOrderLedgerEntry:
    id: uuid.UUID
    crew_order_id: uuid.UUID
    amount: Decimal
    entry_type: LedgerEntryTypeEnum
    currency: CurrencyEnum
    external_reference: str | None = None
    created_at: datetime | None = None


@dataclass
class CrewMatchCandidate:
    crew_id: uuid.UUID
    crew_name: str | None
    lead_id: uuid.UUID
    qualifying_members: int
    total_members: int
    distance_band: DistanceBandEnum
    distance_km: float
    reason: str
