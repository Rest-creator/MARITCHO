import uuid
from collections import defaultdict

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.infrastructure.models import PersonModel, person_can_act_as
from app.apps.accounts.infrastructure.repositories import person_from_model
from app.apps.jobs.infrastructure.models import JobModel, RecordEntryModel
from app.apps.reviews.infrastructure.repositories import worker_rating_stats
from app.apps.workers.domain.entities import (
    WorkerDirectoryItem,
    WorkerPublicProfile,
    WorkerWorkRecord,
)
from app.apps.workers.domain.repositories import (
    WorkerDirectoryRepository,
)
from app.apps.workers.infrastructure.models import (
    ServiceAreaModel,
    SkillModel,
    StandingModel,
    WorkerReferenceModel,
    WorkerVettingModel,
)
from app.apps.workers.infrastructure.repositories.evidence import (
    SqlAlchemyWorkerWorkPhotoRepository,
)
from app.apps.workers.infrastructure.repositories.standing import (
    _DEFAULT_DISPUTE_RATE,
    _DEFAULT_FILL_RATE,
    _DEFAULT_ON_TIME_RATE,
)
from app.apps.workers.infrastructure.repositories.vetting import is_police_cleared
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import GradeEnum, RoleEnum, TradeEnum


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
            select(SkillModel).where(SkillModel.worker_id.in_(worker_ids)).order_by(SkillModel.id)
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
        standings_by_worker = {model.worker_id: model for model in standings_result.scalars().all()}

        vetting_result = await self._db.execute(
            select(WorkerVettingModel).where(WorkerVettingModel.worker_id.in_(skilled_ids))
        )
        vetting_by_worker = {model.worker_id: model for model in vetting_result.scalars().all()}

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
                has_police_clearance=is_police_cleared(vetting),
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
            select(SkillModel).where(SkillModel.worker_id == worker_id).order_by(SkillModel.id)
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
        rating_avg, rating_cnt = (await worker_rating_stats(self._db, [worker_id], utcnow())).get(
            worker_id, (None, 0)
        )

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
                standing.jobs_completed if standing and standing.jobs_completed is not None else 0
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
            has_police_clearance=is_police_cleared(vetting),
        )
        return profile, areas
