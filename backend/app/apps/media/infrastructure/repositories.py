import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.media.domain.entities import MediaFile
from app.apps.media.domain.repositories import MediaFileRepository
from app.apps.media.infrastructure.models import MediaFileModel
from app.core.exceptions import IntegrityConflictError


def _to_entity(model: MediaFileModel) -> MediaFile:
    return MediaFile(
        id=model.id,
        owner_id=model.owner_id,
        storage_name=model.storage_name,
        content_type=model.content_type,
        size_bytes=model.size_bytes,
        created_at=model.created_at,
    )


class SqlAlchemyMediaFileRepository(MediaFileRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get(self, media_id: uuid.UUID) -> MediaFile | None:
        model = await self._db.get(MediaFileModel, media_id)
        return _to_entity(model) if model else None

    async def get_by_key(self, owner_id: uuid.UUID, idempotency_key: str) -> MediaFile | None:
        model = await self._db.scalar(
            select(MediaFileModel).where(
                MediaFileModel.owner_id == owner_id,
                MediaFileModel.idempotency_key == idempotency_key,
            )
        )
        return _to_entity(model) if model else None

    async def add(self, media: MediaFile, idempotency_key: str) -> None:
        self._db.add(
            MediaFileModel(
                id=media.id,
                owner_id=media.owner_id,
                idempotency_key=idempotency_key,
                storage_name=media.storage_name,
                content_type=media.content_type,
                size_bytes=media.size_bytes,
                created_at=media.created_at,
            )
        )
        try:
            await self._db.flush()
        except IntegrityError as exc:
            await self._db.rollback()
            raise IntegrityConflictError(str(exc)) from exc
