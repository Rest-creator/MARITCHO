import uuid
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.apps.accounts.infrastructure.models import PersonModel
from app.apps.jobs.domain.entities import (
    JOB_BUSY_STATUSES,
    JOB_UNDER_WAY_STATUSES,
    Dispute,
    DisputeStatusEnum,
    Job,
    JobOffer,
    JobStatusEnum,
    LedgerEntry,
    OpenDispute,
    RecordEntry,
)
from app.apps.jobs.domain.repositories import (
    DisputeRepository,
    JobOfferRepository,
    JobRepository,
    LedgerEntryRepository,
    RecordEntryRepository,
)
from app.apps.jobs.infrastructure.models import (
    DisputeModel,
    JobModel,
    JobOfferModel,
    LedgerEntryModel,
    RecordEntryModel,
)
from app.shared_kernel.embeddings import embed_text
from app.shared_kernel.enums import (
    CurrencyEnum,
    LedgerEntryTypeEnum,
    NeededByEnum,
    PricingModeEnum,
    TradeEnum,
    WorkerCheckEnum,
)
from app.shared_kernel.ports import WorkerAvailabilityPort

# A frozen account's open jobs stay on record but aren't offered to workers (ADR-014).
_BUYER_NOT_FROZEN = JobModel.buyer_id.not_in(
    select(PersonModel.id).where(PersonModel.frozen_at.is_not(None))
)


def _job_to_entity(model: JobModel) -> Job:
    return Job(
        id=model.id,
        buyer_id=model.buyer_id,
        worker_id=model.worker_id,
        status=model.status,
        trade=model.trade,
        suburb=model.suburb,
        address=model.address,
        landmark_narrative=model.landmark_narrative,
        latitude=model.latitude,
        longitude=model.longitude,
        problem_description=model.problem_description,
        problem_photo_url=model.problem_photo_url,
        budget_amount=model.budget_amount,
        currency=model.currency,
        labor_amount=model.labor_amount,
        materials_amount=model.materials_amount,
        quote_amount=model.quote_amount,
        needed_by=model.needed_by,
        pricing_mode=model.pricing_mode or PricingModeEnum.NEGOTIABLE,
        required_check=model.required_check,
        commission_percent=model.commission_percent,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _ledger_entry_to_entity(model: LedgerEntryModel) -> LedgerEntry:
    return LedgerEntry(
        id=model.id,
        job_id=model.job_id,
        amount=model.amount,
        entry_type=model.entry_type,
        currency=model.currency,
        external_reference=model.external_reference,
        created_at=model.created_at,
    )


def _dispute_to_entity(model: DisputeModel) -> Dispute:
    return Dispute(
        id=model.id,
        job_id=model.job_id,
        raised_by_id=model.raised_by_id,
        reason=model.reason,
        status=model.status,
        worker_response=model.worker_response,
        before_photo_url=model.before_photo_url,
        after_photo_url=model.after_photo_url,
        created_at=model.created_at,
        responded_at=model.responded_at,
    )


def _record_entry_to_entity(model: RecordEntryModel) -> RecordEntry:
    return RecordEntry(
        id=model.id,
        job_id=model.job_id,
        worker_id=model.worker_id,
        what_was_done=model.what_was_done,
        client_words=model.client_words,
        before_photo_url=model.before_photo_url,
        after_photo_url=model.after_photo_url,
        signed_off_at=model.signed_off_at,
    )


def _job_offer_to_entity(model: JobOfferModel) -> JobOffer:
    return JobOffer(
        id=model.id,
        job_id=model.job_id,
        worker_id=model.worker_id,
        quoted_amount=model.quoted_amount,
        availability_note=model.availability_note,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


class SqlAlchemyJobRepository(JobRepository, WorkerAvailabilityPort):
    """Implements both the app's own repository interface and the
    shared_kernel WorkerAvailabilityPort other apps consume (ADR-007)."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create(
        self,
        *,
        buyer_id: uuid.UUID,
        trade: TradeEnum,
        suburb: str,
        address: str,
        landmark_narrative: str | None,
        latitude: Decimal | None,
        longitude: Decimal | None,
        problem_description: str | None,
        problem_photo_url: str | None,
        budget_amount: Decimal | None,
        needed_by: NeededByEnum = NeededByEnum.FLEXIBLE,
        pricing_mode: PricingModeEnum = PricingModeEnum.NEGOTIABLE,
        required_check: WorkerCheckEnum | None = None,
    ) -> Job:
        embedding = embed_text(problem_description, trade=trade, suburb=suburb)
        model = JobModel(
            buyer_id=buyer_id,
            status=JobStatusEnum.REQUESTED,
            trade=trade,
            suburb=suburb,
            address=address,
            landmark_narrative=landmark_narrative,
            latitude=latitude,
            longitude=longitude,
            problem_description=problem_description,
            problem_embedding=embedding,
            problem_photo_url=problem_photo_url,
            budget_amount=budget_amount,
            needed_by=needed_by,
            pricing_mode=pricing_mode,
            required_check=required_check,
        )
        self._db.add(model)
        await self._db.flush()
        await self._db.refresh(model)
        return _job_to_entity(model)

    async def get(self, job_id: uuid.UUID) -> Job | None:
        model = await self._db.get(JobModel, job_id)
        return _job_to_entity(model) if model else None

    async def close_by_staff(
        self, job_id: uuid.UUID, *, staff_id: uuid.UUID, note: str, closed_at: datetime
    ) -> uuid.UUID | None:
        worker_id: uuid.UUID | None = await self._db.scalar(
            update(JobModel)
            .where(JobModel.id == job_id, JobModel.status.in_(JOB_UNDER_WAY_STATUSES))
            .values(
                status=JobStatusEnum.CANCELLED,
                closed_by_id=staff_id,
                closed_at=closed_at,
                staff_note=note,
            )
            .returning(JobModel.worker_id)
        )
        if worker_id is not None:
            await self._db.execute(
                update(DisputeModel)
                .where(DisputeModel.job_id == job_id, DisputeModel.status == DisputeStatusEnum.OPEN)
                .values(
                    status=DisputeStatusEnum.RESOLVED_RETURN_VISIT,
                    closed_by_id=staff_id,
                    closed_at=closed_at,
                    staff_note=note,
                )
            )
        return worker_id

    async def is_client_frozen(self, job: Job) -> bool:
        frozen_at = await self._db.scalar(
            select(PersonModel.frozen_at).where(PersonModel.id == job.buyer_id)
        )
        return frozen_at is not None

    async def get_for_update(self, job_id: uuid.UUID) -> Job | None:
        model = await self._db.scalar(
            select(JobModel)
            .where(JobModel.id == job_id)
            .with_for_update(key_share=True)
            .execution_options(populate_existing=True)
        )
        return _job_to_entity(model) if model else None

    async def save(self, job: Job) -> None:
        model = await self._db.get(JobModel, job.id)
        if model is None:
            return
        description_or_trade_changed = (
            model.problem_description != job.problem_description
            or model.trade != job.trade
            or model.suburb != job.suburb
        )
        model.worker_id = job.worker_id
        model.status = job.status
        model.trade = job.trade
        model.suburb = job.suburb
        model.address = job.address
        model.landmark_narrative = job.landmark_narrative
        model.latitude = job.latitude
        model.longitude = job.longitude
        model.problem_description = job.problem_description
        model.problem_photo_url = job.problem_photo_url
        model.budget_amount = job.budget_amount
        model.needed_by = job.needed_by
        model.pricing_mode = job.pricing_mode
        model.required_check = job.required_check
        model.commission_percent = job.commission_percent
        if description_or_trade_changed:
            model.problem_embedding = embed_text(
                job.problem_description, trade=job.trade, suburb=job.suburb
            )
        model.currency = job.currency
        model.labor_amount = job.labor_amount
        model.materials_amount = job.materials_amount
        model.quote_amount = job.quote_amount
        await self._db.flush()

    async def is_worker_busy(self, worker_id: uuid.UUID) -> bool:
        result = await self._db.execute(
            select(JobModel.id)
            .where(JobModel.worker_id == worker_id, JobModel.status.in_(JOB_BUSY_STATUSES))
            .limit(1)
        )
        return result.first() is not None

    async def get_busy_worker_ids(self, worker_ids: set[uuid.UUID]) -> set[uuid.UUID]:
        if not worker_ids:
            return set()
        result = await self._db.execute(
            select(JobModel.worker_id.distinct()).where(
                JobModel.worker_id.in_(worker_ids), JobModel.status.in_(JOB_BUSY_STATUSES)
            )
        )
        return {worker_id for worker_id in result.scalars().all() if worker_id is not None}

    async def is_worker_disputed(self, worker_id: uuid.UUID) -> bool:
        result = await self._db.execute(
            select(JobModel.id)
            .where(JobModel.worker_id == worker_id, JobModel.status == JobStatusEnum.DISPUTED)
            .limit(1)
        )
        return result.first() is not None

    async def list_open_for_trade(self, trade: TradeEnum) -> Sequence[Job]:
        result = await self._db.execute(
            select(JobModel)
            .where(
                JobModel.trade == trade,
                JobModel.status.in_((JobStatusEnum.REQUESTED, JobStatusEnum.MATCHED)),
                _BUYER_NOT_FROZEN,
            )
            .order_by(JobModel.created_at.desc())
        )
        return [_job_to_entity(model) for model in result.scalars().all()]

    async def search_open_by_vector(
        self,
        query_embedding: Sequence[float],
        *,
        trades: Sequence[TradeEnum] | None = None,
        suburb: str | None = None,
        limit: int = 20,
    ) -> Sequence[tuple[Job, float]]:
        distance_expr = JobModel.problem_embedding.cosine_distance(list(query_embedding))
        stmt = select(JobModel, distance_expr.label("cosine_distance")).where(
            JobModel.status.in_((JobStatusEnum.REQUESTED, JobStatusEnum.MATCHED)),
            JobModel.problem_embedding.is_not(None),
            _BUYER_NOT_FROZEN,
        )
        if trades:
            stmt = stmt.where(JobModel.trade.in_(list(trades)))
        if suburb:
            stmt = stmt.where(JobModel.suburb == suburb)
        stmt = stmt.order_by(distance_expr.asc(), JobModel.created_at.desc()).limit(limit)
        result = await self._db.execute(stmt)
        rows: list[tuple[Job, float]] = []
        for model, distance in result.all():
            similarity = max(0.0, min(1.0, round(1.0 - float(distance or 0.0), 4)))
            rows.append((_job_to_entity(model), similarity))
        return rows

    async def list_by_buyer(self, buyer_id: uuid.UUID, *, limit: int, offset: int) -> Sequence[Job]:
        result = await self._db.execute(
            select(JobModel)
            .where(JobModel.buyer_id == buyer_id)
            .order_by(JobModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [_job_to_entity(model) for model in result.scalars().all()]

    async def list_by_worker(
        self, worker_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[Job]:
        result = await self._db.execute(
            select(JobModel)
            .where(JobModel.worker_id == worker_id)
            .order_by(JobModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [_job_to_entity(model) for model in result.scalars().all()]

    async def get_many(self, job_ids: set[uuid.UUID]) -> dict[uuid.UUID, Job]:
        if not job_ids:
            return {}
        result = await self._db.execute(select(JobModel).where(JobModel.id.in_(job_ids)))
        return {model.id: _job_to_entity(model) for model in result.scalars().all()}


class SqlAlchemyLedgerEntryRepository(LedgerEntryRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(
        self,
        *,
        job_id: uuid.UUID,
        amount: Decimal,
        entry_type: LedgerEntryTypeEnum,
        currency: CurrencyEnum,
        external_reference: str | None = None,
    ) -> LedgerEntry:
        model = LedgerEntryModel(
            job_id=job_id,
            amount=amount,
            entry_type=entry_type,
            currency=currency,
            external_reference=external_reference,
        )
        self._db.add(model)
        await self._db.flush()
        return _ledger_entry_to_entity(model)

    async def list_by_job(
        self, job_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[LedgerEntry]:
        result = await self._db.execute(
            select(LedgerEntryModel)
            .where(LedgerEntryModel.job_id == job_id)
            .order_by(LedgerEntryModel.created_at)
            .limit(limit)
            .offset(offset)
        )
        return [_ledger_entry_to_entity(model) for model in result.scalars().all()]


class SqlAlchemyDisputeRepository(DisputeRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(self, *, job_id: uuid.UUID, raised_by_id: uuid.UUID, reason: str) -> Dispute:
        model = DisputeModel(
            job_id=job_id,
            raised_by_id=raised_by_id,
            reason=reason,
            status=DisputeStatusEnum.OPEN,
        )
        self._db.add(model)
        await self._db.flush()
        return _dispute_to_entity(model)

    async def get_latest_open(self, job_id: uuid.UUID) -> Dispute | None:
        result = await self._db.execute(
            select(DisputeModel)
            .where(DisputeModel.job_id == job_id, DisputeModel.status == DisputeStatusEnum.OPEN)
            .order_by(DisputeModel.created_at.desc())
        )
        model = result.scalars().first()
        return _dispute_to_entity(model) if model else None

    async def save(self, dispute: Dispute) -> None:
        model = await self._db.get(DisputeModel, dispute.id)
        if model is None:
            return
        model.worker_response = dispute.worker_response
        model.before_photo_url = dispute.before_photo_url
        model.after_photo_url = dispute.after_photo_url
        model.status = dispute.status
        model.responded_at = dispute.responded_at
        await self._db.flush()

    async def list_by_job(self, job_id: uuid.UUID, *, limit: int, offset: int) -> Sequence[Dispute]:
        result = await self._db.execute(
            select(DisputeModel)
            .where(DisputeModel.job_id == job_id)
            .order_by(DisputeModel.created_at)
            .limit(limit)
            .offset(offset)
        )
        return [_dispute_to_entity(model) for model in result.scalars().all()]

    async def list_open(self, *, limit: int, offset: int) -> Sequence[OpenDispute]:
        client, worker = aliased(PersonModel), aliased(PersonModel)
        rows = await self._db.execute(
            select(DisputeModel, JobModel, client, worker)
            .join(JobModel, JobModel.id == DisputeModel.job_id)
            .join(client, client.id == JobModel.buyer_id)
            .join(worker, worker.id == JobModel.worker_id)
            .where(DisputeModel.status == DisputeStatusEnum.OPEN)
            .order_by(DisputeModel.created_at, DisputeModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [
            OpenDispute(
                id=dispute.id,
                job_id=job.id,
                trade=job.trade,
                suburb=job.suburb,
                reason=dispute.reason,
                created_at=dispute.created_at,
                quote_amount=job.quote_amount,
                currency=job.currency,
                client_id=client_row.id,
                client_name=client_row.display_name,
                client_phone=client_row.phone,
                worker_id=worker_row.id,
                worker_name=worker_row.display_name,
                worker_phone=worker_row.phone,
            )
            for dispute, job, client_row, worker_row in rows.all()
        ]

    async def close_by_staff(
        self, dispute_id: uuid.UUID, *, staff_id: uuid.UUID, note: str, closed_at: datetime
    ) -> uuid.UUID | None:
        # The job first, as the worker's answer does; the other way round they deadlock.
        await self._db.scalar(
            select(JobModel.id)
            .join(DisputeModel, DisputeModel.job_id == JobModel.id)
            .where(DisputeModel.id == dispute_id)
            .with_for_update(of=JobModel, key_share=True)
        )
        job_id: uuid.UUID | None = await self._db.scalar(
            update(DisputeModel)
            .where(DisputeModel.id == dispute_id, DisputeModel.status == DisputeStatusEnum.OPEN)
            .values(
                status=DisputeStatusEnum.RESOLVED_RETURN_VISIT,
                closed_by_id=staff_id,
                closed_at=closed_at,
                staff_note=note,
            )
            .returning(DisputeModel.job_id)
        )
        return job_id


class SqlAlchemyRecordEntryRepository(RecordEntryRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(
        self,
        *,
        job_id: uuid.UUID,
        worker_id: uuid.UUID,
        what_was_done: str,
        client_words: str | None,
        before_photo_url: str | None,
        after_photo_url: str | None,
        signed_off_at: datetime,
    ) -> RecordEntry:
        model = RecordEntryModel(
            job_id=job_id,
            worker_id=worker_id,
            what_was_done=what_was_done,
            client_words=client_words,
            before_photo_url=before_photo_url,
            after_photo_url=after_photo_url,
            signed_off_at=signed_off_at,
        )
        self._db.add(model)
        await self._db.flush()
        return _record_entry_to_entity(model)

    async def get_by_job(self, job_id: uuid.UUID) -> RecordEntry | None:
        result = await self._db.execute(
            select(RecordEntryModel).where(RecordEntryModel.job_id == job_id)
        )
        model = result.scalars().first()
        return _record_entry_to_entity(model) if model else None


class SqlAlchemyJobOfferRepository(JobOfferRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def upsert(
        self,
        *,
        job_id: uuid.UUID,
        worker_id: uuid.UUID,
        quoted_amount: Decimal,
        availability_note: str | None,
    ) -> JobOffer:
        result = await self._db.execute(
            select(JobOfferModel).where(
                JobOfferModel.job_id == job_id, JobOfferModel.worker_id == worker_id
            )
        )
        model = result.scalars().first()
        if model is None:
            model = JobOfferModel(job_id=job_id, worker_id=worker_id)
            self._db.add(model)
        model.quoted_amount = quoted_amount
        model.availability_note = availability_note
        await self._db.flush()
        return _job_offer_to_entity(model)

    async def get(self, job_id: uuid.UUID, worker_id: uuid.UUID) -> JobOffer | None:
        result = await self._db.execute(
            select(JobOfferModel).where(
                JobOfferModel.job_id == job_id, JobOfferModel.worker_id == worker_id
            )
        )
        model = result.scalars().first()
        return _job_offer_to_entity(model) if model else None

    async def get_for_job(self, job_id: uuid.UUID) -> dict[uuid.UUID, JobOffer]:
        result = await self._db.execute(select(JobOfferModel).where(JobOfferModel.job_id == job_id))
        return {model.worker_id: _job_offer_to_entity(model) for model in result.scalars().all()}

    async def count_for_jobs(self, job_ids: set[uuid.UUID]) -> dict[uuid.UUID, int]:
        if not job_ids:
            return {}
        result = await self._db.execute(
            select(JobOfferModel.job_id, func.count())
            .where(JobOfferModel.job_id.in_(job_ids))
            .group_by(JobOfferModel.job_id)
        )
        return dict(result.tuples().all())

    async def list_by_worker(self, worker_id: uuid.UUID) -> Sequence[JobOffer]:
        result = await self._db.execute(
            select(JobOfferModel)
            .where(JobOfferModel.worker_id == worker_id)
            .order_by(JobOfferModel.created_at.desc())
        )
        return [_job_offer_to_entity(model) for model in result.scalars().all()]
