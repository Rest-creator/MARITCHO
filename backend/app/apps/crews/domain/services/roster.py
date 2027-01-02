import uuid

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.domain.repositories import PersonRepository
from app.apps.crews.domain.entities import Crew, CrewMembership, CrewMemberView, CrewView
from app.apps.crews.domain.repositories import CrewMemberRepository, CrewRepository
from app.core.exceptions import (
    ConflictError,
    IntegrityConflictError,
    NotFoundError,
    ValidationConflictError,
)
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import RoleEnum
from app.shared_kernel.ports import BlockPort, WorkerMatchingProfilePort
from app.shared_kernel.unit_of_work import UnitOfWork


class CrewViewBuilder:
    def __init__(
        self, members: CrewMemberRepository, worker_profiles: WorkerMatchingProfilePort
    ) -> None:
        self._members = members
        self._worker_profiles = worker_profiles

    async def build(self, crew: Crew) -> CrewView:
        members = await self._members.list_by_crew(crew.id)
        profiles = await self._worker_profiles.get_profiles({m.worker_id for m in members})
        return CrewView(
            id=crew.id,
            lead_id=crew.lead_id,
            name=crew.name,
            member_ids=[member.worker_id for member in members if member.is_accepted],
            members=[
                CrewMemberView(
                    worker_id=member.worker_id,
                    display_name=profiles[member.worker_id].display_name,
                    is_accepted=member.is_accepted,
                )
                for member in members
            ],
        )


async def _require_own_crew(crews: CrewRepository, lead_id: uuid.UUID) -> Crew:
    crew = await crews.get_by_lead(lead_id)
    if crew is None:
        raise NotFoundError("No crew registered")
    return crew


class CreateCrewUseCase:
    """Start a crew. A lead who works themselves is its first member."""

    def __init__(
        self,
        crews: CrewRepository,
        members: CrewMemberRepository,
        views: CrewViewBuilder,
        uow: UnitOfWork,
    ) -> None:
        self._crews = crews
        self._members = members
        self._views = views
        self._uow = uow

    async def execute(self, lead: Person, name: str) -> CrewView:
        try:
            crew = await self._crews.create(lead_id=lead.id, name=name)
        except IntegrityConflictError as exc:
            raise ConflictError("You already have a crew registered") from exc
        if lead.acts_as(RoleEnum.WORKER):
            await self._members.add(crew_id=crew.id, worker_id=lead.id, accepted_at=utcnow())
        await self._uow.commit()
        return await self._views.build(crew)


class GetOwnCrewUseCase:
    def __init__(self, crews: CrewRepository, views: CrewViewBuilder) -> None:
        self._crews = crews
        self._views = views

    async def execute(self, lead_id: uuid.UUID) -> CrewView:
        return await self._views.build(await _require_own_crew(self._crews, lead_id))


class AddCrewMemberUseCase:
    """Invite a worker, found by phone number or id. They join once they accept."""

    def __init__(
        self,
        crews: CrewRepository,
        members: CrewMemberRepository,
        persons: PersonRepository,
        views: CrewViewBuilder,
        blocks: BlockPort,
        uow: UnitOfWork,
    ) -> None:
        self._crews = crews
        self._members = members
        self._persons = persons
        self._blocks = blocks
        self._views = views
        self._uow = uow

    async def execute(
        self, lead_id: uuid.UUID, *, worker_id: uuid.UUID | None, phone: str | None
    ) -> CrewView:
        crew = await _require_own_crew(self._crews, lead_id)
        worker = None
        if worker_id is not None:
            worker = await self._persons.get_by_id(worker_id)
        elif phone is not None:
            worker = await self._persons.get_by_phone(phone)
        if (
            worker is None
            or worker.is_frozen
            or not worker.acts_as(RoleEnum.WORKER)
            or worker.id in await self._blocks.blocked_with(lead_id)
        ):
            raise ValidationConflictError("No worker account found. Ask them to sign up first.")

        # Inviting yourself (after leaving your own crew) needs no answer.
        accepted_at = utcnow() if worker.id == lead_id else None
        try:
            await self._members.add(crew_id=crew.id, worker_id=worker.id, accepted_at=accepted_at)
        except IntegrityConflictError as exc:
            raise ConflictError("This worker is already in your crew or invited") from exc
        await self._uow.commit()
        return await self._views.build(crew)


class RemoveCrewMemberUseCase:
    def __init__(
        self,
        crews: CrewRepository,
        members: CrewMemberRepository,
        views: CrewViewBuilder,
        uow: UnitOfWork,
    ) -> None:
        self._crews = crews
        self._members = members
        self._views = views
        self._uow = uow

    async def execute(self, lead_id: uuid.UUID, worker_id: uuid.UUID) -> CrewView:
        crew = await _require_own_crew(self._crews, lead_id)
        member = await self._members.get(crew.id, worker_id)
        if member is None:
            raise NotFoundError("Not a crew member")
        await self._members.remove(member)
        await self._uow.commit()
        return await self._views.build(crew)


class ListMyMembershipsUseCase:
    def __init__(self, members: CrewMemberRepository) -> None:
        self._members = members

    async def execute(self, worker_id: uuid.UUID) -> list[CrewMembership]:
        return await self._members.list_memberships(worker_id)


class AcceptInvitationUseCase:
    def __init__(self, members: CrewMemberRepository, uow: UnitOfWork) -> None:
        self._members = members
        self._uow = uow

    async def execute(self, worker_id: uuid.UUID, crew_id: uuid.UUID) -> None:
        member = await self._members.get(crew_id, worker_id)
        if member is None:
            raise NotFoundError("This invitation was withdrawn")
        if not member.is_accepted:
            await self._members.accept(member, utcnow())
            await self._uow.commit()


class LeaveCrewUseCase:
    """Say no to an invitation, or leave a crew."""

    def __init__(self, members: CrewMemberRepository, uow: UnitOfWork) -> None:
        self._members = members
        self._uow = uow

    async def execute(self, worker_id: uuid.UUID, crew_id: uuid.UUID) -> None:
        member = await self._members.get(crew_id, worker_id)
        if member is None:
            raise NotFoundError("You are not in this crew")
        await self._members.remove(member)
        await self._uow.commit()
