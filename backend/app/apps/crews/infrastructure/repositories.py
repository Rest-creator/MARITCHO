import uuid
from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from sqlalchemy import ColumnElement, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.apps.accounts.infrastructure.models import PersonModel
from app.apps.crews.domain.entities import (
    CREW_BUSY_STATUSES,
    Crew,
    CrewMember,
    CrewMembership,
    CrewOrder,
    CrewOrderLedgerEntry,
    CrewOrderStatusEnum,
    DeclinedCrew,
    StaffCrewOrder,
)
from app.apps.crews.domain.repositories import (
    CrewMemberRepository,
    CrewOrderLedgerEntryRepository,
    CrewOrderRepository,
    CrewRepository,
)
from app.apps.crews.infrastructure.models import (
    CrewBookingModel,
    CrewMemberModel,
    CrewModel,
    CrewOrderLedgerEntryModel,
    CrewOrderModel,
)
from app.core.exceptions import IntegrityConflictError
from app.shared_kernel.enums import CurrencyEnum, LedgerEntryTypeEnum, TradeEnum


def _crew_to_entity(model: CrewModel) -> Crew:
    return Crew(id=model.id, lead_id=model.lead_id, name=model.name)


def _crew_member_to_entity(model: CrewMemberModel) -> CrewMember:
    return CrewMember(
        crew_id=model.crew_id, worker_id=model.worker_id, accepted_at=model.accepted_at
    )


def _crew_order_to_entity(model: CrewOrderModel) -> CrewOrder:
    return CrewOrder(
        id=model.id,
        buyer_id=model.buyer_id,
        crew_id=model.crew_id,
        status=model.status,
        trade=model.trade,
        suburb=model.suburb,
        address=model.address,
        landmark_narrative=model.landmark_narrative,
        latitude=model.latitude,
        longitude=model.longitude,
        workers_needed=model.workers_needed,
        problem_description=model.problem_description,
        currency=model.currency,
        labor_amount=model.labor_amount,
        materials_amount=model.materials_amount,
        quote_amount=model.quote_amount,
        completion_note=model.completion_note,
        declined_at=model.declined_at,
        commission_percent=model.commission_percent,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _crew_order_ledger_entry_to_entity(model: CrewOrderLedgerEntryModel) -> CrewOrderLedgerEntry:
    return CrewOrderLedgerEntry(
        id=model.id,
        crew_order_id=model.crew_order_id,
        amount=model.amount,
        entry_type=model.entry_type,
        currency=model.currency,
        external_reference=model.external_reference,
        created_at=model.created_at,
    )


class SqlAlchemyCrewRepository(CrewRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create(self, *, lead_id: uuid.UUID, name: str | None) -> Crew:
        model = CrewModel(lead_id=lead_id, name=name)
        self._db.add(model)
        try:
            await self._db.flush()
        except IntegrityError as exc:
            await self._db.rollback()
            raise IntegrityConflictError(str(exc)) from exc
        return _crew_to_entity(model)

    async def get(self, crew_id: uuid.UUID) -> Crew | None:
        model = await self._db.get(CrewModel, crew_id)
        return _crew_to_entity(model) if model else None

    async def get_by_lead(self, lead_id: uuid.UUID) -> Crew | None:
        result = await self._db.execute(select(CrewModel).where(CrewModel.lead_id == lead_id))
        model = result.scalars().first()
        return _crew_to_entity(model) if model else None

    async def get_for_update(self, crew_id: uuid.UUID) -> Crew | None:
        model = await self._db.scalar(
            select(CrewModel).where(CrewModel.id == crew_id).with_for_update()
        )
        return _crew_to_entity(model) if model else None

    async def list_bookable(self, *, exclude_lead_id: uuid.UUID) -> Sequence[Crew]:
        result = await self._db.execute(
            select(CrewModel)
            .join(PersonModel, PersonModel.id == CrewModel.lead_id)
            .where(PersonModel.frozen_at.is_(None), CrewModel.lead_id != exclude_lead_id)
        )
        return [_crew_to_entity(model) for model in result.scalars().all()]


class SqlAlchemyCrewMemberRepository(CrewMemberRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(
        self, *, crew_id: uuid.UUID, worker_id: uuid.UUID, accepted_at: datetime | None = None
    ) -> CrewMember:
        model = CrewMemberModel(crew_id=crew_id, worker_id=worker_id, accepted_at=accepted_at)
        self._db.add(model)
        try:
            await self._db.flush()
        except IntegrityError as exc:
            await self._db.rollback()
            raise IntegrityConflictError(str(exc)) from exc
        return _crew_member_to_entity(model)

    async def get(self, crew_id: uuid.UUID, worker_id: uuid.UUID) -> CrewMember | None:
        model = await self._db.get(CrewMemberModel, {"crew_id": crew_id, "worker_id": worker_id})
        return _crew_member_to_entity(model) if model else None

    async def remove(self, member: CrewMember) -> None:
        model = await self._db.get(
            CrewMemberModel, {"crew_id": member.crew_id, "worker_id": member.worker_id}
        )
        if model is None:
            return
        await self._db.delete(model)
        await self._db.flush()

    async def accept(self, member: CrewMember, accepted_at: datetime) -> None:
        model = await self._db.get(
            CrewMemberModel, {"crew_id": member.crew_id, "worker_id": member.worker_id}
        )
        if model is not None:
            model.accepted_at = accepted_at
            await self._db.flush()

    async def list_by_crew(self, crew_id: uuid.UUID) -> list[CrewMember]:
        result = await self._db.execute(
            select(CrewMemberModel)
            .where(CrewMemberModel.crew_id == crew_id)
            .order_by(CrewMemberModel.accepted_at.nulls_last(), CrewMemberModel.worker_id)
        )
        return [_crew_member_to_entity(model) for model in result.scalars().all()]

    async def list_memberships(self, worker_id: uuid.UUID) -> list[CrewMembership]:
        result = await self._db.execute(
            select(CrewMemberModel, CrewModel.name, PersonModel.display_name)
            .join(CrewModel, CrewModel.id == CrewMemberModel.crew_id)
            .join(PersonModel, PersonModel.id == CrewModel.lead_id)
            .where(CrewMemberModel.worker_id == worker_id, CrewModel.lead_id != worker_id)
            .order_by(CrewMemberModel.accepted_at.nulls_first(), CrewModel.name)
        )
        return [
            CrewMembership(
                crew_id=member.crew_id,
                crew_name=crew_name,
                lead_name=lead_name,
                is_accepted=member.accepted_at is not None,
            )
            for member, crew_name, lead_name in result.all()
        ]

    async def list_accepted_ids_by_crews(
        self, crew_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, list[uuid.UUID]]:
        if not crew_ids:
            return {}
        result = await self._db.execute(
            select(CrewMemberModel).where(
                CrewMemberModel.crew_id.in_(crew_ids), CrewMemberModel.accepted_at.is_not(None)
            )
        )
        worker_ids_by_crew: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
        for model in result.scalars().all():
            worker_ids_by_crew[model.crew_id].append(model.worker_id)
        return dict(worker_ids_by_crew)


class SqlAlchemyCrewOrderRepository(CrewOrderRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create(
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
        model = CrewOrderModel(
            buyer_id=buyer_id,
            status=CrewOrderStatusEnum.REQUESTED,
            trade=trade,
            suburb=suburb,
            address=address,
            landmark_narrative=landmark_narrative,
            latitude=latitude,
            longitude=longitude,
            workers_needed=workers_needed,
            problem_description=problem_description,
        )
        self._db.add(model)
        await self._db.flush()
        await self._db.refresh(model)
        return _crew_order_to_entity(model)

    async def get(self, order_id: uuid.UUID) -> CrewOrder | None:
        model = await self._db.get(CrewOrderModel, order_id)
        return _crew_order_to_entity(model) if model else None

    async def get_for_update(self, order_id: uuid.UUID) -> CrewOrder | None:
        model = await self._db.scalar(
            select(CrewOrderModel).where(CrewOrderModel.id == order_id).with_for_update()
        )
        return _crew_order_to_entity(model) if model else None

    async def list_by_buyer(
        self, buyer_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[CrewOrder]:
        return await self._list(CrewOrderModel.buyer_id == buyer_id, limit, offset)

    async def list_by_crew(
        self, crew_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[CrewOrder]:
        return await self._list(CrewOrderModel.crew_id == crew_id, limit, offset)

    async def _list(
        self, condition: ColumnElement[bool], limit: int, offset: int
    ) -> Sequence[CrewOrder]:
        result = await self._db.execute(
            select(CrewOrderModel)
            .where(condition)
            .order_by(CrewOrderModel.created_at.desc(), CrewOrderModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [_crew_order_to_entity(model) for model in result.scalars().all()]

    async def list_for_staff(self, *, limit: int, offset: int) -> Sequence[StaffCrewOrder]:
        buyer, lead = aliased(PersonModel), aliased(PersonModel)
        result = await self._db.execute(
            select(
                CrewOrderModel,
                CrewModel.name,
                buyer.display_name,
                buyer.phone,
                lead.display_name,
                lead.phone,
            )
            .join(buyer, buyer.id == CrewOrderModel.buyer_id)
            .outerjoin(CrewModel, CrewModel.id == CrewOrderModel.crew_id)
            .outerjoin(lead, lead.id == CrewModel.lead_id)
            .order_by(CrewOrderModel.created_at.desc(), CrewOrderModel.id)
            .limit(limit)
            .offset(offset)
        )
        rows = result.all()
        declined = await self.list_declined([row[0].id for row in rows])
        return [
            StaffCrewOrder(
                order=_crew_order_to_entity(model),
                crew_name=crew_name,
                buyer_name=buyer_name,
                buyer_phone=buyer_phone,
                lead_name=lead_name,
                lead_phone=lead_phone,
                declined_crews=declined.get(model.id, []),
            )
            for model, crew_name, buyer_name, buyer_phone, lead_name, lead_phone in rows
        ]

    async def save(self, order: CrewOrder) -> None:
        model = await self._db.get(CrewOrderModel, order.id)
        if model is None:
            return
        model.crew_id = order.crew_id
        model.status = order.status
        model.currency = order.currency
        model.labor_amount = order.labor_amount
        model.materials_amount = order.materials_amount
        model.quote_amount = order.quote_amount
        model.completion_note = order.completion_note
        model.declined_at = order.declined_at
        model.commission_percent = order.commission_percent
        await self._db.flush()

    async def add_booking(self, order: CrewOrder, lead_id: uuid.UUID, booked_at: datetime) -> None:
        self._db.add(
            CrewBookingModel(
                crew_order_id=order.id,
                crew_id=order.crew_id,
                lead_id=lead_id,
                booked_at=booked_at,
            )
        )
        await self._db.flush()

    async def decline_booking(self, order_id: uuid.UUID, declined_at: datetime) -> None:
        await self._db.execute(
            update(CrewBookingModel)
            .where(
                CrewBookingModel.crew_order_id == order_id,
                CrewBookingModel.declined_at.is_(None),
            )
            .values(declined_at=declined_at)
        )

    async def list_declined(
        self, order_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, list[DeclinedCrew]]:
        rows = await self._db.execute(
            select(
                CrewBookingModel.crew_order_id,
                CrewBookingModel.lead_id,
                CrewModel.name,
                PersonModel.display_name,
                PersonModel.phone,
            )
            .join(CrewModel, CrewModel.id == CrewBookingModel.crew_id)
            .join(PersonModel, PersonModel.id == CrewBookingModel.lead_id)
            .where(
                CrewBookingModel.crew_order_id.in_(order_ids),
                CrewBookingModel.declined_at.is_not(None),
            )
            .order_by(CrewBookingModel.declined_at.desc())
        )
        latest: dict[uuid.UUID, dict[uuid.UUID, DeclinedCrew]] = defaultdict(dict)
        for order_id, lead_id, crew_name, lead_name, lead_phone in rows.all():
            latest[order_id].setdefault(
                lead_id, DeclinedCrew(lead_id, crew_name, lead_name, lead_phone)
            )
        return {order_id: list(crews.values()) for order_id, crews in latest.items()}

    async def close_by_staff(
        self, order_id: uuid.UUID, *, staff_id: uuid.UUID, note: str, closed_at: datetime
    ) -> bool:
        closed_id = await self._db.scalar(
            update(CrewOrderModel)
            .where(CrewOrderModel.id == order_id, CrewOrderModel.status.in_(CREW_BUSY_STATUSES))
            .values(
                status=CrewOrderStatusEnum.CANCELLED,
                closed_by_id=staff_id,
                closed_at=closed_at,
                staff_note=note,
            )
            .returning(CrewOrderModel.id)
        )
        return closed_id is not None

    async def is_crew_busy(self, crew_id: uuid.UUID) -> bool:
        result = await self._db.execute(
            select(CrewOrderModel.id)
            .where(CrewOrderModel.crew_id == crew_id, CrewOrderModel.status.in_(CREW_BUSY_STATUSES))
            .limit(1)
        )
        return result.first() is not None

    async def get_busy_crew_ids(self, crew_ids: Sequence[uuid.UUID]) -> set[uuid.UUID]:
        if not crew_ids:
            return set()
        result = await self._db.execute(
            select(CrewOrderModel.crew_id.distinct()).where(
                CrewOrderModel.crew_id.in_(crew_ids), CrewOrderModel.status.in_(CREW_BUSY_STATUSES)
            )
        )
        return {crew_id for crew_id in result.scalars().all() if crew_id is not None}


class SqlAlchemyCrewOrderLedgerEntryRepository(CrewOrderLedgerEntryRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(
        self,
        *,
        crew_order_id: uuid.UUID,
        amount: Decimal,
        entry_type: LedgerEntryTypeEnum,
        currency: CurrencyEnum,
        external_reference: str | None = None,
    ) -> CrewOrderLedgerEntry:
        model = CrewOrderLedgerEntryModel(
            crew_order_id=crew_order_id,
            amount=amount,
            entry_type=entry_type,
            currency=currency,
            external_reference=external_reference,
        )
        self._db.add(model)
        await self._db.flush()
        return _crew_order_ledger_entry_to_entity(model)

    async def list_by_crew_order(
        self, crew_order_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[CrewOrderLedgerEntry]:
        result = await self._db.execute(
            select(CrewOrderLedgerEntryModel)
            .where(CrewOrderLedgerEntryModel.crew_order_id == crew_order_id)
            .order_by(CrewOrderLedgerEntryModel.created_at)
            .limit(limit)
            .offset(offset)
        )
        return [_crew_order_ledger_entry_to_entity(model) for model in result.scalars().all()]
