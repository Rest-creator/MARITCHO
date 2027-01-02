import uuid
from decimal import Decimal

from app.apps.jobs.domain.entities import (
    Job,
    JobStatusEnum,
)
from app.apps.jobs.domain.repositories import (
    JobRepository,
)
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationConflictError,
)
from app.shared_kernel.enums import (
    NeededByEnum,
    PricingModeEnum,
    TradeEnum,
    WorkerCheckEnum,
)
from app.shared_kernel.ports import (
    PremiumPort,
    SuburbLookupPort,
)
from app.shared_kernel.unit_of_work import UnitOfWork


async def _require_premium_for_check(premium: PremiumPort, buyer_id: uuid.UUID) -> None:
    if not await premium.can_use_premium(buyer_id):
        raise ForbiddenError("Asking for checked workers only is part of Premium.")


class CreateJobRequestUseCase:
    """Ingest a Quick Hire job request (text, or a voice-note transcript arriving as text)."""

    def __init__(
        self,
        jobs: JobRepository,
        suburbs: SuburbLookupPort,
        premium: PremiumPort,
        uow: UnitOfWork,
    ) -> None:
        self._jobs = jobs
        self._suburbs = suburbs
        self._premium = premium
        self._uow = uow

    async def execute(
        self,
        *,
        buyer_id: uuid.UUID,
        trade: TradeEnum,
        suburb: str,
        address: str,
        landmark_narrative: str | None,
        latitude: Decimal | None,
        longitude: Decimal | None,
        problem_description: str,
        problem_photo_url: str | None,
        budget_amount: Decimal | None = None,
        needed_by: NeededByEnum = NeededByEnum.FLEXIBLE,
        pricing_mode: PricingModeEnum = PricingModeEnum.NEGOTIABLE,
        required_check: WorkerCheckEnum | None = None,
    ) -> Job:
        if required_check is not None:
            await _require_premium_for_check(self._premium, buyer_id)
        if not await self._suburbs.exists(suburb):
            raise ValidationConflictError("Unknown suburb")
        if pricing_mode == PricingModeEnum.FIXED and budget_amount is None:
            raise ValidationConflictError("Fixed price jobs require a budget amount")
        effective_budget = (
            None
            if pricing_mode == PricingModeEnum.AFTER_VISIT and budget_amount is None
            else budget_amount
        )

        job = await self._jobs.create(
            buyer_id=buyer_id,
            trade=trade,
            suburb=suburb,
            address=address,
            landmark_narrative=landmark_narrative,
            latitude=latitude,
            longitude=longitude,
            problem_description=problem_description,
            problem_photo_url=problem_photo_url,
            budget_amount=effective_budget,
            needed_by=needed_by,
            pricing_mode=pricing_mode,
            required_check=required_check,
        )
        await self._uow.commit()
        return job


class UpdateJobRequestUseCase:
    """Allow a buyer to edit their own job posting while it is still open (REQUESTED or MATCHED)."""

    def __init__(
        self,
        jobs: JobRepository,
        suburbs: SuburbLookupPort,
        premium: PremiumPort,
        uow: UnitOfWork,
    ) -> None:
        self._jobs = jobs
        self._suburbs = suburbs
        self._premium = premium
        self._uow = uow

    async def execute(
        self,
        *,
        job_id: uuid.UUID,
        buyer_id: uuid.UUID,
        fields_set: set[str],
        trade: TradeEnum | None = None,
        suburb: str | None = None,
        address: str | None = None,
        landmark_narrative: str | None = None,
        latitude: Decimal | None = None,
        longitude: Decimal | None = None,
        problem_description: str | None = None,
        problem_photo_url: str | None = None,
        budget_amount: Decimal | None = None,
        needed_by: NeededByEnum | None = None,
        pricing_mode: PricingModeEnum | None = None,
        required_check: WorkerCheckEnum | None = None,
    ) -> Job:
        job = await self._jobs.get_for_update(job_id)
        if job is None:
            raise NotFoundError("Job not found")
        if job.buyer_id != buyer_id:
            raise ForbiddenError("Not permitted to edit this job")
        if job.status not in (JobStatusEnum.REQUESTED, JobStatusEnum.MATCHED):
            raise ConflictError("Job can no longer be edited once a worker is booked")

        if "suburb" in fields_set:
            if suburb is None:
                raise ValidationConflictError("Suburb cannot be cleared")
            if not await self._suburbs.exists(suburb):
                raise ValidationConflictError("Unknown suburb")
            job.suburb = suburb
        if "trade" in fields_set and trade is not None:
            job.trade = trade
        if "address" in fields_set:
            if address is None:
                raise ValidationConflictError("Address cannot be cleared")
            job.address = address
        if "landmark_narrative" in fields_set:
            job.landmark_narrative = landmark_narrative
        if "latitude" in fields_set:
            job.latitude = latitude
        if "longitude" in fields_set:
            job.longitude = longitude
        if "problem_description" in fields_set:
            if problem_description is None:
                raise ValidationConflictError("Problem description cannot be cleared")
            job.problem_description = problem_description
        if "problem_photo_url" in fields_set:
            job.problem_photo_url = problem_photo_url
        if "needed_by" in fields_set and needed_by is not None:
            job.needed_by = needed_by

        if "required_check" in fields_set and required_check != job.required_check:
            # Taking it off, or keeping one set while on Premium, is always fine.
            if required_check is not None:
                await _require_premium_for_check(self._premium, buyer_id)
            job.required_check = required_check

        pricing_mode_changed = (
            "pricing_mode" in fields_set
            and pricing_mode is not None
            and pricing_mode != job.pricing_mode
        )
        if pricing_mode_changed and pricing_mode is not None:
            job.pricing_mode = pricing_mode

        if "budget_amount" in fields_set:
            job.budget_amount = budget_amount
        elif job.pricing_mode == PricingModeEnum.AFTER_VISIT or pricing_mode_changed:
            job.budget_amount = None

        if job.pricing_mode == PricingModeEnum.FIXED and job.budget_amount is None:
            raise ValidationConflictError("Fixed price jobs require a budget amount")

        await self._jobs.save(job)
        await self._uow.commit()
        return job
