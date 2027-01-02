import uuid

from app.apps.jobs.domain.entities import (
    Job,
    JobOffer,
    JobShareSummary,
    JobStatusEnum,
)
from app.apps.jobs.domain.repositories import (
    JobOfferRepository,
    JobRepository,
)
from app.apps.jobs.domain.services.access import OFFER_GRANTS_PARTY_STATUSES
from app.core.exceptions import (
    ForbiddenError,
    NotFoundError,
)
from app.shared_kernel.enums import (
    RoleEnum,
)
from app.shared_kernel.ports import BlockPort


class GetJobShareSummaryUseCase:
    """The public, sign-in-free teaser behind a shared job link.

    Deliberately bypasses the party check in GetJobUseCase: it returns only
    the fields in JobShareSummary, which are safe to show to anyone (job ids
    are random UUIDs, so links can't be enumerated either).
    """

    def __init__(self, jobs: JobRepository) -> None:
        self._jobs = jobs

    async def execute(self, job_id: uuid.UUID) -> JobShareSummary:
        job = await self._jobs.get(job_id)
        if job is None or job.status == JobStatusEnum.CANCELLED:
            raise NotFoundError("Job not found")
        return JobShareSummary(
            job_id=job.id,
            trade=job.trade,
            suburb=job.suburb,
            needed_by=job.needed_by,
            pricing_mode=job.pricing_mode,
            is_open=job.status in OFFER_GRANTS_PARTY_STATUSES
            and not await self._jobs.is_client_frozen(job),
            created_at=job.created_at,
        )


class GetJobUseCase:
    def __init__(
        self, jobs: JobRepository, blocks: BlockPort, offers: JobOfferRepository | None = None
    ) -> None:
        self._jobs = jobs
        self._blocks = blocks
        self._offers = offers

    async def execute(
        self,
        job_id: uuid.UUID,
        current_user_id: uuid.UUID,
        current_user_capabilities: frozenset[RoleEnum],
    ) -> Job:
        job = await self._jobs.get(job_id)
        if job is None:
            raise NotFoundError("Job not found")
        is_direct_party = current_user_id in (job.buyer_id, job.worker_id)
        if not is_direct_party and RoleEnum.OPS not in current_user_capabilities:
            has_offer = False
            if (
                self._offers is not None
                and RoleEnum.WORKER in current_user_capabilities
                and job.status in OFFER_GRANTS_PARTY_STATUSES
            ):
                job_offers = await self._offers.get_for_job(job_id)
                has_offer = (
                    current_user_id in job_offers
                    and job.buyer_id not in await self._blocks.blocked_with(current_user_id)
                )
            if not has_offer:
                raise ForbiddenError("Not permitted to view this job")
            # Keep exact location hidden until the worker is booked (ADR-004).
            job.address = ""
            job.landmark_narrative = None
            job.latitude = None
            job.longitude = None
        return job


class ListMyJobsUseCase:
    def __init__(self, jobs: JobRepository, offers: JobOfferRepository) -> None:
        self._jobs = jobs
        self._offers = offers

    async def execute(
        self, buyer_id: uuid.UUID, *, limit: int, offset: int
    ) -> list[tuple[Job, int]]:
        jobs = await self._jobs.list_by_buyer(buyer_id, limit=limit, offset=offset)
        offer_counts = await self._offers.count_for_jobs({job.id for job in jobs})
        return [(job, offer_counts.get(job.id, 0)) for job in jobs]


class ListAssignedJobsUseCase:
    def __init__(self, jobs: JobRepository) -> None:
        self._jobs = jobs

    async def execute(self, worker_id: uuid.UUID, *, limit: int, offset: int) -> list[Job]:
        return list(await self._jobs.list_by_worker(worker_id, limit=limit, offset=offset))


class ListMyOffersUseCase:
    def __init__(self, offers: JobOfferRepository, jobs: JobRepository) -> None:
        self._offers = offers
        self._jobs = jobs

    async def execute(self, worker_id: uuid.UUID) -> list[tuple[JobOffer, Job]]:
        offers = await self._offers.list_by_worker(worker_id)
        jobs_by_id = await self._jobs.get_many({offer.job_id for offer in offers})
        return [(offer, jobs_by_id[offer.job_id]) for offer in offers if offer.job_id in jobs_by_id]
