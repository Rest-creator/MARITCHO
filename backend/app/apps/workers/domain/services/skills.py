import uuid
from collections.abc import Sequence

from app.apps.workers.domain.entities import (
    ServiceArea,
    Skill,
)
from app.apps.workers.domain.repositories import (
    ServiceAreaRepository,
    SkillRepository,
    StandingRepository,
)
from app.core.exceptions import (
    ConflictError,
    IntegrityConflictError,
    ValidationConflictError,
)
from app.shared_kernel.enums import (
    TradeEnum,
)
from app.shared_kernel.ports import SuburbLookupPort
from app.shared_kernel.unit_of_work import UnitOfWork


class RegisterSkillUseCase:
    def __init__(
        self, skills: SkillRepository, standings: StandingRepository, uow: UnitOfWork
    ) -> None:
        self._skills = skills
        self._standings = standings
        self._uow = uow

    async def execute(self, worker_id: uuid.UUID, trade: TradeEnum, proof_url: str | None) -> Skill:
        try:
            skill = await self._skills.add(worker_id=worker_id, trade=trade, proof_url=proof_url)
        except IntegrityConflictError as exc:
            raise ConflictError("Skill already registered for this trade") from exc
        await self._standings.ensure(worker_id)
        await self._uow.commit()
        return skill


class ListMySkillsUseCase:
    def __init__(self, skills: SkillRepository) -> None:
        self._skills = skills

    async def execute(self, worker_id: uuid.UUID, *, limit: int, offset: int) -> Sequence[Skill]:
        return await self._skills.list_by_worker(worker_id, limit=limit, offset=offset)


class RegisterServiceAreaUseCase:
    def __init__(
        self,
        service_areas: ServiceAreaRepository,
        standings: StandingRepository,
        suburbs: SuburbLookupPort,
        uow: UnitOfWork,
    ) -> None:
        self._service_areas = service_areas
        self._standings = standings
        self._suburbs = suburbs
        self._uow = uow

    async def execute(
        self, worker_id: uuid.UUID, suburb: str, travel_means: str | None
    ) -> ServiceArea:
        if not await self._suburbs.exists(suburb):
            raise ValidationConflictError("Unknown suburb")

        try:
            area = await self._service_areas.add(
                worker_id=worker_id, suburb=suburb, travel_means=travel_means
            )
        except IntegrityConflictError as exc:
            raise ConflictError("Service area already registered for this suburb") from exc
        await self._standings.ensure(worker_id)
        await self._uow.commit()
        return area


class ListMyServiceAreasUseCase:
    def __init__(self, service_areas: ServiceAreaRepository) -> None:
        self._service_areas = service_areas

    async def execute(
        self, worker_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[ServiceArea]:
        return await self._service_areas.list_by_worker(worker_id, limit=limit, offset=offset)
