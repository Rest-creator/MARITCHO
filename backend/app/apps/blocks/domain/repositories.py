import uuid
from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import datetime

from app.apps.blocks.domain.entities import BlockedPerson


class BlockRepository(ABC):
    @abstractmethod
    async def add(
        self,
        *,
        blocker_id: uuid.UUID,
        blocked_id: uuid.UUID,
        job_id: uuid.UUID | None,
        created_at: datetime,
    ) -> None:
        """Blocking someone twice changes nothing. Does not commit."""

    @abstractmethod
    async def remove(self, *, blocker_id: uuid.UUID, blocked_id: uuid.UUID) -> None:
        """Only the blocker's own block. Does not commit."""

    @abstractmethod
    async def list_by(self, blocker_id: uuid.UUID) -> Sequence[BlockedPerson]:
        """Newest first."""
