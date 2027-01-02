import uuid
from datetime import date, datetime

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.domain.repositories import ActivityRepository
from app.apps.accounts.infrastructure.models import ActivityDayModel
from app.core.telemetry import logger
from app.shared_kernel.clock import local_date

# People this process already recorded today, so later requests cost nothing.
_recorded: set[uuid.UUID] = set()
_recorded_day: date | None = None


def _already_recorded(day: date) -> set[uuid.UUID]:
    global _recorded_day
    if _recorded_day != day:
        _recorded.clear()
        _recorded_day = day
    return _recorded


class SqlAlchemyActivityRepository(ActivityRepository):
    """Counting must never break a request, so a failed write is only logged."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def record_visit(self, person_id: uuid.UUID, now: datetime) -> None:
        day = local_date(now)
        recorded = _already_recorded(day)
        if person_id in recorded:
            return
        try:
            await self._db.execute(
                insert(ActivityDayModel)
                .values(person_id=person_id, day=day, logins=0)
                .on_conflict_do_nothing()
            )
            await self._db.commit()
        except SQLAlchemyError:
            await self._db.rollback()
            logger.warning("Could not record a visit", exc_info=True)
            return
        recorded.add(person_id)

    async def record_login(self, person_id: uuid.UUID, now: datetime) -> None:
        statement = insert(ActivityDayModel).values(
            person_id=person_id, day=local_date(now), logins=1
        )
        try:
            await self._db.execute(
                statement.on_conflict_do_update(
                    index_elements=[ActivityDayModel.person_id, ActivityDayModel.day],
                    set_={"logins": ActivityDayModel.logins + 1},
                )
            )
            await self._db.commit()
        except SQLAlchemyError:
            await self._db.rollback()
            logger.warning("Could not record a login", exc_info=True)
