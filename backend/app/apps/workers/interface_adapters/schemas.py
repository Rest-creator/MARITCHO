import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.shared_kernel.enums import (
    DistanceBandEnum,
    GradeEnum,
    TradeEnum,
    VerificationStatusEnum,
)
from app.shared_kernel.text import strip_tags


class SkillCreate(BaseModel):
    trade: TradeEnum
    proof_url: str | None = Field(default=None, max_length=255)


class SkillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    worker_id: uuid.UUID
    trade: TradeEnum
    grade: GradeEnum | None
    proof_url: str | None


class ServiceAreaCreate(BaseModel):
    suburb: str = Field(min_length=1, max_length=100)
    travel_means: str | None = Field(default=None, max_length=50)


class ServiceAreaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    worker_id: uuid.UUID
    suburb: str
    travel_means: str | None


class StandingOut(BaseModel):
    worker_id: uuid.UUID
    grade: GradeEnum
    on_time_rate: Decimal
    dispute_rate: Decimal
    fill_rate: Decimal
    jobs_completed: int
    is_frozen: bool
    rating_average: Decimal | None = None
    rating_count: int = 0


class IdPhotoSubmit(BaseModel):
    id_photo_url: str = Field(min_length=1, max_length=255)


class PoliceClearanceSubmit(BaseModel):
    police_clearance_url: str = Field(min_length=1, max_length=255)


class ReferenceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    phone: str = Field(min_length=1, max_length=20)

    @field_validator("name")
    @classmethod
    def sanitize_name(cls, value: str) -> str:
        sanitized = strip_tags(value)
        if not sanitized:
            raise ValueError("must contain non-empty text")
        return sanitized


class ReferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    worker_id: uuid.UUID
    name: str
    phone: str
    created_at: datetime


class WorkPhotoCreate(BaseModel):
    photo_url: str = Field(min_length=1, max_length=255)


class WorkPhotoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    photo_url: str
    created_at: datetime


class VouchCreate(BaseModel):
    worker_id: uuid.UUID


class VouchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    worker_id: uuid.UUID
    voucher_id: uuid.UUID
    created_at: datetime


class WorkerVettingOut(BaseModel):
    worker_id: uuid.UUID
    id_photo_url: str | None
    id_submitted_at: datetime | None
    reference_count: int
    vouch_count: int
    grade: GradeEnum
    police_clearance_url: str | None = None
    police_clearance_submitted_at: datetime | None = None
    # ADR-010 review results. The URLs above are private (owner + OPS).
    id_status: VerificationStatusEnum | None = None
    id_rejection_reason: str | None = None
    id_verified_name: str | None = None
    police_clearance_status: VerificationStatusEnum | None = None
    police_clearance_rejection_reason: str | None = None
    police_clearance_issued_on: date | None = None
    police_clearance_expires_on: date | None = None
    has_police_clearance: bool = False


class PendingVettingDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    worker_id: uuid.UUID
    worker_name: str | None
    worker_phone: str
    document: Literal["ID", "POLICE_CLEARANCE"]
    photo_url: str
    submitted_at: datetime | None
    id_status: VerificationStatusEnum | None
    id_verified_name: str | None


class IdReviewCreate(BaseModel):
    decision: Literal["APPROVE", "REJECT"]
    verified_name: str | None = Field(default=None, max_length=120)
    # Typed by the reviewer from the photo; only its keyed hash is stored.
    id_number: str | None = Field(default=None, max_length=20)
    rejection_reason: str | None = Field(default=None, max_length=255)


class PoliceClearanceReviewCreate(BaseModel):
    decision: Literal["APPROVE", "REJECT"]
    issued_on: date | None = None
    rejection_reason: str | None = Field(default=None, max_length=255)


class WorkerWorkRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job_id: uuid.UUID
    what_was_done: str
    client_words: str | None = None
    before_photo_url: str | None = None
    after_photo_url: str | None = None
    signed_off_at: datetime | None = None


class WorkerSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    worker_id: uuid.UUID
    display_name: str | None = None
    suburb: str | None = None
    trades: list[TradeEnum]
    proof_urls: list[str] = Field(default_factory=list)
    grade: GradeEnum
    on_time_rate: Decimal
    dispute_rate: Decimal
    fill_rate: Decimal
    jobs_completed: int
    rating_average: Decimal | None = None
    rating_count: int = 0
    is_available: bool = True
    travel_km: int = 50
    travel_means: str | None = None
    distance_band: DistanceBandEnum | None = None
    distance_km: float | None = None
    similarity_score: float | None = None
    has_police_clearance: bool = False


class WorkerProfileOut(WorkerSummaryOut):
    service_areas: list[str] = Field(default_factory=list)
    reference_count: int = 0
    recent_work: list[WorkerWorkRecordOut] = Field(default_factory=list)
    work_photo_urls: list[str] = Field(default_factory=list)

