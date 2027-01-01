import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.infrastructure.models import PersonModel
from app.apps.workers.domain.entities import (
    WorkerReference,
    WorkerVouch,
    WorkerWorkPhoto,
)
from app.apps.workers.domain.repositories import (
    WorkerReferenceRepository,
    WorkerVouchRepository,
    WorkerWorkPhotoRepository,
)
from app.apps.workers.infrastructure.models import (
    StandingModel,
    WorkerReferenceModel,
    WorkerVouchModel,
    WorkerWorkPhotoModel,
)
from app.core.exceptions import IntegrityConflictError
from app.shared_kernel.enums import GradeEnum


def _reference_to_entity(model: WorkerReferenceModel) -> WorkerReference:
    return WorkerReference(
        id=model.id,
        worker_id=model.worker_id,
        name=model.name,
        phone=model.phone,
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
        id=model.id,
        worker_id=model.worker_id,
        voucher_id=model.voucher_id,
        created_at=model.created_at,
    )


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
        model = WorkerWorkPhotoModel(worker_id=worker_id, media_id=media_id, created_at=created_at)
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
