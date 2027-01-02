import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.infrastructure.models import PersonModel
from app.apps.billing.domain.entities import SpendingLine
from app.apps.billing.domain.repositories import SpendingRepository
from app.apps.crews.infrastructure.models import (
    CrewModel,
    CrewOrderLedgerEntryModel,
    CrewOrderModel,
)
from app.apps.jobs.infrastructure.models import JobModel, RecordEntryModel
from app.shared_kernel.enums import LedgerEntryTypeEnum


class SqlAlchemySpendingRepository(SpendingRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def finished_between(
        self, buyer_id: uuid.UUID, start: datetime, end: datetime
    ) -> Sequence[SpendingLine]:
        signed_off = RecordEntryModel.signed_off_at
        jobs = await self._db.execute(
            select(JobModel, signed_off, PersonModel.display_name)
            .join(RecordEntryModel, RecordEntryModel.job_id == JobModel.id)
            .join(PersonModel, PersonModel.id == RecordEntryModel.worker_id)
            .where(JobModel.buyer_id == buyer_id, signed_off >= start, signed_off < end)
        )
        # Crew orders have no sign-off time of their own; RELEASED is written with it.
        released = CrewOrderLedgerEntryModel.created_at
        crews = await self._db.execute(
            select(CrewOrderModel, released, CrewModel.name, PersonModel.display_name)
            .join(
                CrewOrderLedgerEntryModel,
                CrewOrderLedgerEntryModel.crew_order_id == CrewOrderModel.id,
            )
            .join(CrewModel, CrewModel.id == CrewOrderModel.crew_id)
            .join(PersonModel, PersonModel.id == CrewModel.lead_id)
            .where(
                CrewOrderModel.buyer_id == buyer_id,
                CrewOrderLedgerEntryModel.entry_type == LedgerEntryTypeEnum.RELEASED,
                released >= start,
                released < end,
            )
        )
        lines = [_line(job, at, name, is_crew=False) for job, at, name in jobs.all()]
        lines += [
            _line(order, at, crew_name or lead_name, is_crew=True)
            for order, at, crew_name, lead_name in crews.all()
        ]
        return sorted(lines, key=lambda line: line.finished_at)


def _line(
    work: JobModel | CrewOrderModel,
    finished_at: datetime | None,
    worker_name: str | None,
    *,
    is_crew: bool,
) -> SpendingLine:
    assert finished_at is not None, "the month filter leaves these out"
    assert work.quote_amount is not None, "finished work has an agreed price"
    assert work.labor_amount is not None and work.materials_amount is not None
    assert work.currency is not None
    return SpendingLine(
        finished_at=finished_at,
        trade=work.trade,
        suburb=work.suburb,
        worker_name=worker_name,
        is_crew=is_crew,
        labor_amount=work.labor_amount,
        materials_amount=work.materials_amount,
        total_amount=work.quote_amount,
        currency=work.currency,
    )
