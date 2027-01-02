import uuid
from datetime import datetime

from sqlalchemy import ColumnElement, delete, exists, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.apps.accounts.domain.deletion import AccountEraser
from app.apps.accounts.domain.entities import DELETED_NAME, Person
from app.apps.accounts.infrastructure.models import ActivityDayModel, PersonModel
from app.apps.accounts.infrastructure.repositories import person_from_model
from app.apps.blocks.infrastructure.models import PersonBlockModel
from app.apps.crews.domain.entities import CREW_BUSY_STATUSES, CrewOrderStatusEnum
from app.apps.crews.infrastructure.models import CrewMemberModel, CrewModel, CrewOrderModel
from app.apps.jobs.domain.entities import JOB_UNDER_WAY_STATUSES, JobStatusEnum
from app.apps.jobs.infrastructure.models import (
    DisputeModel,
    JobModel,
    JobOfferModel,
)
from app.apps.media.infrastructure.models import MediaFileModel
from app.apps.messaging.infrastructure.models import MessageModel
from app.apps.reports.infrastructure.models import PersonReportModel
from app.apps.workers.infrastructure.models import (
    ServiceAreaModel,
    SkillModel,
    WorkerReferenceModel,
    WorkerVettingModel,
    WorkerWorkPhotoModel,
)

_OPEN_JOB = (JobStatusEnum.REQUESTED, JobStatusEnum.MATCHED)
_OPEN_ORDER = (CrewOrderStatusEnum.REQUESTED, CrewOrderStatusEnum.MATCHED)
_REMOVED = "Removed"
_MEDIA_ID = "[0-9a-f]{8}-[0-9a-f-]{27}"

# Shared records that can point at a photo the person uploaded. Work records
# (record_entries) can too, but the database refuses to change those; there the
# link stays and opens nothing, because the file is gone.
_PHOTO_COLUMNS: tuple[InstrumentedAttribute[str | None], ...] = (
    JobModel.problem_photo_url,
    DisputeModel.before_photo_url,
    DisputeModel.after_photo_url,
)


def _deleted_phone() -> str:
    """Frees the number. Unique, and 20 characters: the column's limit."""
    return f"deleted-{uuid.uuid4().hex[:12]}"


class SqlAlchemyAccountEraser(AccountEraser):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def lock(self, person_id: uuid.UUID) -> Person | None:
        # A full FOR UPDATE: it also waits for (and holds up) a booking that is
        # about to point at this person.
        model = await self._db.scalar(
            select(PersonModel)
            .where(PersonModel.id == person_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if model is None:
            return None
        await self._db.execute(
            select(JobModel.id)
            .where(JobModel.buyer_id == person_id, JobModel.status.in_(_OPEN_JOB))
            .order_by(JobModel.id)
            .with_for_update()
        )
        await self._db.execute(
            select(CrewOrderModel.id)
            .where(CrewOrderModel.buyer_id == person_id, CrewOrderModel.status.in_(_OPEN_ORDER))
            .order_by(CrewOrderModel.id)
            .with_for_update()
        )
        return person_from_model(model)

    async def has_work_under_way(self, person_id: uuid.UUID) -> bool:
        job = exists().where(
            or_(JobModel.buyer_id == person_id, JobModel.worker_id == person_id),
            JobModel.status.in_(JOB_UNDER_WAY_STATUSES),
        )
        led_crews = select(CrewModel.id).where(CrewModel.lead_id == person_id)
        order = exists().where(
            or_(CrewOrderModel.buyer_id == person_id, CrewOrderModel.crew_id.in_(led_crews)),
            CrewOrderModel.status.in_(CREW_BUSY_STATUSES),
        )
        return bool(await self._db.scalar(select(or_(job, order))))

    async def erase(self, person_id: uuid.UUID, now: datetime) -> list[str]:
        await self._keep_contact_for_open_reports(person_id)
        await self._end_open_work(person_id)
        await self._clear_places_and_words(person_id)
        await self._leave_crews(person_id)
        file_names = await self._remove_media(person_id)
        for owned in (
            MessageModel.sender_id,
            ActivityDayModel.person_id,
            SkillModel.worker_id,
            ServiceAreaModel.worker_id,
            WorkerVettingModel.worker_id,
            WorkerReferenceModel.worker_id,
            PersonBlockModel.blocker_id,
            PersonBlockModel.blocked_id,
        ):
            await self._db.execute(delete(owned.class_).where(owned == person_id))
        await self._db.execute(
            update(PersonModel)
            .where(PersonModel.id == person_id)
            .values(
                phone=_deleted_phone(),
                display_name=DELETED_NAME,
                password_hash=None,
                next_of_kin_phone=None,
                guarantor_id=None,
                home_suburb=None,
                is_available=False,
                # Frozen too: every place that hides a frozen account hides this one.
                frozen_at=func.coalesce(PersonModel.frozen_at, now),
                deleted_at=now,
            )
        )
        return file_names

    async def _keep_contact_for_open_reports(self, person_id: uuid.UUID) -> None:
        """Someone can't escape a report by leaving: staff still need to phone
        them. Cleared when the report is closed."""
        person = select(PersonModel).where(PersonModel.id == person_id).subquery()
        await self._db.execute(
            update(PersonReportModel)
            .where(
                PersonReportModel.subject_id == person_id,
                PersonReportModel.closed_at.is_(None),
            )
            .values(
                subject_name=select(person.c.display_name).scalar_subquery(),
                subject_phone=select(person.c.phone).scalar_subquery(),
            )
        )

    async def _end_open_work(self, person_id: uuid.UUID) -> None:
        await self._db.execute(
            update(JobModel)
            .where(JobModel.buyer_id == person_id, JobModel.status.in_(_OPEN_JOB))
            .values(status=JobStatusEnum.CANCELLED, worker_id=None)
        )
        await self._db.execute(
            update(CrewOrderModel)
            .where(CrewOrderModel.buyer_id == person_id, CrewOrderModel.status.in_(_OPEN_ORDER))
            .values(status=CrewOrderStatusEnum.CANCELLED)
        )
        # Offers on jobs that are still open, and being suggested for one.
        open_jobs = select(JobModel.id).where(JobModel.status.in_(_OPEN_JOB))
        await self._db.execute(
            delete(JobOfferModel).where(
                JobOfferModel.worker_id == person_id, JobOfferModel.job_id.in_(open_jobs)
            )
        )
        await self._db.execute(
            update(JobModel)
            .where(JobModel.worker_id == person_id, JobModel.status.in_(_OPEN_JOB))
            .values(worker_id=None)
        )

    async def _clear_places_and_words(self, person_id: uuid.UUID) -> None:
        nowhere = {
            "address": _REMOVED,
            "landmark_narrative": None,
            "latitude": None,
            "longitude": None,
            "problem_description": None,
        }
        await self._db.execute(
            update(JobModel)
            .where(JobModel.buyer_id == person_id)
            .values(**nowhere, problem_embedding=None, problem_photo_url=None)
        )
        await self._db.execute(
            update(CrewOrderModel).where(CrewOrderModel.buyer_id == person_id).values(**nowhere)
        )
        await self._db.execute(
            update(JobOfferModel)
            .where(JobOfferModel.worker_id == person_id)
            .values(availability_note=None)
        )

    async def _leave_crews(self, person_id: uuid.UUID) -> None:
        led = select(CrewModel.id).where(CrewModel.lead_id == person_id)
        await self._db.execute(
            delete(CrewMemberModel).where(
                or_(CrewMemberModel.worker_id == person_id, CrewMemberModel.crew_id.in_(led))
            )
        )
        # The crew itself stays: finished orders point at it.
        await self._db.execute(
            update(CrewModel).where(CrewModel.lead_id == person_id).values(name=None)
        )

    async def _remove_media(self, person_id: uuid.UUID) -> list[str]:
        files = (
            await self._db.execute(
                select(MediaFileModel.id, MediaFileModel.storage_name).where(
                    MediaFileModel.owner_id == person_id
                )
            )
        ).all()
        if not files:
            return []
        ids = [str(file_id) for file_id, _ in files]
        for column in _PHOTO_COLUMNS:
            is_theirs: ColumnElement[bool] = func.substring(column, _MEDIA_ID).in_(ids)
            await self._db.execute(
                update(column.class_).where(is_theirs).values({column.key: None})
            )
        await self._db.execute(
            delete(WorkerWorkPhotoModel).where(WorkerWorkPhotoModel.worker_id == person_id)
        )
        await self._db.execute(delete(MediaFileModel).where(MediaFileModel.owner_id == person_id))
        return [name for _, name in files]
