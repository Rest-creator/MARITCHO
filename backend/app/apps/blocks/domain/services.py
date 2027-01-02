"""Blocking a person (ADR-019).

It works both ways and the other person isn't told. Work that is already
booked carries on: blocking is no way out of a job or a payment.
"""

import uuid
from collections.abc import Sequence

from app.apps.accounts.domain.repositories import PersonRepository
from app.apps.blocks.domain.entities import BlockedPerson
from app.apps.blocks.domain.repositories import BlockRepository
from app.apps.jobs.domain.repositories import JobRepository
from app.core.exceptions import NotFoundError, ValidationConflictError
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import RoleEnum
from app.shared_kernel.unit_of_work import UnitOfWork


class BlockPersonUseCase:
    def __init__(
        self,
        blocks: BlockRepository,
        persons: PersonRepository,
        jobs: JobRepository,
        uow: UnitOfWork,
    ) -> None:
        self._blocks = blocks
        self._persons = persons
        self._jobs = jobs
        self._uow = uow

    async def execute(
        self, *, blocker_id: uuid.UUID, person_id: uuid.UUID | None, job_id: uuid.UUID | None
    ) -> uuid.UUID:
        """Give the person, or a job to block the client who posted it."""
        if person_id is None:
            job = await self._jobs.get(job_id) if job_id is not None else None
            if job is None:
                raise NotFoundError("Job not found")
            person_id = job.buyer_id
        if person_id == blocker_id:
            raise ValidationConflictError("You can't block yourself.")
        person = await self._persons.get_by_id(person_id)
        # Staff look like nobody: they can't be blocked, and aren't pointed out.
        if person is None or person.acts_as(RoleEnum.OPS):
            raise NotFoundError("Person not found")
        await self._blocks.add(
            blocker_id=blocker_id, blocked_id=person_id, job_id=job_id, created_at=utcnow()
        )
        await self._uow.commit()
        return person_id


class UnblockPersonUseCase:
    def __init__(self, blocks: BlockRepository, uow: UnitOfWork) -> None:
        self._blocks = blocks
        self._uow = uow

    async def execute(self, *, blocker_id: uuid.UUID, person_id: uuid.UUID) -> None:
        await self._blocks.remove(blocker_id=blocker_id, blocked_id=person_id)
        await self._uow.commit()


class ListBlockedPeopleUseCase:
    def __init__(self, blocks: BlockRepository) -> None:
        self._blocks = blocks

    async def execute(self, blocker_id: uuid.UUID) -> Sequence[BlockedPerson]:
        return await self._blocks.list_by(blocker_id)
