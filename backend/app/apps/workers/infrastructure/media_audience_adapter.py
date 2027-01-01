import uuid

from sqlalchemy import exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.workers.infrastructure.models import WorkerVettingModel, WorkerWorkPhotoModel
from app.shared_kernel.ports import MediaAudiencePort


class WorkerMediaAudienceAdapter(MediaAudiencePort):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def is_identity_document(self, media_id: uuid.UUID) -> bool:
        url = f"/media/{media_id}"
        return bool(
            await self._db.scalar(
                select(
                    exists().where(
                        or_(
                            WorkerVettingModel.id_photo_url == url,
                            WorkerVettingModel.police_clearance_url == url,
                        )
                    )
                )
            )
        )

    async def is_work_photo(self, media_id: uuid.UUID) -> bool:
        return bool(
            await self._db.scalar(select(exists().where(WorkerWorkPhotoModel.media_id == media_id)))
        )
