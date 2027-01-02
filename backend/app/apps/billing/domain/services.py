import uuid
from collections.abc import Sequence
from datetime import timedelta
from decimal import Decimal

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.domain.repositories import PersonRepository
from app.apps.billing.domain.entities import (
    BillingOverview,
    BillingSettings,
    CommissionEntry,
    CommissionKindEnum,
    MyBilling,
    PersonBilling,
    PremiumPeriod,
    SpendingLine,
)
from app.apps.billing.domain.repositories import (
    BillingSettingsRepository,
    CommissionRepository,
    PremiumRepository,
    SpendingRepository,
)
from app.apps.billing.domain.rules import add_months, is_blocked, month_bounds
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    IntegrityConflictError,
    NotFoundError,
    ValidationConflictError,
)
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import RoleEnum
from app.shared_kernel.ports import PremiumPort
from app.shared_kernel.unit_of_work import UnitOfWork

_RECENT_ENTRIES = 50
_OVERVIEW_DAYS = 30
_MAX_OWING_ROWS = 200


class GetMyBillingUseCase:
    def __init__(
        self,
        settings: BillingSettingsRepository,
        commission: CommissionRepository,
        premium: PremiumRepository,
    ) -> None:
        self._settings = settings
        self._commission = commission
        self._premium = premium

    async def execute(self, person_id: uuid.UUID) -> MyBilling:
        settings = await self._settings.current()
        owed = await self._commission.owed(person_id)
        return MyBilling(
            settings=settings,
            owed=owed,
            is_blocked=is_blocked(owed, settings),
            premium_until=await self._premium.active_until(person_id, utcnow()),
        )


class ListMyCommissionUseCase:
    def __init__(self, commission: CommissionRepository) -> None:
        self._commission = commission

    async def execute(
        self, worker_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[CommissionEntry]:
        return await self._commission.list_for(worker_id, limit=limit, offset=offset)


class GetSpendingReportUseCase:
    def __init__(self, spending: SpendingRepository, premium: PremiumPort) -> None:
        self._spending = spending
        self._premium = premium

    async def execute(self, buyer_id: uuid.UUID, year: int, month: int) -> Sequence[SpendingLine]:
        if not await self._premium.can_use_premium(buyer_id):
            raise ForbiddenError("The spending report is part of Premium.")
        start, end = month_bounds(year, month)
        return await self._spending.finished_between(buyer_id, start, end)


class GetBillingSettingsUseCase:
    def __init__(self, settings: BillingSettingsRepository) -> None:
        self._settings = settings

    async def execute(self) -> BillingSettings:
        return await self._settings.current()


class SaveBillingSettingsUseCase:
    """New rates apply from now on: each job keeps the rate it was hired at."""

    def __init__(self, settings: BillingSettingsRepository, uow: UnitOfWork) -> None:
        self._settings = settings
        self._uow = uow

    async def execute(self, settings: BillingSettings, *, staff_id: uuid.UUID) -> BillingSettings:
        if (await self._settings.current()).is_live and not settings.is_live:
            raise ValidationConflictError(
                "People already owe money, so there must be a number to pay. Change it instead."
            )
        await self._settings.add(settings, staff_id=staff_id)
        await self._uow.commit()
        return settings


class GetBillingOverviewUseCase:
    def __init__(
        self,
        settings: BillingSettingsRepository,
        commission: CommissionRepository,
        premium: PremiumRepository,
    ) -> None:
        self._settings = settings
        self._commission = commission
        self._premium = premium

    async def execute(self) -> BillingOverview:
        now = utcnow()
        since = now - timedelta(days=_OVERVIEW_DAYS)
        settings = await self._settings.current()
        paid = await self._commission.total_of(CommissionKindEnum.PAYMENT, since=since)
        return BillingOverview(
            settings=settings,
            owed_total=await self._commission.owed_total(),
            commission_paid=-paid,
            premium_paid=await self._premium.paid_since(since),
            premium_people=await self._premium.count_active(now),
            owing=list(
                await self._commission.list_owing(settings, limit=_MAX_OWING_ROWS, offset=0)
            ),
        )


class GetPersonBillingUseCase:
    def __init__(
        self,
        settings: BillingSettingsRepository,
        commission: CommissionRepository,
        premium: PremiumRepository,
    ) -> None:
        self._settings = settings
        self._commission = commission
        self._premium = premium

    async def execute(self, person_id: uuid.UUID) -> PersonBilling:
        owed = await self._commission.owed(person_id)
        return PersonBilling(
            owed=owed,
            is_blocked=is_blocked(owed, await self._settings.current()),
            premium_until=await self._premium.active_until(person_id, utcnow()),
            entries=list(
                await self._commission.list_for(person_id, limit=_RECENT_ENTRIES, offset=0)
            ),
            premium=list(await self._premium.list_for(person_id)),
        )


async def _customer(persons: PersonRepository, person_id: uuid.UUID) -> Person:
    person = await persons.get_by_id(person_id)
    if person is None:
        raise NotFoundError("Person not found")
    return person


class RecordCommissionUseCase:
    """Staff write down a payment, take something off, or correct a mistake."""

    def __init__(
        self, commission: CommissionRepository, persons: PersonRepository, uow: UnitOfWork
    ) -> None:
        self._commission = commission
        self._persons = persons
        self._uow = uow

    async def execute(
        self,
        *,
        person_id: uuid.UUID,
        staff_id: uuid.UUID,
        kind: CommissionKindEnum,
        amount: Decimal,
        note: str,
    ) -> None:
        if kind == CommissionKindEnum.CHARGE:
            raise ValidationConflictError("Only a finished job is charged commission")
        person = await _customer(self._persons, person_id)
        if not person.acts_as(RoleEnum.WORKER, RoleEnum.AGGREGATOR):
            raise ValidationConflictError("Only workers and crew leaders pay commission")
        adds = kind == CommissionKindEnum.CORRECTION
        entry = CommissionEntry(
            id=uuid.uuid4(),
            kind=kind,
            amount=amount if adds else -amount,
            # Codes are typed from a phone, so case can't make two of one.
            note=note.upper() if kind == CommissionKindEnum.PAYMENT else note,
            created_at=utcnow(),
        )
        try:
            await self._commission.add(entry, worker_id=person_id, recorded_by=staff_id)
        except IntegrityConflictError as error:
            raise ConflictError("A payment with this reference is already recorded") from error
        await self._uow.commit()


class AddPremiumUseCase:
    """Staff switch Premium on after the payment arrives. Paying again early
    adds to the end, so nobody loses days."""

    def __init__(
        self,
        settings: BillingSettingsRepository,
        premium: PremiumRepository,
        persons: PersonRepository,
        uow: UnitOfWork,
    ) -> None:
        self._settings = settings
        self._premium = premium
        self._persons = persons
        self._uow = uow

    async def execute(
        self, *, person_id: uuid.UUID, staff_id: uuid.UUID, months: int, reference: str
    ) -> PremiumPeriod:
        # Held, so two payments recorded together follow each other instead of overlapping.
        person = await self._persons.get_for_update(person_id)
        if person is None:
            raise NotFoundError("Person not found")
        if not person.acts_as(RoleEnum.BUYER):
            raise ValidationConflictError("Premium is for people who hire")
        now = utcnow()
        settings = await self._settings.current()
        starts_at = await self._premium.active_until(person_id, now) or now
        period = PremiumPeriod(
            id=uuid.uuid4(),
            starts_at=starts_at,
            ends_at=add_months(starts_at, months),
            amount=settings.premium_price * months,
            reference=reference.upper(),
            created_at=now,
        )
        try:
            await self._premium.add(period, person_id=person_id, recorded_by=staff_id)
        except IntegrityConflictError as error:
            raise ConflictError("A payment with this reference is already recorded") from error
        await self._uow.commit()
        return period


class CancelPremiumUseCase:
    """Undo a payment recorded by mistake, or stop Premium early."""

    def __init__(self, premium: PremiumRepository, uow: UnitOfWork) -> None:
        self._premium = premium
        self._uow = uow

    async def execute(self, period_id: uuid.UUID, *, staff_id: uuid.UUID) -> None:
        if not await self._premium.cancel(period_id, staff_id=staff_id, now=utcnow()):
            raise ConflictError("This was already cancelled")
        await self._uow.commit()
