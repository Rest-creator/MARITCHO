import uuid
from collections.abc import Sequence
from decimal import Decimal

from app.apps.accounts.domain.repositories import PersonRepository
from app.apps.crews.domain.entities import (
    CrewMatchCandidate,
    CrewOrder,
    CrewOrderDetail,
    CrewOrderLedgerEntry,
    CrewOrderStatusEnum,
    StaffCrewOrder,
)
from app.apps.crews.domain.matching import CrewMatchingService
from app.apps.crews.domain.repositories import (
    CrewOrderLedgerEntryRepository,
    CrewOrderRepository,
    CrewRepository,
)
from app.apps.crews.domain.services.access import get_crew_lead_id, require_crew_order_party
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationConflictError,
)
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import RoleEnum, TradeEnum
from app.shared_kernel.ports import SuburbLookupPort
from app.shared_kernel.unit_of_work import UnitOfWork


class CreateCrewOrderUseCase:
    """An organization requests a crew (N workers of a trade) for a site."""

    def __init__(
        self, orders: CrewOrderRepository, suburbs: SuburbLookupPort, uow: UnitOfWork
    ) -> None:
        self._orders = orders
        self._suburbs = suburbs
        self._uow = uow

    async def execute(
        self,
        *,
        buyer_id: uuid.UUID,
        trade: TradeEnum,
        suburb: str,
        address: str,
        landmark_narrative: str | None,
        latitude: Decimal | None,
        longitude: Decimal | None,
        workers_needed: int,
        problem_description: str | None,
    ) -> CrewOrder:
        if not await self._suburbs.exists(suburb):
            raise ValidationConflictError("Unknown suburb")

        order = await self._orders.create(
            buyer_id=buyer_id,
            trade=trade,
            suburb=suburb,
            address=address,
            landmark_narrative=landmark_narrative,
            latitude=latitude,
            longitude=longitude,
            workers_needed=workers_needed,
            problem_description=problem_description,
        )
        await self._uow.commit()
        return order


class GetCrewOrderUseCase:
    def __init__(
        self,
        orders: CrewOrderRepository,
        crews: CrewRepository,
        persons: PersonRepository,
    ) -> None:
        self._orders = orders
        self._crews = crews
        self._persons = persons

    async def execute(
        self, order_id: uuid.UUID, current_user_id: uuid.UUID, current_user_role: RoleEnum
    ) -> CrewOrderDetail:
        order = await self._orders.get(order_id)
        if order is None:
            raise NotFoundError("Crew order not found")
        crew = await self._crews.get(order.crew_id) if order.crew_id is not None else None
        lead_id = crew.lead_id if crew else None
        require_crew_order_party(order, lead_id, current_user_id, current_user_role)
        is_lead = lead_id is not None and current_user_id == lead_id
        declined = (
            [] if is_lead else (await self._orders.list_declined([order.id])).get(order.id, [])
        )
        # Turned it down once, then booked again: they are the current crew.
        declined = [crew for crew in declined if crew.lead_id != lead_id]
        if crew is None:
            return CrewOrderDetail(
                order=order,
                was_declined=order.declined_at is not None,
                declined_crews=declined,
            )
        # Crews have no chat, so the two sides get each other's number once booked.
        other_id = order.buyer_id if current_user_id == crew.lead_id else crew.lead_id
        other = await self._persons.get_by_id(other_id)
        return CrewOrderDetail(
            order=order,
            crew_name=crew.name,
            contact_name=other.display_name if other else None,
            contact_phone=other.phone if other and not other.is_deleted else None,
            declined_crews=declined,
        )


class ListMyCrewOrdersUseCase:
    """Orders this client has placed."""

    def __init__(self, orders: CrewOrderRepository) -> None:
        self._orders = orders

    async def execute(self, buyer_id: uuid.UUID, *, limit: int, offset: int) -> Sequence[CrewOrder]:
        return await self._orders.list_by_buyer(buyer_id, limit=limit, offset=offset)


class ListAssignedCrewOrdersUseCase:
    """Orders booked with the crew this person leads; none if they lead no crew."""

    def __init__(self, orders: CrewOrderRepository, crews: CrewRepository) -> None:
        self._orders = orders
        self._crews = crews

    async def execute(self, lead_id: uuid.UUID, *, limit: int, offset: int) -> Sequence[CrewOrder]:
        crew = await self._crews.get_by_lead(lead_id)
        if crew is None:
            return []
        return await self._orders.list_by_crew(crew.id, limit=limit, offset=offset)


class ListCrewOrdersForStaffUseCase:
    def __init__(self, orders: CrewOrderRepository) -> None:
        self._orders = orders

    async def execute(self, *, limit: int, offset: int) -> Sequence[StaffCrewOrder]:
        return await self._orders.list_for_staff(limit=limit, offset=offset)


class CloseCrewOrderByStaffUseCase:
    """Staff end an order nobody can finish, for example because one side is
    frozen (ADR-014). Nobody signed it off, so no commission is charged."""

    def __init__(self, orders: CrewOrderRepository, uow: UnitOfWork) -> None:
        self._orders = orders
        self._uow = uow

    async def execute(self, order_id: uuid.UUID, *, staff_id: uuid.UUID, note: str) -> None:
        if not await self._orders.close_by_staff(
            order_id, staff_id=staff_id, note=note, closed_at=utcnow()
        ):
            raise ConflictError("This crew job isn't under way any more.")
        await self._uow.commit()


class CancelCrewOrderUseCase:
    """The client withdraws an order nobody is booked for."""

    def __init__(self, orders: CrewOrderRepository, uow: UnitOfWork) -> None:
        self._orders = orders
        self._uow = uow

    async def execute(self, order_id: uuid.UUID, buyer_id: uuid.UUID) -> CrewOrder:
        order = await self._orders.get_for_update(order_id)
        if order is None:
            raise NotFoundError("Crew order not found")
        if order.buyer_id != buyer_id:
            raise ForbiddenError("Not permitted to cancel this crew order")
        if order.status not in (CrewOrderStatusEnum.REQUESTED, CrewOrderStatusEnum.MATCHED):
            raise ConflictError("A crew is already booked. Call them to change the plan.")
        order.status = CrewOrderStatusEnum.CANCELLED
        await self._orders.save(order)
        await self._uow.commit()
        return order


class GetCrewOrderMatchesUseCase:
    """Run the crew matching engine and return up to 3 ranked crew candidates."""

    def __init__(
        self, orders: CrewOrderRepository, matching: CrewMatchingService, uow: UnitOfWork
    ) -> None:
        self._orders = orders
        self._matching = matching
        self._uow = uow

    async def execute(
        self, order_id: uuid.UUID, current_user_id: uuid.UUID
    ) -> list[CrewMatchCandidate]:
        # Held, so a cancel at the same moment can't be undone by the save below.
        order = await self._orders.get_for_update(order_id)
        if order is None:
            raise NotFoundError("Crew order not found")

        if order.buyer_id != current_user_id:
            raise ForbiddenError("Not permitted to view matches for this crew order")

        if order.status not in (CrewOrderStatusEnum.REQUESTED, CrewOrderStatusEnum.MATCHED):
            raise ConflictError("Crew order is no longer accepting matches")

        candidates = await self._matching.find_top_candidates(order)

        if order.status == CrewOrderStatusEnum.REQUESTED:
            order.status = CrewOrderStatusEnum.MATCHED
            await self._orders.save(order)
            await self._uow.commit()

        return candidates


class GetCrewOrderLedgerUseCase:
    def __init__(
        self,
        orders: CrewOrderRepository,
        crews: CrewRepository,
        ledger: CrewOrderLedgerEntryRepository,
    ) -> None:
        self._orders = orders
        self._crews = crews
        self._ledger = ledger

    async def execute(
        self,
        order_id: uuid.UUID,
        current_user_id: uuid.UUID,
        current_user_role: RoleEnum,
        *,
        limit: int,
        offset: int,
    ) -> Sequence[CrewOrderLedgerEntry]:
        order = await self._orders.get(order_id)
        if order is None:
            raise NotFoundError("Crew order not found")
        lead_id = await get_crew_lead_id(self._crews, order)
        require_crew_order_party(order, lead_id, current_user_id, current_user_role)
        return await self._ledger.list_by_crew_order(order_id, limit=limit, offset=offset)
