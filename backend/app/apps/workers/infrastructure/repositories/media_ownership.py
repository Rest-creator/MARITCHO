import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.media.infrastructure.models import MediaFileModel
from app.apps.workers.domain.repositories import (
    MediaOwnershipRepository,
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
