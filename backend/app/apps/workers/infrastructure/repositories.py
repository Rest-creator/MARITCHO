import uuid
from collections import defaultdict
from collections.abc import Sequence
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import desc, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.infrastructure.models import PersonModel, person_can_act_as
from app.apps.accounts.infrastructure.repositories import person_from_model
from app.apps.jobs.infrastructure.models import JobModel, RecordEntryModel
from app.apps.media.models import MediaFileModel
from app.apps.reviews.infrastructure.repositories import worker_rating_stats
from app.apps.workers.domain.entities import (
    PendingVettingDocument,
    ServiceArea,
    Skill,
    Standing,
    WorkerDirectoryItem,
    WorkerPublicProfile,
    WorkerReference,
    WorkerVetting,
    WorkerVouch,
    WorkerWorkPhoto,
    WorkerWorkRecord,
    is_police_clearance_current,
)
from app.apps.workers.domain.repositories import (
    MediaOwnershipRepository,
    ServiceAreaRepository,
    SkillRepository,
    StandingRepository,
    WorkerDirectoryRepository,
    WorkerReferenceRepository,
    WorkerVettingRepository,
    WorkerVouchRepository,
    WorkerWorkPhotoRepository,
)
from app.apps.workers.infrastructure.models import (
    ServiceAreaModel,
    SkillModel,
    StandingModel,
    WorkerReferenceModel,
    WorkerVettingModel,
    WorkerVouchModel,
    WorkerWorkPhotoModel,
)
from app.core.exceptions import IntegrityConflictError
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import GradeEnum, RoleEnum, TradeEnum, VerificationStatusEnum

_DEFAULT_ON_TIME_RATE = Decimal("100.00")
_DEFAULT_DISPUTE_RATE = Decimal("0.00")
_DEFAULT_FILL_RATE = Decimal("0.00")


def _skill_to_entity(model: SkillModel) -> Skill:
    return Skill(
        id=model.id, worker_id=model.worker_id, trade=model.trade,
        grade=model.grade, proof_url=model.proof_url,
    )


def _service_area_to_entity(model: ServiceAreaModel) -> ServiceArea:
    return ServiceArea(
        id=model.id, worker_id=model.worker_id, suburb=model.suburb,
        travel_means=model.travel_means,
    )


def _standing_to_entity(model: StandingModel) -> Standing:
    return Standing(
        worker_id=model.worker_id, grade=model.grade, on_time_rate=model.on_time_rate,
        dispute_rate=model.dispute_rate, fill_rate=model.fill_rate,
        jobs_completed=model.jobs_completed,
    )


def _vetting_to_entity(model: WorkerVettingModel) -> WorkerVetting:
    return WorkerVetting(
        worker_id=model.worker_id,
        id_photo_url=model.id_photo_url,
        id_submitted_at=model.id_submitted_at,
        police_clearance_url=model.police_clearance_url,
        police_clearance_submitted_at=model.police_clearance_submitted_at,
        id_status=model.id_status,
        id_reviewed_at=model.id_reviewed_at,
        id_reviewed_by=model.id_reviewed_by,
        id_rejection_reason=model.id_rejection_reason,
        id_verified_name=model.id_verified_name,
        police_clearance_status=model.police_clearance_status,
        police_clearance_reviewed_at=model.police_clearance_reviewed_at,
        police_clearance_reviewed_by=model.police_clearance_reviewed_by,
        police_clearance_rejection_reason=model.police_clearance_rejection_reason,
        police_clearance_issued_on=model.police_clearance_issued_on,
        police_clearance_expires_on=model.police_clearance_expires_on,
    )


def _is_police_cleared(model: WorkerVettingModel | None) -> bool:
    if model is None:
        return False
    return is_police_clearance_current(
        model.police_clearance_status, model.police_clearance_expires_on, utcnow().date()
    )


def _reference_to_entity(model: WorkerReferenceModel) -> WorkerReference:
    return WorkerReference(
        id=model.id, worker_id=model.worker_id, name=model.name, phone=model.phone,
        created_at=model.created_at,
    )


def _work_photo_to_entity(model: WorkerWorkPhotoModel) -> WorkerWorkPhoto:
    return WorkerWorkPhoto(
        id=model.id,
        worker_id=model.worker_id,
        media_id=model.media_id,
        created_at=model.created_at,
    )


def _vouch_to_entity(model: WorkerVouchModel) -> WorkerVouch:
    return WorkerVouch(
        id=model.id, worker_id=model.worker_id, voucher_id=model.voucher_id,
        created_at=model.created_at,
    )


class SqlAlchemySkillRepository(SkillRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(self, *, worker_id: uuid.UUID, trade: TradeEnum, proof_url: str | None) -> Skill:
        model = SkillModel(worker_id=worker_id, trade=trade, proof_url=proof_url)
        self._db.add(model)
        try:
            await self._db.flush()
        except IntegrityError as exc:
            await self._db.rollback()
            raise IntegrityConflictError(str(exc)) from exc
        return _skill_to_entity(model)

    async def list_by_worker(
        self, worker_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[Skill]:
        result = await self._db.execute(
            select(SkillModel)
            .where(SkillModel.worker_id == worker_id)
            .order_by(SkillModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [_skill_to_entity(model) for model in result.scalars().all()]


class SqlAlchemyServiceAreaRepository(ServiceAreaRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(
        self, *, worker_id: uuid.UUID, suburb: str, travel_means: str | None
    ) -> ServiceArea:
        model = ServiceAreaModel(worker_id=worker_id, suburb=suburb, travel_means=travel_means)
        self._db.add(model)
        try:
            await self._db.flush()
        except IntegrityError as exc:
            await self._db.rollback()
            raise IntegrityConflictError(str(exc)) from exc
        return _service_area_to_entity(model)

    async def list_by_worker(
        self, worker_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[ServiceArea]:
        result = await self._db.execute(
            select(ServiceAreaModel)
            .where(ServiceAreaModel.worker_id == worker_id)
            .order_by(ServiceAreaModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [_service_area_to_entity(model) for model in result.scalars().all()]


class SqlAlchemyStandingRepository(StandingRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get(self, worker_id: uuid.UUID) -> Standing | None:
        model = await self._db.get(StandingModel, worker_id)
        return _standing_to_entity(model) if model else None

    async def ensure(self, worker_id: uuid.UUID) -> None:
        model = await self._db.get(StandingModel, worker_id)
        if model is None:
            self._db.add(StandingModel(worker_id=worker_id))

    async def save(self, standing: Standing) -> None:
        model = await self._db.get(StandingModel, standing.worker_id)
        if model is None:
            return
        model.grade = standing.grade
        model.on_time_rate = standing.on_time_rate
        model.dispute_rate = standing.dispute_rate
        model.fill_rate = standing.fill_rate
        model.jobs_completed = standing.jobs_completed
        await self._db.flush()


class SqlAlchemyWorkerVettingRepository(WorkerVettingRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get(self, worker_id: uuid.UUID) -> WorkerVetting | None:
        model = await self._db.get(WorkerVettingModel, worker_id)
        return _vetting_to_entity(model) if model else None

    async def upsert_id_photo(
        self, worker_id: uuid.UUID, id_photo_url: str, submitted_at: datetime
    ) -> WorkerVetting:
        model = await self._db.get(WorkerVettingModel, worker_id)
        if model is None:
            model = WorkerVettingModel(worker_id=worker_id)
            self._db.add(model)
        model.id_photo_url = id_photo_url
        model.id_submitted_at = submitted_at
        # A new photo needs a new review (ADR-010). The verified number hash
        # is cleared too, so the next approval re-checks it.
        model.id_status = VerificationStatusEnum.PENDING
        model.id_reviewed_at = None
        model.id_reviewed_by = None
        model.id_rejection_reason = None
        model.id_verified_name = None
        model.id_number_hash = None
        await self._db.flush()
        return _vetting_to_entity(model)

    async def upsert_police_clearance(
        self, worker_id: uuid.UUID, police_clearance_url: str, submitted_at: datetime
    ) -> WorkerVetting:
        model = await self._db.get(WorkerVettingModel, worker_id)
        if model is None:
            model = WorkerVettingModel(worker_id=worker_id)
            self._db.add(model)
        model.police_clearance_url = police_clearance_url
        model.police_clearance_submitted_at = submitted_at
        model.police_clearance_status = VerificationStatusEnum.PENDING
        model.police_clearance_reviewed_at = None
        model.police_clearance_reviewed_by = None
        model.police_clearance_rejection_reason = None
        model.police_clearance_issued_on = None
        model.police_clearance_expires_on = None
        await self._db.flush()
        return _vetting_to_entity(model)

    async def record_id_review(
        self,
        worker_id: uuid.UUID,
        *,
        status: VerificationStatusEnum,
        reviewed_by: uuid.UUID,
        reviewed_at: datetime,
        verified_name: str | None,
        id_number_hash: str | None,
        rejection_reason: str | None,
    ) -> WorkerVetting:
        model = await self._db.get(WorkerVettingModel, worker_id)
        if model is None:
            raise LookupError(f"no vetting row for worker {worker_id}")
        model.id_status = status
        model.id_reviewed_by = reviewed_by
        model.id_reviewed_at = reviewed_at
        model.id_verified_name = verified_name
        model.id_number_hash = id_number_hash
        model.id_rejection_reason = rejection_reason
        await self._db.flush()
        return _vetting_to_entity(model)

    async def record_police_clearance_review(
        self,
        worker_id: uuid.UUID,
        *,
        status: VerificationStatusEnum,
        reviewed_by: uuid.UUID,
        reviewed_at: datetime,
        issued_on: date | None,
        expires_on: date | None,
        rejection_reason: str | None,
    ) -> WorkerVetting:
        model = await self._db.get(WorkerVettingModel, worker_id)
        if model is None:
            raise LookupError(f"no vetting row for worker {worker_id}")
        model.police_clearance_status = status
        model.police_clearance_reviewed_by = reviewed_by
        model.police_clearance_reviewed_at = reviewed_at
        model.police_clearance_issued_on = issued_on
        model.police_clearance_expires_on = expires_on
        model.police_clearance_rejection_reason = rejection_reason
        await self._db.flush()
        return _vetting_to_entity(model)

    async def id_number_hash_owner(self, id_number_hash: str) -> uuid.UUID | None:
        owner: uuid.UUID | None = await self._db.scalar(
            select(WorkerVettingModel.worker_id).where(
                WorkerVettingModel.id_number_hash == id_number_hash
            )
        )
        return owner

    async def list_pending(self, *, limit: int, offset: int) -> Sequence[PendingVettingDocument]:
        pending = VerificationStatusEnum.PENDING
        rows = (
            await self._db.execute(
                select(WorkerVettingModel, PersonModel)
                .join(PersonModel, PersonModel.id == WorkerVettingModel.worker_id)
                .where(
                    or_(
                        WorkerVettingModel.id_status == pending,
                        WorkerVettingModel.police_clearance_status == pending,
                    )
                )
            )
        ).all()
        documents: list[PendingVettingDocument] = []
        for vetting, person in rows:
            if vetting.id_status == pending and vetting.id_photo_url:
                documents.append(
                    _pending_document(
                        vetting, person, "ID", vetting.id_photo_url, vetting.id_submitted_at
                    )
                )
            if vetting.police_clearance_status == pending and vetting.police_clearance_url:
                documents.append(
                    _pending_document(
                        vetting,
                        person,
                        "POLICE_CLEARANCE",
                        vetting.police_clearance_url,
                        vetting.police_clearance_submitted_at,
                    )
                )
        # Oldest first: whoever has waited longest is reviewed first.
        documents.sort(key=lambda doc: doc.submitted_at.timestamp() if doc.submitted_at else 0.0)
        return documents[offset : offset + limit]


def _pending_document(
    vetting: WorkerVettingModel,
    person: PersonModel,
    document: str,
    photo_url: str,
    submitted_at: datetime | None,
) -> PendingVettingDocument:
    return PendingVettingDocument(
        worker_id=vetting.worker_id,
        worker_name=person.display_name,
        worker_phone=person.phone,
        document=document,
        photo_url=photo_url,
        submitted_at=submitted_at,
        id_status=vetting.id_status,
        id_verified_name=vetting.id_verified_name,
    )


class SqlAlchemyMediaOwnershipRepository(MediaOwnershipRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def is_owned_image(self, media_id: uuid.UUID, owner_id: uuid.UUID) -> bool:
        model = await self._db.get(MediaFileModel, media_id)
        return (
            model is not None
            and model.owner_id == owner_id
            and model.content_type.startswith("image/")
        )

    async def size_bytes(self, media_id: uuid.UUID) -> int | None:
        model = await self._db.get(MediaFileModel, media_id)
        return model.size_bytes if model is not None else None


class SqlAlchemyWorkerWorkPhotoRepository(WorkerWorkPhotoRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def lock_worker(self, worker_id: uuid.UUID) -> None:
        await self._db.execute(
            select(PersonModel.id).where(PersonModel.id == worker_id).with_for_update()
        )

    async def list_by_worker(self, worker_id: uuid.UUID) -> Sequence[WorkerWorkPhoto]:
        result = await self._db.execute(
            select(WorkerWorkPhotoModel)
            .where(WorkerWorkPhotoModel.worker_id == worker_id)
            .order_by(WorkerWorkPhotoModel.created_at, WorkerWorkPhotoModel.id)
        )
        return [_work_photo_to_entity(model) for model in result.scalars().all()]

    async def add(
        self, *, worker_id: uuid.UUID, media_id: uuid.UUID, created_at: datetime
    ) -> WorkerWorkPhoto:
        model = WorkerWorkPhotoModel(
            worker_id=worker_id, media_id=media_id, created_at=created_at
        )
        self._db.add(model)
        await self._db.flush()
        return _work_photo_to_entity(model)

    async def delete(self, photo_id: uuid.UUID, worker_id: uuid.UUID) -> bool:
        model = await self._db.get(WorkerWorkPhotoModel, photo_id)
        if model is None or model.worker_id != worker_id:
            return False
        await self._db.delete(model)
        return True


class SqlAlchemyWorkerReferenceRepository(WorkerReferenceRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(self, *, worker_id: uuid.UUID, name: str, phone: str) -> WorkerReference:
        model = WorkerReferenceModel(worker_id=worker_id, name=name, phone=phone)
        self._db.add(model)
        await self._db.flush()
        return _reference_to_entity(model)

    async def list_by_worker(
        self, worker_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[WorkerReference]:
        result = await self._db.execute(
            select(WorkerReferenceModel)
            .where(WorkerReferenceModel.worker_id == worker_id)
            .order_by(WorkerReferenceModel.created_at)
            .limit(limit)
            .offset(offset)
        )
        return [_reference_to_entity(model) for model in result.scalars().all()]

    async def count_by_worker(self, worker_id: uuid.UUID) -> int:
        return (
            await self._db.scalar(
                select(func.count())
                .select_from(WorkerReferenceModel)
                .where(WorkerReferenceModel.worker_id == worker_id)
            )
            or 0
        )


class SqlAlchemyWorkerVouchRepository(WorkerVouchRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(self, *, worker_id: uuid.UUID, voucher_id: uuid.UUID) -> WorkerVouch:
        model = WorkerVouchModel(worker_id=worker_id, voucher_id=voucher_id)
        self._db.add(model)
        try:
            await self._db.flush()
        except IntegrityError as exc:
            await self._db.rollback()
            raise IntegrityConflictError(str(exc)) from exc
        return _vouch_to_entity(model)

    async def count_by_worker(self, worker_id: uuid.UUID) -> int:
        return (
            await self._db.scalar(
                select(func.count())
                .select_from(WorkerVouchModel)
                .where(WorkerVouchModel.worker_id == worker_id)
            )
            or 0
        )

    async def count_valid_vouches(
        self, worker_id: uuid.UUID, qualifying_grades: set[GradeEnum]
    ) -> int:
        return (
            await self._db.scalar(
                select(func.count())
                .select_from(WorkerVouchModel)
                .join(StandingModel, StandingModel.worker_id == WorkerVouchModel.voucher_id)
                .where(
                    WorkerVouchModel.worker_id == worker_id,
                    StandingModel.grade.in_(qualifying_grades),
                )
            )
            or 0
        )


class SqlAlchemyWorkerDirectoryRepository(WorkerDirectoryRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def list_workers(
        self,
        *,
        trade: TradeEnum | None = None,
        query_embedding: list[float] | None = None,
    ) -> list[tuple[WorkerDirectoryItem, list[tuple[str, str | None]]]]:
        if trade is not None:
            matched_ids_result = await self._db.execute(
                select(SkillModel.worker_id).where(SkillModel.trade == trade)
            )
            candidate_ids = set(matched_ids_result.scalars().all())
            if not candidate_ids:
                return []
            persons_stmt = select(PersonModel).where(
                person_can_act_as(RoleEnum.WORKER),
                PersonModel.id.in_(candidate_ids),
                PersonModel.frozen_at.is_(None),
            )
        else:
            # Includes people who also hire: one account, both sides.
            persons_stmt = select(PersonModel).where(
                person_can_act_as(RoleEnum.WORKER), PersonModel.frozen_at.is_(None)
            )

        persons_result = await self._db.execute(persons_stmt)
        persons = list(persons_result.scalars().all())
        if not persons:
            return []

        worker_ids = {person.id for person in persons}
        skills_result = await self._db.execute(
            select(SkillModel)
            .where(SkillModel.worker_id.in_(worker_ids))
            .order_by(SkillModel.id)
        )
        trades_by_worker: dict[uuid.UUID, list[TradeEnum]] = defaultdict(list)
        proofs_by_worker: dict[uuid.UUID, list[str]] = defaultdict(list)
        for skill in skills_result.scalars().all():
            if skill.trade not in trades_by_worker[skill.worker_id]:
                trades_by_worker[skill.worker_id].append(skill.trade)
            if skill.proof_url and skill.proof_url not in proofs_by_worker[skill.worker_id]:
                proofs_by_worker[skill.worker_id].append(skill.proof_url)

        skilled_persons = [person for person in persons if trades_by_worker.get(person.id)]
        if not skilled_persons:
            return []
        skilled_ids = {person.id for person in skilled_persons}

        areas_result = await self._db.execute(
            select(ServiceAreaModel)
            .where(ServiceAreaModel.worker_id.in_(skilled_ids))
            .order_by(ServiceAreaModel.id)
        )
        areas_by_worker: dict[uuid.UUID, list[tuple[str, str | None]]] = defaultdict(list)
        for area in areas_result.scalars().all():
            areas_by_worker[area.worker_id].append((area.suburb, area.travel_means))

        standings_result = await self._db.execute(
            select(StandingModel).where(StandingModel.worker_id.in_(skilled_ids))
        )
        standings_by_worker = {
            model.worker_id: model for model in standings_result.scalars().all()
        }

        vetting_result = await self._db.execute(
            select(WorkerVettingModel).where(WorkerVettingModel.worker_id.in_(skilled_ids))
        )
        vetting_by_worker = {
            model.worker_id: model for model in vetting_result.scalars().all()
        }

        ratings_by_worker = await worker_rating_stats(self._db, skilled_ids, utcnow())

        vector_sim_by_worker: dict[uuid.UUID, float] = {}
        if query_embedding is not None:
            distance_expr = JobModel.problem_embedding.cosine_distance(query_embedding)
            sim_rows = await self._db.execute(
                select(
                    JobModel.worker_id,
                    func.max(1.0 - distance_expr).label("max_sim"),
                )
                .where(
                    JobModel.worker_id.in_(skilled_ids),
                    JobModel.problem_embedding.is_not(None),
                )
                .group_by(JobModel.worker_id)
            )
            for w_id, max_sim in sim_rows.all():
                if w_id is not None and max_sim is not None:
                    vector_sim_by_worker[w_id] = max(0.0, min(1.0, float(max_sim)))

        output: list[tuple[WorkerDirectoryItem, list[tuple[str, str | None]]]] = []
        for person in skilled_persons:
            areas = list(areas_by_worker.get(person.id, []))
            if not areas and person.home_suburb:
                areas.append((person.home_suburb, None))
            primary_suburb = areas[0][0] if areas else person.home_suburb
            primary_means = areas[0][1] if areas else None
            standing = standings_by_worker.get(person.id)
            vetting = vetting_by_worker.get(person.id)
            rating_avg, rating_cnt = ratings_by_worker.get(person.id, (None, 0))
            item = WorkerDirectoryItem(
                worker_id=person.id,
                display_name=person.display_name,
                suburb=primary_suburb,
                trades=trades_by_worker[person.id],
                proof_urls=proofs_by_worker[person.id],
                grade=(standing.grade if standing and standing.grade else GradeEnum.REGISTERED),
                on_time_rate=(
                    standing.on_time_rate
                    if standing and standing.on_time_rate is not None
                    else _DEFAULT_ON_TIME_RATE
                ),
                dispute_rate=(
                    standing.dispute_rate
                    if standing and standing.dispute_rate is not None
                    else _DEFAULT_DISPUTE_RATE
                ),
                fill_rate=(
                    standing.fill_rate
                    if standing and standing.fill_rate is not None
                    else _DEFAULT_FILL_RATE
                ),
                jobs_completed=(
                    standing.jobs_completed
                    if standing and standing.jobs_completed is not None
                    else 0
                ),
                rating_average=rating_avg,
                rating_count=rating_cnt,
                is_available=person.is_available,
                travel_km=person.travel_km,
                travel_means=primary_means,
                similarity_score=vector_sim_by_worker.get(person.id),
                has_police_clearance=_is_police_cleared(vetting),
            )
            output.append((item, areas))
        return output

    async def get_public_profile(
        self, worker_id: uuid.UUID
    ) -> tuple[WorkerPublicProfile, list[tuple[str, str | None]]] | None:
        person_model = await self._db.get(PersonModel, worker_id)
        if person_model is None or not person_from_model(person_model).acts_as(RoleEnum.WORKER):
            return None

        skills_result = await self._db.execute(
            select(SkillModel)
            .where(SkillModel.worker_id == worker_id)
            .order_by(SkillModel.id)
        )
        trades: list[TradeEnum] = []
        proof_urls: list[str] = []
        for skill in skills_result.scalars().all():
            if skill.trade not in trades:
                trades.append(skill.trade)
            if skill.proof_url and skill.proof_url not in proof_urls:
                proof_urls.append(skill.proof_url)

        areas_result = await self._db.execute(
            select(ServiceAreaModel)
            .where(ServiceAreaModel.worker_id == worker_id)
            .order_by(ServiceAreaModel.id)
        )
        areas: list[tuple[str, str | None]] = [
            (area.suburb, area.travel_means) for area in areas_result.scalars().all()
        ]
        if not areas and person_model.home_suburb:
            areas.append((person_model.home_suburb, None))

        standing = await self._db.get(StandingModel, worker_id)
        vetting = await self._db.get(WorkerVettingModel, worker_id)
        rating_avg, rating_cnt = (
            await worker_rating_stats(self._db, [worker_id], utcnow())
        ).get(worker_id, (None, 0))

        ref_count = (
            await self._db.scalar(
                select(func.count())
                .select_from(WorkerReferenceModel)
                .where(WorkerReferenceModel.worker_id == worker_id)
            )
            or 0
        )

        records_result = await self._db.execute(
            select(RecordEntryModel)
            .where(RecordEntryModel.worker_id == worker_id)
            .order_by(desc(RecordEntryModel.signed_off_at))
            .limit(6)
        )
        recent_work = [
            WorkerWorkRecord(
                job_id=rec.job_id,
                what_was_done=rec.what_was_done,
                client_words=rec.client_words,
                before_photo_url=rec.before_photo_url,
                after_photo_url=rec.after_photo_url,
                signed_off_at=rec.signed_off_at,
            )
            for rec in records_result.scalars().all()
        ]

        work_photos = await SqlAlchemyWorkerWorkPhotoRepository(self._db).list_by_worker(worker_id)

        primary_suburb = areas[0][0] if areas else person_model.home_suburb
        primary_means = areas[0][1] if areas else None
        service_area_names = list(dict.fromkeys(suburb for suburb, _ in areas))

        profile = WorkerPublicProfile(
            worker_id=person_model.id,
            display_name=person_model.display_name,
            suburb=primary_suburb,
            trades=trades,
            proof_urls=proof_urls,
            grade=(standing.grade if standing and standing.grade else GradeEnum.REGISTERED),
            on_time_rate=(
                standing.on_time_rate
                if standing and standing.on_time_rate is not None
                else _DEFAULT_ON_TIME_RATE
            ),
            dispute_rate=(
                standing.dispute_rate
                if standing and standing.dispute_rate is not None
                else _DEFAULT_DISPUTE_RATE
            ),
            fill_rate=(
                standing.fill_rate
                if standing and standing.fill_rate is not None
                else _DEFAULT_FILL_RATE
            ),
            jobs_completed=(
                standing.jobs_completed
                if standing and standing.jobs_completed is not None
                else 0
            ),
            rating_average=rating_avg,
            rating_count=rating_cnt,
            is_available=person_model.is_available and person_model.frozen_at is None,
            travel_km=person_model.travel_km,
            travel_means=primary_means,
            service_areas=service_area_names,
            reference_count=int(ref_count),
            recent_work=recent_work,
            work_photo_urls=[photo.photo_url for photo in work_photos],
            has_police_clearance=_is_police_cleared(vetting),
        )
        return profile, areas

