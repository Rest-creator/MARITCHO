import enum
import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.shared_kernel.enums import (
    CurrencyEnum,
    DistanceBandEnum,
    GradeEnum,
    LedgerEntryTypeEnum,
    NeededByEnum,
    PricingModeEnum,
    TradeEnum,
    WorkerCheckEnum,
)


class JobStatusEnum(str, enum.Enum):
    REQUESTED = "REQUESTED"
    MATCHED = "MATCHED"
    BOOKED = "BOOKED"
    IN_PROGRESS = "IN_PROGRESS"
    DISPUTED = "DISPUTED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class DisputeStatusEnum(str, enum.Enum):
    OPEN = "OPEN"
    RESOLVED_RETURN_VISIT = "RESOLVED_RETURN_VISIT"


# A worker already tied to one of these job states is not available for a new match.
JOB_BUSY_STATUSES = (
    JobStatusEnum.MATCHED,
    JobStatusEnum.BOOKED,
    JobStatusEnum.IN_PROGRESS,
    JobStatusEnum.DISPUTED,
)

# Someone is hired and the client hasn't signed off yet.
JOB_UNDER_WAY_STATUSES = (
    JobStatusEnum.BOOKED,
    JobStatusEnum.IN_PROGRESS,
    JobStatusEnum.DISPUTED,
)


@dataclass
class Job:
    id: uuid.UUID
    buyer_id: uuid.UUID
    worker_id: uuid.UUID | None
    status: JobStatusEnum
    trade: TradeEnum
    suburb: str
    address: str
    landmark_narrative: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    problem_description: str | None
    problem_photo_url: str | None
    budget_amount: Decimal | None
    currency: CurrencyEnum | None
    labor_amount: Decimal | None
    materials_amount: Decimal | None
    quote_amount: Decimal | None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    needed_by: NeededByEnum = NeededByEnum.FLEXIBLE
    pricing_mode: PricingModeEnum = PricingModeEnum.NEGOTIABLE
    # Only workers with this check may take it (Premium).
    required_check: WorkerCheckEnum | None = None
    # Maritcho's commission, fixed when the worker is hired; None means no charge.
    commission_percent: Decimal | None = None


@dataclass
class JobShareSummary:
    """What a public share link may reveal about a job: the kind of work and
    the suburb, nothing more. No address, landmark, GPS, description, photo,
    budget or buyer identity — anyone holding the link can read this, so the
    details stay behind sign-in (ADR-004's "address hidden until booking")."""

    job_id: uuid.UUID
    trade: TradeEnum
    suburb: str
    needed_by: NeededByEnum
    pricing_mode: PricingModeEnum
    is_open: bool
    created_at: datetime | None = None


@dataclass
class LedgerEntry:
    id: uuid.UUID
    job_id: uuid.UUID
    amount: Decimal
    entry_type: LedgerEntryTypeEnum
    currency: CurrencyEnum
    external_reference: str | None = None
    created_at: datetime | None = None


@dataclass
class Dispute:
    id: uuid.UUID
    job_id: uuid.UUID
    raised_by_id: uuid.UUID
    reason: str
    status: DisputeStatusEnum
    worker_response: str | None = None
    before_photo_url: str | None = None
    after_photo_url: str | None = None
    created_at: datetime | None = None
    responded_at: datetime | None = None


@dataclass(frozen=True)
class OpenDispute:
    """A dispute waiting in the staff queue, with both people to phone (ADR-014)."""

    id: uuid.UUID
    job_id: uuid.UUID
    trade: TradeEnum
    suburb: str
    reason: str
    created_at: datetime | None
    quote_amount: Decimal | None
    currency: CurrencyEnum | None
    client_id: uuid.UUID
    client_name: str | None
    client_phone: str
    worker_id: uuid.UUID
    worker_name: str | None
    worker_phone: str


@dataclass
class RecordEntry:
    id: uuid.UUID
    job_id: uuid.UUID
    worker_id: uuid.UUID
    what_was_done: str
    client_words: str | None
    before_photo_url: str | None
    after_photo_url: str | None
    signed_off_at: datetime


@dataclass
class MatchCandidate:
    """Domain-level result of the matching engine — mapped to
    interface_adapters.schemas.MatchCandidateOut by the router."""

    worker_id: uuid.UUID
    suburb: str
    travel_means: str | None
    distance_band: DistanceBandEnum
    distance_km: float
    grade: GradeEnum
    on_time_rate: Decimal
    dispute_rate: Decimal
    fill_rate: Decimal
    jobs_completed: int
    reason: str
    # Populated by GetJobMatchesUseCase from a JobOffer, if the worker has
    # submitted one for this job — None if they haven't.
    quoted_amount: Decimal | None = None
    availability_note: str | None = None
    quoted_at: datetime | None = None
    display_name: str | None = None
    rating_average: Decimal | None = None
    rating_count: int = 0
    has_police_clearance: bool = False


@dataclass
class OpenJobCandidate:
    """Worker-facing reverse view of a still-open job, flattened the same
    way MatchCandidate is — mapped to
    interface_adapters.schemas.OpenJobOut by the router. Deliberately
    excludes address/landmark_narrative/latitude/longitude/buyer_id (see
    OpenJobOut's docstring)."""

    job_id: uuid.UUID
    trade: TradeEnum
    suburb: str
    budget_amount: Decimal | None
    problem_description: str | None
    created_at: datetime | None
    distance_band: DistanceBandEnum
    distance_km: float
    needed_by: NeededByEnum = NeededByEnum.FLEXIBLE
    similarity_score: float | None = None
    pricing_mode: PricingModeEnum = PricingModeEnum.NEGOTIABLE
    is_premium: bool = False


@dataclass
class JobSearchResult:
    """pgvector semantic search result over open jobs."""

    job_id: uuid.UUID
    trade: TradeEnum
    suburb: str
    budget_amount: Decimal | None
    problem_description: str | None
    created_at: datetime | None
    needed_by: NeededByEnum
    similarity_score: float
    matched_trade: TradeEnum | None = None
    pricing_mode: PricingModeEnum = PricingModeEnum.NEGOTIABLE


@dataclass
class JobOffer:
    """A worker's own price + availability for a specific job, submitted
    before any booking — distinct from the post-booking labor/materials
    quote on Job itself (see SubmitQuoteUseCase), which is 1:1 with a job
    already assigned to one worker. Resubmitting upserts (see
    JobOfferRepository.upsert)."""

    id: uuid.UUID
    job_id: uuid.UUID
    worker_id: uuid.UUID
    quoted_amount: Decimal
    availability_note: str | None
    created_at: datetime | None = None
    updated_at: datetime | None = None
