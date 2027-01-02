import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.infrastructure.models import PersonModel
from app.apps.blocks.domain.entities import BlockedPerson
from app.apps.blocks.domain.repositories import BlockRepository
from app.apps.blocks.infrastructure.models import PersonBlockModel
from app.apps.jobs.infrastructure.models import JobModel
from app.shared_kernel.enums import RoleEnum
from app.shared_kernel.ports import BlockPort


class SqlAlchemyBlockRepository(BlockRepository, BlockPort):
    """Also the BlockPort that jobs, crews, workers and messaging ask."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(
        self,
        *,
        blocker_id: uuid.UUID,
        blocked_id: uuid.UUID,
        job_id: uuid.UUID | None,
        created_at: datetime,
    ) -> None:
        await self._db.execute(
            insert(PersonBlockModel)
            .values(
                blocker_id=blocker_id, blocked_id=blocked_id, job_id=job_id, created_at=created_at
            )
            .on_conflict_do_nothing()
        )

    async def remove(self, *, blocker_id: uuid.UUID, blocked_id: uuid.UUID) -> None:
        await self._db.execute(
            delete(PersonBlockModel).where(
                PersonBlockModel.blocker_id == blocker_id,
                PersonBlockModel.blocked_id == blocked_id,
            )
        )

    async def list_by(self, blocker_id: uuid.UUID) -> Sequence[BlockedPerson]:
        rows = await self._db.execute(
            select(PersonBlockModel, PersonModel, JobModel.trade, JobModel.suburb)
            .join(PersonModel, PersonModel.id == PersonBlockModel.blocked_id)
            .outerjoin(JobModel, JobModel.id == PersonBlockModel.job_id)
            .where(PersonBlockModel.blocker_id == blocker_id)
            .order_by(PersonBlockModel.created_at.desc(), PersonBlockModel.blocked_id)
        )
        return [
            BlockedPerson(
                person_id=block.blocked_id,
                # Workers and leaders have a public profile; a client's name is
                # only theirs to give, so blocking must not reveal it.
                name=(
                    person.display_name
                    if block.job_id is None and person.role != RoleEnum.BUYER
                    else None
                ),
                job_trade=trade,
                job_suburb=suburb,
                created_at=block.created_at,
            )
            for block, person, trade, suburb in rows.all()
        ]

    async def blocked_with(self, person_id: uuid.UUID) -> set[uuid.UUID]:
        rows = await self._db.execute(
            select(PersonBlockModel.blocker_id, PersonBlockModel.blocked_id).where(
                or_(
                    PersonBlockModel.blocker_id == person_id,
                    PersonBlockModel.blocked_id == person_id,
                )
            )
        )
        return {
            blocked if blocker == person_id else blocker for blocker, blocked in rows.all()
        }
