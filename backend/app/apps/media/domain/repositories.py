import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from app.apps.media.domain.entities import MediaFile


class MediaFileRepository(ABC):
    @abstractmethod
    async def get(self, media_id: uuid.UUID) -> MediaFile | None: ...

    @abstractmethod
    async def get_by_key(self, owner_id: uuid.UUID, idempotency_key: str) -> MediaFile | None: ...

    @abstractmethod
    async def add(self, media: MediaFile, idempotency_key: str) -> None:
        """Flushes; raises IntegrityConflictError when this owner already used
        the key. Does not commit."""


class MediaStorage(ABC):
    """Where the bytes live. The database only keeps the details."""

    @abstractmethod
    def write(self, name: str, content: bytes) -> None:
        """Raises OSError when the file can't be stored."""

    @abstractmethod
    def delete(self, name: str) -> None: ...

    @abstractmethod
    def find(self, name: str) -> Path | None:
        """The stored file, or None if it is missing or outside the store."""
