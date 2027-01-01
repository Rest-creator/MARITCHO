import uuid
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.workers.domain.entities import (
    Standing,
)
from app.apps.workers.domain.repositories import (
    StandingRepository,
)
from app.apps.workers.infrastructure.models import (
    StandingModel,
)

_DEFAULT_ON_TIME_RATE = Decimal("100.00")

_DEFAULT_DISPUTE_RATE = Decimal("0.00")

_DEFAULT_FILL_RATE = Decimal("0.00")


def _standing_to_entity(model: StandingModel) -> Standing:
    return Standing(
        worker_id=model.worker_id,
        grade=model.grade,
        on_time_rate=model.on_time_rate,
        dispute_rate=model.dispute_rate,
        fill_rate=model.fill_rate,
        jobs_completed=model.jobs_completed,
    )


class SqlAlchemyStandingRepository(StandingRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get(self, worker_id: uuid.UUID) -> Standing | None:
        model = await self._db.get(StandingModel, worker_id)
        return _standing_to_entity(model) if model else None

    async def ensure(self, worker_id: uuid.UUID) -> None:
        model = await self._db.get(StandingModel, worker_id)
        if model is None:
            self._db.add(StandingModel(worker_id=worker_id))

    async def save(self, standing: Standing) -> None:
        model = await self._db.get(StandingModel, standing.worker_id)
        if model is None:
            return
        model.grade = standing.grade
        model.on_time_rate = standing.on_time_rate
        model.dispute_rate = standing.dispute_rate
        model.fill_rate = standing.fill_rate
        model.jobs_completed = standing.jobs_completed
        await self._db.flush()
