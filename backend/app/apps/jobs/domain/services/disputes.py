import uuid
from collections.abc import Sequence

from app.apps.jobs.domain.entities import (
    Dispute,
    DisputeStatusEnum,
    JobStatusEnum,
    OpenDispute,
)
from app.apps.jobs.domain.repositories import (
    DisputeRepository,
    JobRepository,
)
from app.apps.jobs.domain.services.access import require_job_party
from app.apps.workers.domain.services import RecomputeStandingUseCase
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import (
    RoleEnum,
)
from app.shared_kernel.unit_of_work import UnitOfWork


class RaiseDisputeUseCase:
    """Buyer raises a concern: the worker is asked to answer and
    the job moves to DISPUTED. The worker must answer before any consequence."""

    def __init__(
        self,
        jobs: JobRepository,
        disputes: DisputeRepository,
        recompute_standing: RecomputeStandingUseCase,
        uow: UnitOfWork,
    ) -> None:
        self._jobs = jobs
        self._disputes = disputes
        self._recompute_standing = recompute_standing
        self._uow = uow

    async def execute(self, *, job_id: uuid.UUID, buyer_id: uuid.UUID, reason: str) -> Dispute:
        job = await self._jobs.get_for_update(job_id)
        if job is None:
            raise NotFoundError("Job not found")

        if job.buyer_id != buyer_id:
            raise ForbiddenError("Not permitted to dispute this job")

        if job.status != JobStatusEnum.IN_PROGRESS:
            raise ConflictError("Job must be IN_PROGRESS before it can be disputed")

        dispute = await self._disputes.add(job_id=job.id, raised_by_id=buyer_id, reason=reason)
        job.status = JobStatusEnum.DISPUTED
        await self._jobs.save(job)
        assert job.worker_id is not None, "IN_PROGRESS implies a booked worker"
        await self._recompute_standing.execute(job.worker_id)
        await self._uow.commit()
        return dispute


class RespondToDisputeUseCase:
    """Assigned worker answers the dispute. Standing was frozen, not dropped,
    while it was open. Default outcome is a return visit, not a refund."""

    def __init__(self, jobs: JobRepository, disputes: DisputeRepository, uow: UnitOfWork) -> None:
        self._jobs = jobs
        self._disputes = disputes
        self._uow = uow

    async def execute(
        self,
        *,
        job_id: uuid.UUID,
        worker_id: uuid.UUID,
        response: str,
        before_photo_url: str | None,
        after_photo_url: str | None,
    ) -> Dispute:
        job = await self._jobs.get_for_update(job_id)
        if job is None:
            raise NotFoundError("Job not found")

        if job.worker_id != worker_id:
            raise ForbiddenError("Not permitted to respond to this dispute")

        if job.status != JobStatusEnum.DISPUTED:
            raise ConflictError("Job is not currently disputed")

        dispute = await self._disputes.get_latest_open(job.id)
        if dispute is None:
            raise NotFoundError("No open dispute for this job")

        dispute.worker_response = response
        dispute.before_photo_url = before_photo_url
        dispute.after_photo_url = after_photo_url
        dispute.status = DisputeStatusEnum.RESOLVED_RETURN_VISIT
        dispute.responded_at = utcnow()
        await self._disputes.save(dispute)

        job.status = JobStatusEnum.IN_PROGRESS
        await self._jobs.save(job)

        await self._uow.commit()
        return dispute


class ListOpenDisputesUseCase:
    def __init__(self, disputes: DisputeRepository) -> None:
        self._disputes = disputes

    async def execute(self, *, limit: int, offset: int) -> Sequence[OpenDispute]:
        return await self._disputes.list_open(limit=limit, offset=offset)


class CloseDisputeUseCase:
    """Staff settle a dispute by phone when the worker hasn't answered in the app
    (ADR-014). The outcome is the usual one: a return visit. The job goes back to
    IN_PROGRESS and no money moves; the client still signs off at the end."""

    def __init__(self, jobs: JobRepository, disputes: DisputeRepository, uow: UnitOfWork) -> None:
        self._jobs = jobs
        self._disputes = disputes
        self._uow = uow

    async def execute(self, *, dispute_id: uuid.UUID, staff_id: uuid.UUID, note: str) -> None:
        job_id = await self._disputes.close_by_staff(
            dispute_id, staff_id=staff_id, note=note, closed_at=utcnow()
        )
        if job_id is None:
            raise ConflictError("This dispute is already closed.")
        job = await self._jobs.get_for_update(job_id)
        if job is not None and job.status == JobStatusEnum.DISPUTED:
            job.status = JobStatusEnum.IN_PROGRESS
            await self._jobs.save(job)
        await self._uow.commit()


class ListJobDisputesUseCase:
    def __init__(self, jobs: JobRepository, disputes: DisputeRepository) -> None:
        self._jobs = jobs
        self._disputes = disputes

    async def execute(
        self,
        job_id: uuid.UUID,
        current_user_id: uuid.UUID,
        current_user_role: RoleEnum,
        *,
        limit: int,
        offset: int,
    ) -> Sequence[Dispute]:
        job = await self._jobs.get(job_id)
        if job is None:
            raise NotFoundError("Job not found")
        require_job_party(job, current_user_id, current_user_role)
        return await self._disputes.list_by_job(job_id, limit=limit, offset=offset)


class CloseJobByStaffUseCase:
    """Staff end a job nobody can finish, for example because the client is
    frozen (ADR-014). The worker is free for new work, and nobody signed it off,
    so no commission is charged. Either side can still report the other."""

    def __init__(
        self, jobs: JobRepository, recompute_standing: RecomputeStandingUseCase, uow: UnitOfWork
    ) -> None:
        self._jobs = jobs
        self._recompute_standing = recompute_standing
        self._uow = uow

    async def execute(self, job_id: uuid.UUID, *, staff_id: uuid.UUID, note: str) -> None:
        worker_id = await self._jobs.close_by_staff(
            job_id, staff_id=staff_id, note=note, closed_at=utcnow()
        )
        if worker_id is None:
            raise ConflictError("This job isn't under way any more.")
        await self._recompute_standing.execute(worker_id)
        await self._uow.commit()
