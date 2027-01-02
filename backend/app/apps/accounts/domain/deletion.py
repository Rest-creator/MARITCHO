"""Deleting your own account (ADR-018)."""

import uuid
from abc import ABC, abstractmethod
from datetime import datetime

from app.apps.accounts.domain.entities import Person
from app.apps.media.domain.repositories import MediaStorage
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.security import verify_password
from app.core.telemetry import logger
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import RoleEnum
from app.shared_kernel.unit_of_work import UnitOfWork


class AccountEraser(ABC):
    """Everything stored about one person, across all apps. Never commits."""

    @abstractmethod
    async def lock(self, person_id: uuid.UUID) -> Person | None:
        """Holds the person and their open jobs, so nobody hires them (or is
        hired by them) until the transaction ends."""

    @abstractmethod
    async def has_work_under_way(self, person_id: uuid.UUID) -> bool:
        """Hired, or hiring, for work that isn't signed off yet. Includes crews."""

    @abstractmethod
    async def erase(self, person_id: uuid.UUID, now: datetime) -> list[str]:
        """Returns the names of the person's stored files, to remove after the commit."""


class DeleteAccountUseCase:
    """Erases the person and keeps what belongs to others too: finished jobs,
    reviews and commission records stay, under "Former member"."""

    def __init__(self, eraser: AccountEraser, storage: MediaStorage, uow: UnitOfWork) -> None:
        self._eraser = eraser
        self._storage = storage
        self._uow = uow

    async def execute(self, person_id: uuid.UUID, password: str) -> None:
        person = await self._eraser.lock(person_id)
        if person is None or person.is_deleted:
            raise NotFoundError("Account not found")
        if person.acts_as(RoleEnum.OPS):
            raise ForbiddenError("Staff accounts can't be deleted here.")
        # 403, not 401: the apps answer 401 by signing the person out.
        if not person.password_hash or not verify_password(password, person.password_hash):
            raise ForbiddenError("That password isn't right.")
        if await self._eraser.has_work_under_way(person_id):
            raise ConflictError(
                "You have a job that isn't finished. Finish it first, or ask Maritcho to end it. "
                "Then you can delete your account."
            )

        file_names = await self._eraser.erase(person_id, utcnow())
        await self._uow.commit()

        left_behind = 0
        for name in file_names:
            try:
                self._storage.delete(name)
            except OSError:
                left_behind += 1
                logger.exception(f"Could not remove a deleted account's file name={name}")
        logger.info(
            f"Account deleted user_id={person_id}",
            extra={
                "audit": {
                    "event": "account_deleted",
                    "user_id": str(person_id),
                    "files": len(file_names),
                    "files_left_behind": left_behind,
                }
            },
        )
