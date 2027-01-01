import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.workers.domain.entities import (
    ServiceArea,
    Skill,
)
from app.apps.workers.domain.repositories import (
    ServiceAreaRepository,
    SkillRepository,
)
from app.apps.workers.infrastructure.models import (
    ServiceAreaModel,
    SkillModel,
)
from app.core.exceptions import IntegrityConflictError
from app.shared_kernel.enums import TradeEnum


def _skill_to_entity(model: SkillModel) -> Skill:
    return Skill(
        id=model.id,
        worker_id=model.worker_id,
        trade=model.trade,
        grade=model.grade,
        proof_url=model.proof_url,
    )


def _service_area_to_entity(model: ServiceAreaModel) -> ServiceArea:
    return ServiceArea(
        id=model.id,
        worker_id=model.worker_id,
        suburb=model.suburb,
        travel_means=model.travel_means,
    )


class SqlAlchemySkillRepository(SkillRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(self, *, worker_id: uuid.UUID, trade: TradeEnum, proof_url: str | None) -> Skill:
        model = SkillModel(worker_id=worker_id, trade=trade, proof_url=proof_url)
        self._db.add(model)
        try:
            await self._db.flush()
        except IntegrityError as exc:
            await self._db.rollback()
            raise IntegrityConflictError(str(exc)) from exc
        return _skill_to_entity(model)

    async def list_by_worker(
        self, worker_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[Skill]:
        result = await self._db.execute(
            select(SkillModel)
            .where(SkillModel.worker_id == worker_id)
            .order_by(SkillModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [_skill_to_entity(model) for model in result.scalars().all()]


class SqlAlchemyServiceAreaRepository(ServiceAreaRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(
        self, *, worker_id: uuid.UUID, suburb: str, travel_means: str | None
    ) -> ServiceArea:
        model = ServiceAreaModel(worker_id=worker_id, suburb=suburb, travel_means=travel_means)
        self._db.add(model)
        try:
            await self._db.flush()
        except IntegrityError as exc:
            await self._db.rollback()
            raise IntegrityConflictError(str(exc)) from exc
        return _service_area_to_entity(model)

    async def list_by_worker(
        self, worker_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[ServiceArea]:
        result = await self._db.execute(
            select(ServiceAreaModel)
            .where(ServiceAreaModel.worker_id == worker_id)
            .order_by(ServiceAreaModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [_service_area_to_entity(model) for model in result.scalars().all()]
