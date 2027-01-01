import uuid
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.infrastructure.models import PersonModel
from app.apps.billing.domain.entities import (
    BillingSettings,
    CommissionEntry,
    CommissionKindEnum,
    OwingWorker,
    PremiumPeriod,
)
from app.apps.billing.domain.repositories import (
    BillingSettingsRepository,
    CommissionRepository,
    PremiumRepository,
)
from app.apps.billing.domain.rules import is_blocked
from app.apps.billing.infrastructure.models import (
    BillingSettingsModel,
    CommissionEntryModel,
    PremiumPeriodModel,
)
from app.core.exceptions import IntegrityConflictError
from app.shared_kernel.clock import utcnow

_ZERO = Decimal("0.00")
_OWED = func.sum(CommissionEntryModel.amount)


async def _flush(db: AsyncSession) -> None:
    try:
        await db.flush()
    except IntegrityError as error:
        await db.rollback()
        raise IntegrityConflictError(str(error)) from error


class SqlAlchemyBillingSettingsRepository(BillingSettingsRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def current(self) -> BillingSettings:
        model = await self._db.scalar(
            select(BillingSettingsModel).order_by(BillingSettingsModel.id.desc()).limit(1)
        )
        if model is None:
            return BillingSettings()
        return BillingSettings(
            commission_percent=model.commission_percent,
            owing_limit=model.owing_limit,
            premium_price=model.premium_price,
            pay_to_phone=model.pay_to_phone,
            pay_to_name=model.pay_to_name,
        )

    async def add(self, settings: BillingSettings, *, staff_id: uuid.UUID) -> None:
        self._db.add(
            BillingSettingsModel(
                commission_percent=settings.commission_percent,
                owing_limit=settings.owing_limit,
                premium_price=settings.premium_price,
                pay_to_phone=settings.pay_to_phone,
                pay_to_name=settings.pay_to_name,
                created_at=utcnow(),
                created_by=staff_id,
            )
        )
        await _flush(self._db)


class SqlAlchemyCommissionRepository(CommissionRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(
        self, entry: CommissionEntry, *, worker_id: uuid.UUID, recorded_by: uuid.UUID | None
    ) -> None:
        self._db.add(
            CommissionEntryModel(
                id=entry.id,
                worker_id=worker_id,
                kind=entry.kind,
                amount=entry.amount,
                job_id=entry.job_id,
                crew_order_id=entry.crew_order_id,
                price=entry.price,
                percent=entry.percent,
                note=entry.note,
                recorded_by=recorded_by,
                created_at=entry.created_at,
            )
        )
        await _flush(self._db)

    async def owed(self, worker_id: uuid.UUID) -> Decimal:
        total = await self._db.scalar(
            select(_OWED).where(CommissionEntryModel.worker_id == worker_id)
        )
        return total or _ZERO

    async def list_for(
        self, worker_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[CommissionEntry]:
        rows = await self._db.scalars(
            select(CommissionEntryModel)
            .where(CommissionEntryModel.worker_id == worker_id)
            .order_by(CommissionEntryModel.created_at.desc(), CommissionEntryModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [
            CommissionEntry(
                id=model.id,
                kind=model.kind,
                amount=model.amount,
                note=model.note,
                created_at=model.created_at,
                job_id=model.job_id,
                crew_order_id=model.crew_order_id,
                price=model.price,
                percent=model.percent,
            )
            for model in rows.all()
        ]

    async def list_owing(
        self, settings: BillingSettings, *, limit: int, offset: int
    ) -> Sequence[OwingWorker]:
        rows = await self._db.execute(
            select(PersonModel.id, PersonModel.display_name, PersonModel.phone, _OWED)
            .join(CommissionEntryModel, CommissionEntryModel.worker_id == PersonModel.id)
            .group_by(PersonModel.id)
            .having(_OWED > 0)
            .order_by(_OWED.desc(), PersonModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [
            OwingWorker(
                person_id=person_id,
                name=name,
                phone=phone,
                owed=owed,
                is_blocked=is_blocked(owed, settings),
            )
            for person_id, name, phone, owed in rows.all()
        ]

    async def owed_total(self) -> Decimal:
        """Money still to come in; someone who paid ahead doesn't hide another's debt."""
        balances = (
            select(_OWED.label("owed"))
            .group_by(CommissionEntryModel.worker_id)
            .having(_OWED > 0)
            .subquery()
        )
        return await self._db.scalar(select(func.sum(balances.c.owed))) or _ZERO

    async def total_of(self, kind: CommissionKindEnum, *, since: datetime) -> Decimal:
        total = await self._db.scalar(
            select(_OWED).where(
                CommissionEntryModel.kind == kind, CommissionEntryModel.created_at >= since
            )
        )
        return total or _ZERO


class SqlAlchemyPremiumRepository(PremiumRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(
        self, period: PremiumPeriod, *, person_id: uuid.UUID, recorded_by: uuid.UUID
    ) -> None:
        self._db.add(
            PremiumPeriodModel(
                id=period.id,
                person_id=person_id,
                starts_at=period.starts_at,
                ends_at=period.ends_at,
                amount=period.amount,
                reference=period.reference,
                recorded_by=recorded_by,
                created_at=period.created_at,
            )
        )
        await _flush(self._db)

    async def active_until(self, person_id: uuid.UUID, now: datetime) -> datetime | None:
        rows = await self._db.execute(
            select(PremiumPeriodModel.starts_at, PremiumPeriodModel.ends_at)
            .where(
                PremiumPeriodModel.person_id == person_id,
                PremiumPeriodModel.cancelled_at.is_(None),
                PremiumPeriodModel.ends_at > now,
            )
            .order_by(PremiumPeriodModel.starts_at)
        )
        until: datetime | None = None
        for starts_at, ends_at in rows.all():
            # A gap, left by a cancelled period, ends the run.
            if starts_at > (until or now):
                break
            until = max(until or ends_at, ends_at)
        return until

    async def list_for(self, person_id: uuid.UUID) -> Sequence[PremiumPeriod]:
        rows = await self._db.scalars(
            select(PremiumPeriodModel)
            .where(PremiumPeriodModel.person_id == person_id)
            .order_by(PremiumPeriodModel.created_at.desc(), PremiumPeriodModel.id)
        )
        return [
            PremiumPeriod(
                id=model.id,
                starts_at=model.starts_at,
                ends_at=model.ends_at,
                amount=model.amount,
                reference=model.reference,
                created_at=model.created_at,
                cancelled_at=model.cancelled_at,
            )
            for model in rows.all()
        ]

    async def cancel(self, period_id: uuid.UUID, *, staff_id: uuid.UUID, now: datetime) -> bool:
        cancelled = await self._db.scalar(
            update(PremiumPeriodModel)
            .where(PremiumPeriodModel.id == period_id, PremiumPeriodModel.cancelled_at.is_(None))
            .values(cancelled_at=now, cancelled_by=staff_id)
            .returning(PremiumPeriodModel.id)
        )
        return cancelled is not None

    async def count_active(self, now: datetime) -> int:
        return (
            await self._db.scalar(
                select(func.count(PremiumPeriodModel.person_id.distinct())).where(
                    PremiumPeriodModel.cancelled_at.is_(None),
                    PremiumPeriodModel.starts_at <= now,
                    PremiumPeriodModel.ends_at > now,
                )
            )
            or 0
        )

    async def paid_since(self, since: datetime) -> Decimal:
        total = await self._db.scalar(
            select(func.sum(PremiumPeriodModel.amount)).where(
                PremiumPeriodModel.cancelled_at.is_(None), PremiumPeriodModel.created_at >= since
            )
        )
        return total or _ZERO
