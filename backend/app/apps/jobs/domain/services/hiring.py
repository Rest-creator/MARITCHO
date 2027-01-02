import uuid
from decimal import Decimal

from app.apps.accounts.domain.repositories import PersonRepository
from app.apps.jobs.domain.eligibility import (
    EligibilityAction,
    audit_eligibility_denial,
    evaluate_job_eligibility,
    missing_check_eligibility,
    own_job_eligibility,
    trade_label,
)
from app.apps.jobs.domain.entities import (
    Job,
    JobOffer,
    JobStatusEnum,
)
from app.apps.jobs.domain.repositories import (
    JobOfferRepository,
    JobRepository,
    LedgerEntryRepository,
    RecordEntryRepository,
)
from app.apps.workers.domain.services import RecomputeStandingUseCase
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationConflictError,
)
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import (
    CurrencyEnum,
    LedgerEntryTypeEnum,
    RoleEnum,
)
from app.shared_kernel.ports import (
    BlockPort,
    CommissionPort,
    WorkerMatchingProfilePort,
)
from app.shared_kernel.unit_of_work import UnitOfWork
from app.shared_kernel.work import WorkRef


class SubmitJobOfferUseCase:
    """A worker (not yet booked) attaches their own price + availability to
    a job that's still open (REQUESTED/MATCHED) — the hybrid matching
    extension. Resubmitting revises the existing offer (upsert)."""

    def __init__(
        self,
        jobs: JobRepository,
        worker_profiles: WorkerMatchingProfilePort,
        offers: JobOfferRepository,
        commission: CommissionPort,
        blocks: BlockPort,
        uow: UnitOfWork,
    ) -> None:
        self._jobs = jobs
        self._blocks = blocks
        self._worker_profiles = worker_profiles
        self._offers = offers
        self._commission = commission
        self._uow = uow

    async def execute(
        self,
        *,
        job_id: uuid.UUID,
        worker_id: uuid.UUID,
        quoted_amount: Decimal,
        availability_note: str | None,
    ) -> JobOffer:
        # Held, so a double tap revises the offer, and nobody is hired meanwhile.
        job = await self._jobs.get_for_update(job_id)
        if job is None:
            raise NotFoundError("Job not found")

        if job.status not in (JobStatusEnum.REQUESTED, JobStatusEnum.MATCHED):
            raise ConflictError("Job is no longer open for offers")
        # Lists already hide it; a shared link still leads here.
        if await self._jobs.is_client_frozen(
            job
        ) or job.buyer_id in await self._blocks.blocked_with(worker_id):
            raise ConflictError("Job is no longer open for offers")

        skills = await self._worker_profiles.get_skills_for_worker(worker_id)
        eligibility = own_job_eligibility(
            job_trade=job.trade, buyer_id=job.buyer_id, worker_id=worker_id
        ) or evaluate_job_eligibility(
            job_trade=job.trade,
            problem_description=job.problem_description or "",
            worker_skills=skills,
        )
        if eligibility.is_eligible:
            checks = await self._worker_profiles.get_passed_checks({worker_id})
            eligibility = (
                missing_check_eligibility(
                    job_trade=job.trade,
                    required_check=job.required_check,
                    passed_checks=checks.get(worker_id, set()),
                )
                or eligibility
            )
        if not eligibility.is_eligible:
            audit_eligibility_denial(
                action=EligibilityAction.OFFER,
                worker_id=worker_id,
                job_id=job_id,
                eligibility=eligibility,
                worker_skills=skills,
            )
            raise ValidationConflictError(eligibility.reason)

        if await self._jobs.is_worker_busy(worker_id):
            raise ConflictError("You are already committed to another active job")

        if await self._commission.get_blocked_ids({worker_id}):
            raise ConflictError(
                "Pay the commission you owe Maritcho to take new jobs. "
                "Your Account page shows how much and where to pay."
            )

        offer = await self._offers.upsert(
            job_id=job_id,
            worker_id=worker_id,
            quoted_amount=quoted_amount,
            availability_note=availability_note,
        )
        await self._uow.commit()
        return offer


class BookJobUseCase:
    """Book a worker for a matched job and reveal the address. Client and worker
    pay each other directly (ADR-016), so no money is asked for here.

    The chosen worker must be a registered WORKER with a skill in this
    job's trade and not already tied to another active job.
    """

    def __init__(
        self,
        jobs: JobRepository,
        persons: PersonRepository,
        worker_profiles: WorkerMatchingProfilePort,
        commission: CommissionPort,
        blocks: BlockPort,
        uow: UnitOfWork,
    ) -> None:
        self._jobs = jobs
        self._blocks = blocks
        self._persons = persons
        self._worker_profiles = worker_profiles
        self._commission = commission
        self._uow = uow

    async def execute(
        self,
        *,
        job_id: uuid.UUID,
        buyer_id: uuid.UUID,
        worker_id: uuid.UUID,
        currency: CurrencyEnum,
    ) -> Job:
        job = await self._jobs.get_for_update(job_id)
        if job is None:
            raise NotFoundError("Job not found")

        if job.buyer_id != buyer_id:
            raise ForbiddenError("Not permitted to book this job")

        if worker_id == buyer_id:
            raise ValidationConflictError("You posted this job, so you can't take it up yourself.")

        if job.status != JobStatusEnum.MATCHED:
            raise ConflictError("Job must be MATCHED before it can be booked")

        # Held, so two clients can't hire the same worker at the same moment.
        worker = await self._persons.get_for_update(worker_id)
        # Capability, not mode: someone who also hires can still be booked.
        if worker is None or not worker.acts_as(RoleEnum.WORKER):
            raise ValidationConflictError("worker_id does not refer to a registered worker")
        # The client isn't told that it's about money the worker owes, or a block.
        if (
            worker.is_frozen
            or await self._commission.get_blocked_ids({worker_id})
            or worker_id in await self._blocks.blocked_with(buyer_id)
        ):
            raise ConflictError("This worker isn't available right now. Choose someone else.")

        skills = await self._worker_profiles.get_skills_for_worker(worker_id)
        eligibility = evaluate_job_eligibility(
            job_trade=job.trade,
            problem_description=job.problem_description or "",
            worker_skills=skills,
        )
        if not eligibility.is_eligible:
            audit_eligibility_denial(
                action=EligibilityAction.BOOK,
                worker_id=worker_id,
                job_id=job_id,
                eligibility=eligibility,
                worker_skills=skills,
            )
            raise ValidationConflictError(
                f"This worker doesn't list {trade_label(job.trade)} among their skills. "
                "Choose a worker who does."
            )
        checks = await self._worker_profiles.get_passed_checks({worker_id})
        if missing_check_eligibility(
            job_trade=job.trade,
            required_check=job.required_check,
            passed_checks=checks.get(worker_id, set()),
        ):
            raise ValidationConflictError(
                "This worker doesn't have the check you asked for. Choose someone else, or "
                "edit the job to open it to everyone."
            )

        if await self._jobs.is_worker_busy(worker_id):
            raise ConflictError("Worker is already committed to another active job")

        job.worker_id = worker_id
        job.status = JobStatusEnum.BOOKED
        job.currency = currency
        job.commission_percent = await self._commission.percent_for_new_work(currency)
        await self._jobs.save(job)
        await self._uow.commit()
        return job


class SubmitQuoteUseCase:
    """The assigned worker submits their on-site price assessment.

    Records the agreed price and moves the job into IN_PROGRESS.
    """

    def __init__(self, jobs: JobRepository, ledger: LedgerEntryRepository, uow: UnitOfWork) -> None:
        self._jobs = jobs
        self._ledger = ledger
        self._uow = uow

    async def execute(
        self,
        *,
        job_id: uuid.UUID,
        worker_id: uuid.UUID,
        labor_amount: Decimal,
        materials_amount: Decimal,
    ) -> Job:
        job = await self._jobs.get_for_update(job_id)
        if job is None:
            raise NotFoundError("Job not found")

        if job.worker_id != worker_id:
            raise ForbiddenError("Not permitted to submit a quote for this job")

        if job.status != JobStatusEnum.BOOKED:
            raise ConflictError("Job must be BOOKED before a quote can be submitted")

        quote_amount = labor_amount + materials_amount
        assert job.currency is not None, "BOOKED implies a currency was set"
        job.labor_amount = labor_amount
        job.materials_amount = materials_amount
        job.quote_amount = quote_amount
        job.status = JobStatusEnum.IN_PROGRESS
        await self._jobs.save(job)
        await self._ledger.add(
            job_id=job.id,
            amount=quote_amount,
            entry_type=LedgerEntryTypeEnum.BALANCE_COMMITTED,
            currency=job.currency,
        )
        await self._uow.commit()
        return job


class CompleteJobUseCase:
    """Buyer signs off: writes the immutable record entry. RELEASED records the
    price the client signed for; they pay the worker themselves (ADR-016). The
    worker then owes Maritcho the commission agreed at hire (ADR-017)."""

    def __init__(
        self,
        jobs: JobRepository,
        records: RecordEntryRepository,
        ledger: LedgerEntryRepository,
        recompute_standing: RecomputeStandingUseCase,
        commission: CommissionPort,
        uow: UnitOfWork,
    ) -> None:
        self._jobs = jobs
        self._records = records
        self._ledger = ledger
        self._recompute_standing = recompute_standing
        self._commission = commission
        self._uow = uow

    async def execute(
        self,
        *,
        job_id: uuid.UUID,
        buyer_id: uuid.UUID,
        what_was_done: str,
        client_words: str | None,
        before_photo_url: str | None,
        after_photo_url: str | None,
    ) -> Job:
        job = await self._jobs.get_for_update(job_id)
        if job is None:
            raise NotFoundError("Job not found")

        if job.buyer_id != buyer_id:
            raise ForbiddenError("Not permitted to complete this job")

        if job.status != JobStatusEnum.IN_PROGRESS:
            raise ConflictError("Job must be IN_PROGRESS before it can be completed")

        assert job.worker_id is not None, "IN_PROGRESS implies a booked worker"
        await self._records.add(
            job_id=job.id,
            worker_id=job.worker_id,
            what_was_done=what_was_done,
            client_words=client_words,
            before_photo_url=before_photo_url,
            after_photo_url=after_photo_url,
            signed_off_at=utcnow(),
        )
        assert job.currency is not None, "IN_PROGRESS implies a currency was set"
        assert job.quote_amount is not None, "IN_PROGRESS implies a quote was submitted"
        await self._ledger.add(
            job_id=job.id,
            amount=job.quote_amount,
            entry_type=LedgerEntryTypeEnum.RELEASED,
            currency=job.currency,
        )
        await self._commission.charge(
            work=WorkRef(job_id=job.id),
            worker_id=job.worker_id,
            price=job.quote_amount,
            percent=job.commission_percent,
        )
        job.status = JobStatusEnum.COMPLETED
        await self._jobs.save(job)
        await self._recompute_standing.execute(job.worker_id)
        await self._uow.commit()
        return job
