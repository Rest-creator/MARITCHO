import uuid
from decimal import Decimal

from app.apps.crews.domain.entities import (
    CrewOrder,
    CrewOrderStatusEnum,
)
from app.apps.crews.domain.matching import CrewMatchingService
from app.apps.crews.domain.repositories import (
    CrewOrderLedgerEntryRepository,
    CrewOrderRepository,
    CrewRepository,
)
from app.apps.crews.domain.services.access import get_crew_lead_id
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationConflictError,
)
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import CurrencyEnum, LedgerEntryTypeEnum
from app.shared_kernel.ports import CommissionPort, PremiumPort
from app.shared_kernel.unit_of_work import UnitOfWork
from app.shared_kernel.work import WorkRef


class BookCrewOrderUseCase:
    """Book a matched crew. The crew becomes unavailable (as a whole) for other
    orders until this one completes. Takes no money (ADR-016). For employers
    with Premium (ADR-017)."""

    def __init__(
        self,
        orders: CrewOrderRepository,
        crews: CrewRepository,
        matching: CrewMatchingService,
        commission: CommissionPort,
        premium: PremiumPort,
        uow: UnitOfWork,
    ) -> None:
        self._orders = orders
        self._crews = crews
        self._matching = matching
        self._commission = commission
        self._premium = premium
        self._uow = uow

    async def execute(
        self,
        *,
        order_id: uuid.UUID,
        buyer_id: uuid.UUID,
        crew_id: uuid.UUID,
        currency: CurrencyEnum,
    ) -> CrewOrder:
        order = await self._orders.get_for_update(order_id)
        if order is None:
            raise NotFoundError("Crew order not found")

        if order.buyer_id != buyer_id:
            raise ForbiddenError("Not permitted to book this crew order")

        if order.status != CrewOrderStatusEnum.MATCHED:
            raise ConflictError("Crew order must be MATCHED before it can be booked")

        if not await self._premium.can_use_premium(buyer_id):
            raise ForbiddenError("Booking a crew is part of Premium.")

        crew = await self._crews.get_for_update(crew_id)
        if crew is None:
            raise ValidationConflictError("crew_id does not refer to a registered crew")

        if await self._orders.is_crew_busy(crew.id):
            raise ConflictError("Crew is already committed to another active order")

        # People can leave a crew, or get busy, after the client saw it.
        if not await self._matching.can_fill(order, crew.id):
            raise ConflictError("This crew can't fill the order any more. Choose another crew.")

        order.crew_id = crew.id
        order.status = CrewOrderStatusEnum.BOOKED
        order.currency = currency
        order.commission_percent = await self._commission.percent_for_new_work(currency)
        order.declined_at = None
        await self._orders.save(order)
        await self._orders.add_booking(order, crew.lead_id, utcnow())
        await self._uow.commit()
        return order


class DeclineCrewOrderUseCase:
    """The booked crew's lead turns the work down before it starts, and the
    client can pick another crew."""

    def __init__(
        self,
        orders: CrewOrderRepository,
        crews: CrewRepository,
        uow: UnitOfWork,
    ) -> None:
        self._orders = orders
        self._crews = crews
        self._uow = uow

    async def execute(self, order_id: uuid.UUID, lead_id: uuid.UUID) -> None:
        order = await self._orders.get_for_update(order_id)
        if order is None:
            raise NotFoundError("Crew order not found")
        if await get_crew_lead_id(self._crews, order) != lead_id:
            raise ForbiddenError("Not permitted to decline this crew order")
        if order.status != CrewOrderStatusEnum.BOOKED:
            raise ConflictError("The work has already started")

        order.crew_id = None
        order.currency = None
        order.commission_percent = None
        order.declined_at = utcnow()
        order.status = CrewOrderStatusEnum.MATCHED
        await self._orders.save(order)
        await self._orders.decline_booking(order.id, order.declined_at)
        await self._uow.commit()


class SubmitCrewOrderQuoteUseCase:
    """The booked crew's lead submits their on-site price assessment."""

    def __init__(
        self,
        orders: CrewOrderRepository,
        crews: CrewRepository,
        ledger: CrewOrderLedgerEntryRepository,
        uow: UnitOfWork,
    ) -> None:
        self._orders = orders
        self._crews = crews
        self._ledger = ledger
        self._uow = uow

    async def execute(
        self,
        *,
        order_id: uuid.UUID,
        current_user_id: uuid.UUID,
        labor_amount: Decimal,
        materials_amount: Decimal,
    ) -> CrewOrder:
        order = await self._orders.get_for_update(order_id)
        if order is None:
            raise NotFoundError("Crew order not found")

        lead_id = await get_crew_lead_id(self._crews, order)
        if lead_id is None or current_user_id != lead_id:
            raise ForbiddenError("Not permitted to submit a quote for this crew order")

        if order.status != CrewOrderStatusEnum.BOOKED:
            raise ConflictError("Crew order must be BOOKED before a quote can be submitted")

        quote_amount = labor_amount + materials_amount
        assert order.currency is not None, "BOOKED implies a currency was set"
        order.labor_amount = labor_amount
        order.materials_amount = materials_amount
        order.quote_amount = quote_amount
        order.status = CrewOrderStatusEnum.IN_PROGRESS
        await self._orders.save(order)
        await self._ledger.add(
            crew_order_id=order.id,
            amount=quote_amount,
            entry_type=LedgerEntryTypeEnum.BALANCE_COMMITTED,
            currency=order.currency,
        )
        await self._uow.commit()
        return order


class CompleteCrewOrderUseCase:
    """Buyer signs off; RELEASED records the price they signed for. No per-worker RecordEntry is
    written for crew orders, and no per-worker standing recompute either —
    crew booking commits the whole crew as one unit and doesn't track which
    members actually worked (see database_schema_design.md)."""

    def __init__(
        self,
        orders: CrewOrderRepository,
        crews: CrewRepository,
        ledger: CrewOrderLedgerEntryRepository,
        commission: CommissionPort,
        uow: UnitOfWork,
    ) -> None:
        self._orders = orders
        self._crews = crews
        self._ledger = ledger
        self._commission = commission
        self._uow = uow

    async def execute(
        self, *, order_id: uuid.UUID, buyer_id: uuid.UUID, what_was_done: str
    ) -> CrewOrder:
        order = await self._orders.get_for_update(order_id)
        if order is None:
            raise NotFoundError("Crew order not found")

        if order.buyer_id != buyer_id:
            raise ForbiddenError("Not permitted to complete this crew order")

        if order.status != CrewOrderStatusEnum.IN_PROGRESS:
            raise ConflictError("Crew order must be IN_PROGRESS before it can be completed")

        assert order.currency is not None, "IN_PROGRESS implies a currency was set"
        assert order.quote_amount is not None, "IN_PROGRESS implies a quote was submitted"
        order.completion_note = what_was_done
        order.status = CrewOrderStatusEnum.COMPLETED
        await self._orders.save(order)
        await self._ledger.add(
            crew_order_id=order.id,
            amount=order.quote_amount,
            entry_type=LedgerEntryTypeEnum.RELEASED,
            currency=order.currency,
        )
        lead_id = await get_crew_lead_id(self._crews, order)
        assert lead_id is not None, "IN_PROGRESS implies a booked crew"
        await self._commission.charge(
            work=WorkRef(crew_order_id=order.id),
            worker_id=lead_id,
            price=order.quote_amount,
            percent=order.commission_percent,
        )
        await self._uow.commit()
        return order
