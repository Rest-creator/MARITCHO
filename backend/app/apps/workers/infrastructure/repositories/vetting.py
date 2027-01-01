import uuid
from collections.abc import Sequence
from datetime import date, datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.infrastructure.models import PersonModel
from app.apps.workers.domain.entities import (
    PendingVettingDocument,
    WorkerVetting,
    is_police_clearance_current,
)
from app.apps.workers.domain.repositories import (
    WorkerVettingRepository,
)
from app.apps.workers.infrastructure.models import (
    WorkerVettingModel,
)
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import VerificationStatusEnum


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


def is_police_cleared(model: WorkerVettingModel | None) -> bool:
    if model is None:
        return False
    return is_police_clearance_current(
        model.police_clearance_status, model.police_clearance_expires_on, utcnow().date()
    )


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
