import uuid
from dataclasses import dataclass
from pathlib import Path

from app.apps.accounts.domain.entities import Person
from app.apps.media.domain.entities import MediaFile
from app.apps.media.domain.photo_metadata import without_metadata
from app.apps.media.domain.repositories import MediaFileRepository, MediaStorage
from app.core.exceptions import IntegrityConflictError, NotFoundError, ServiceUnavailableError
from app.core.telemetry import logger
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import RoleEnum
from app.shared_kernel.ports import MediaAudiencePort
from app.shared_kernel.unit_of_work import UnitOfWork


class UploadMediaUseCase:
    """Store a file once per idempotency key, however often it is sent."""

    def __init__(self, files: MediaFileRepository, storage: MediaStorage, uow: UnitOfWork) -> None:
        self._files = files
        self._storage = storage
        self._uow = uow

    async def execute(
        self,
        *,
        owner_id: uuid.UUID,
        idempotency_key: str,
        content: bytes,
        content_type: str,
        suffix: str,
    ) -> MediaFile:
        existing = await self._files.get_by_key(owner_id, idempotency_key)
        if existing is not None:
            return existing

        content = without_metadata(content, content_type)
        media_id = uuid.uuid4()
        name = f"{media_id}{suffix}"
        try:
            self._storage.write(name, content)
        except OSError as error:
            # e.g. a media volume the API user can't write to, or a full disk.
            logger.exception(
                f"media upload could not be stored user_id={owner_id}",
                extra={
                    "audit": {
                        "event": "media_store_failed",
                        "user_id": str(owner_id),
                        "errno": error.errno,
                    }
                },
            )
            raise ServiceUnavailableError(
                "We couldn't save your photo right now. Please try again in a moment."
            ) from error

        media = MediaFile(
            id=media_id,
            owner_id=owner_id,
            storage_name=name,
            content_type=content_type,
            size_bytes=len(content),
            created_at=utcnow(),
        )
        try:
            await self._files.add(media, idempotency_key)
            await self._uow.commit()
        except IntegrityConflictError:
            # Two requests with the same key raced (double tap, or a retry while
            # the first was still in flight): return the winner.
            self._storage.delete(name)
            winner = await self._files.get_by_key(owner_id, idempotency_key)
            if winner is None:
                raise
            return winner
        except Exception:
            self._storage.delete(name)
            raise
        return media


@dataclass
class OpenedMedia:
    path: Path
    content_type: str
    # Someone else's identity document: staff may look, but keep no copy.
    is_confidential: bool


class OpenMediaUseCase:
    """Owner and staff may open a file; other people only evidence of
    completed work, never an identity document (ADR-010)."""

    def __init__(
        self, files: MediaFileRepository, storage: MediaStorage, audience: MediaAudiencePort
    ) -> None:
        self._files = files
        self._storage = storage
        self._audience = audience

    async def execute(self, media_id: uuid.UUID, viewer: Person) -> OpenedMedia:
        media = await self._files.get(media_id)
        if media is None:
            raise NotFoundError("Media not found")

        is_confidential = False
        if media.owner_id != viewer.id:
            is_confidential = await self._audience.is_identity_document(media_id)
            if viewer.role != RoleEnum.OPS and (
                is_confidential or not await self._audience.is_work_photo(media_id)
            ):
                raise NotFoundError("Media not found")

        path = self._storage.find(media.storage_name)
        if path is None:
            raise NotFoundError("Media not found")
        return OpenedMedia(
            path=path, content_type=media.content_type, is_confidential=is_confidential
        )
