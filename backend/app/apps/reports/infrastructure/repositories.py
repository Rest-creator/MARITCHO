import uuid
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.apps.accounts.infrastructure.models import PersonModel
from app.apps.crews.infrastructure.models import CrewBookingModel, CrewOrderModel
from app.apps.jobs.domain.entities import JobStatusEnum
from app.apps.jobs.infrastructure.models import JobModel
from app.apps.reports.domain.entities import (
    PersonReport,
    ReportContext,
    ReportKindEnum,
    ReportOutcomeEnum,
    ReportPerson,
    StaffReport,
)
from app.apps.reports.domain.repositories import (
    PersonReportRepository,
    ReportContextPort,
)
from app.apps.reports.infrastructure.models import PersonReportModel
from app.core.exceptions import IntegrityConflictError
from app.shared_kernel.enums import RoleEnum
from app.shared_kernel.work import WorkRef

# A MATCHED job can already carry a suggested worker who hasn't been hired.
_HIRED_JOB = (
    JobStatusEnum.BOOKED,
    JobStatusEnum.IN_PROGRESS,
    JobStatusEnum.DISPUTED,
    JobStatusEnum.COMPLETED,
    # Only staff cancel a job, and only once someone is hired.
    JobStatusEnum.CANCELLED,
)


def _is_about(work: WorkRef) -> ColumnElement[bool]:
    if work.job_id is not None:
        return PersonReportModel.job_id == work.job_id
    return PersonReportModel.crew_order_id == work.crew_order_id


def _to_entity(model: PersonReportModel) -> PersonReport:
    return PersonReport(
        id=model.id,
        work=(
            WorkRef(job_id=model.job_id, crew_order_id=model.crew_order_id)
            if model.job_id or model.crew_order_id
            else None
        ),
        reporter_id=model.reporter_id,
        subject_id=model.subject_id,
        reason=model.reason,
        details=model.details,
        created_at=model.created_at,
        closed_at=model.closed_at,
        outcome=model.outcome,
        staff_note=model.staff_note,
        kind=model.kind,
    )


def _person(model: PersonModel) -> ReportPerson:
    return ReportPerson(id=model.id, name=model.display_name, phone=model.phone)


def _subject_person(report: PersonReportModel, model: PersonModel) -> ReportPerson:
    """Their kept contact, if they deleted their account with this report open."""
    person = _person(model)
    if report.subject_phone is None:
        return person
    return ReportPerson(id=model.id, name=report.subject_name, phone=report.subject_phone)


class SqlAlchemyPersonReportRepository(PersonReportRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(self, report: PersonReport) -> None:
        self._db.add(
            PersonReportModel(
                id=report.id,
                kind=report.kind,
                job_id=report.work.job_id if report.work else None,
                crew_order_id=report.work.crew_order_id if report.work else None,
                reporter_id=report.reporter_id,
                subject_id=report.subject_id,
                reason=report.reason,
                details=report.details,
                created_at=report.created_at,
            )
        )
        try:
            await self._db.flush()
        except IntegrityError as error:
            await self._db.rollback()
            raise IntegrityConflictError(str(error)) from error

    async def latest_by(
        self, work: WorkRef, reporter_id: uuid.UUID, subject_id: uuid.UUID
    ) -> PersonReport | None:
        model = await self._db.scalar(
            select(PersonReportModel)
            .where(
                _is_about(work),
                PersonReportModel.kind == ReportKindEnum.WORK,
                PersonReportModel.reporter_id == reporter_id,
                PersonReportModel.subject_id == subject_id,
            )
            .order_by(PersonReportModel.created_at.desc())
            .limit(1)
        )
        return _to_entity(model) if model else None

    async def list_open(self, *, limit: int, offset: int) -> Sequence[StaffReport]:
        return await self._staff_rows(
            PersonReportModel.closed_at.is_(None),
            PersonReportModel.created_at.asc(),
            limit=limit,
            offset=offset,
        )

    async def list_about(
        self, subject_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[StaffReport]:
        return await self._staff_rows(
            PersonReportModel.subject_id == subject_id,
            PersonReportModel.created_at.desc(),
            limit=limit,
            offset=offset,
        )

    async def _staff_rows(
        self,
        condition: ColumnElement[bool],
        order: ColumnElement[Any],
        *,
        limit: int,
        offset: int,
    ) -> list[StaffReport]:
        reporter = aliased(PersonModel)
        subject = aliased(PersonModel)
        earlier = aliased(PersonReportModel)
        upheld_before = (
            select(func.count())
            .select_from(earlier)
            .where(
                earlier.subject_id == PersonReportModel.subject_id,
                earlier.id != PersonReportModel.id,
                earlier.outcome == ReportOutcomeEnum.UPHELD,
            )
            .correlate(PersonReportModel)
            .scalar_subquery()
        )
        rows = await self._db.execute(
            select(
                PersonReportModel,
                reporter,
                subject,
                func.coalesce(JobModel.trade, CrewOrderModel.trade),
                func.coalesce(JobModel.suburb, CrewOrderModel.suburb),
                func.coalesce(JobModel.quote_amount, CrewOrderModel.quote_amount),
                func.coalesce(JobModel.currency, CrewOrderModel.currency),
                func.coalesce(JobModel.buyer_id, CrewOrderModel.buyer_id),
                upheld_before,
            )
            .join(reporter, reporter.id == PersonReportModel.reporter_id)
            .join(subject, subject.id == PersonReportModel.subject_id)
            .outerjoin(JobModel, JobModel.id == PersonReportModel.job_id)
            .outerjoin(CrewOrderModel, CrewOrderModel.id == PersonReportModel.crew_order_id)
            .where(condition)
            .order_by(order, PersonReportModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [
            StaffReport(
                report=_to_entity(model),
                trade=trade,
                suburb=suburb,
                quote_amount=quote_amount,
                currency=currency,
                reporter=_person(reported_by),
                subject=_subject_person(model, about),
                is_subject_worker=(
                    buyer_id != about.id if buyer_id else about.role != RoleEnum.BUYER
                ),
                is_subject_frozen=about.frozen_at is not None,
                upheld_before=upheld,
            )
            for (
                model,
                reported_by,
                about,
                trade,
                suburb,
                quote_amount,
                currency,
                buyer_id,
                upheld,
            ) in rows.all()
        ]

    async def close(
        self,
        report_id: uuid.UUID,
        *,
        staff_id: uuid.UUID,
        outcome: ReportOutcomeEnum,
        note: str,
        closed_at: datetime,
    ) -> bool:
        closed_id = await self._db.scalar(
            update(PersonReportModel)
            .where(PersonReportModel.id == report_id, PersonReportModel.closed_at.is_(None))
            .values(
                closed_at=closed_at,
                closed_by=staff_id,
                outcome=outcome,
                staff_note=note,
                # Kept only for this decision (ADR-018).
                subject_name=None,
                subject_phone=None,
            )
            .returning(PersonReportModel.id)
        )
        return closed_id is not None


class SqlAlchemyReportContextAdapter(ReportContextPort):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get(self, work: WorkRef) -> ReportContext | None:
        if work.job_id is not None:
            job = await self._db.get(JobModel, work.job_id)
            if job is None:
                return None
            # Someone only suggested for the job isn't a party to it.
            if job.worker_id is None or job.status not in _HIRED_JOB:
                return ReportContext(job.buyer_id, ())
            return ReportContext(job.buyer_id, (job.worker_id,))
        order = await self._db.get(CrewOrderModel, work.crew_order_id)
        if order is None:
            return None
        bookings = await self._db.scalars(
            select(CrewBookingModel.lead_id)
            .where(CrewBookingModel.crew_order_id == order.id)
            .order_by(CrewBookingModel.booked_at.desc())
        )
        return ReportContext(order.buyer_id, tuple(dict.fromkeys(bookings.all())))
