"""What the rest of Maritcho may ask about commission and Premium."""

import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.billing.domain.entities import CommissionEntry, CommissionKindEnum
from app.apps.billing.domain.rules import commission_on
from app.apps.billing.infrastructure.models import CommissionEntryModel, PremiumPeriodModel
from app.apps.billing.infrastructure.repositories import (
    SqlAlchemyBillingSettingsRepository,
    SqlAlchemyCommissionRepository,
)
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import CurrencyEnum
from app.shared_kernel.ports import CommissionPort, PremiumPort
from app.shared_kernel.work import WorkRef

# Commission is counted in US dollars, so a price in ZWG can't be charged.
_DOLLARS = (CurrencyEnum.USD, CurrencyEnum.ECOCASH)


class CommissionAdapter(CommissionPort):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._settings = SqlAlchemyBillingSettingsRepository(db)
        self._commission = SqlAlchemyCommissionRepository(db)

    async def percent_for_new_work(self, currency: CurrencyEnum) -> Decimal | None:
        settings = await self._settings.current()
        if not settings.is_live or settings.commission_percent == 0 or currency not in _DOLLARS:
            return None
        return settings.commission_percent

    async def charge(
        self, *, work: WorkRef, worker_id: uuid.UUID, price: Decimal, percent: Decimal | None
    ) -> None:
        amount = commission_on(price, percent) if percent is not None else Decimal(0)
        if amount <= 0:
            return
        await self._commission.add(
            CommissionEntry(
                id=uuid.uuid4(),
                kind=CommissionKindEnum.CHARGE,
                amount=amount,
                note=None,
                created_at=utcnow(),
                job_id=work.job_id,
                crew_order_id=work.crew_order_id,
                price=price,
                percent=percent,
            ),
            worker_id=worker_id,
            recorded_by=None,
        )

    async def get_blocked_ids(self, worker_ids: set[uuid.UUID]) -> set[uuid.UUID]:
        if not worker_ids:
            return set()
        settings = await self._settings.current()
        if not settings.is_live:
            return set()
        rows = await self._db.scalars(
            select(CommissionEntryModel.worker_id)
            .where(CommissionEntryModel.worker_id.in_(worker_ids))
            .group_by(CommissionEntryModel.worker_id)
            .having(func.sum(CommissionEntryModel.amount) >= settings.owing_limit)
        )
        return set(rows.all())


class PremiumAdapter(PremiumPort):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._settings = SqlAlchemyBillingSettingsRepository(db)

    async def get_premium_ids(self, person_ids: set[uuid.UUID]) -> set[uuid.UUID]:
        if not person_ids:
            return set()
        now = utcnow()
        rows = await self._db.scalars(
            select(PremiumPeriodModel.person_id).where(
                PremiumPeriodModel.person_id.in_(person_ids),
                PremiumPeriodModel.cancelled_at.is_(None),
                PremiumPeriodModel.starts_at <= now,
                PremiumPeriodModel.ends_at > now,
            )
        )
        return set(rows.all())

    async def can_use_premium(self, person_id: uuid.UUID) -> bool:
        if not (await self._settings.current()).is_live:
            return True
        return person_id in await self.get_premium_ids({person_id})
