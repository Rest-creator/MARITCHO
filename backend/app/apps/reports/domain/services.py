"""Use cases for reporting a person (ADR-016).

Maritcho never handles the money, so this and reviews are what keep people
honest:

- From the moment someone is hired, either side can report the other.
- The person reported isn't told, and nothing happens to them automatically.
  Staff phone both people first, then decide.
- Freezing an account stays a separate step on the person's staff page.
"""

import uuid
from collections.abc import Sequence

from app.apps.accounts.domain.repositories import PersonRepository
from app.apps.jobs.domain.repositories import JobOfferRepository, JobRepository
from app.apps.reports.domain.entities import (
    PersonReport,
    ReportContext,
    ReportKindEnum,
    ReportOutcomeEnum,
    StaffReport,
)
from app.apps.reports.domain.repositories import (
    PersonReportRepository,
    ReportContextPort,
)
from app.apps.reports.domain.rules import ABOUT_CLIENT, ABOUT_CONTENT, ABOUT_WORKER
from app.core.exceptions import (
    ConflictError,
    IntegrityConflictError,
    NotFoundError,
    ValidationConflictError,
)
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import ReportReasonEnum, RoleEnum
from app.shared_kernel.unit_of_work import UnitOfWork
from app.shared_kernel.work import WorkRef

_ALREADY_OPEN = "You've already reported this. Maritcho will call you about it."


async def _party_context(
    contexts: ReportContextPort, work: WorkRef, person_id: uuid.UUID
) -> ReportContext:
    context = await contexts.get(work)
    # Not a party: indistinguishable from a job that doesn't exist.
    if context is None or person_id not in (context.buyer_id, *context.worker_ids):
        raise NotFoundError("Job not found")
    return context


def _subject(
    context: ReportContext, reporter_id: uuid.UUID, about: uuid.UUID | None
) -> uuid.UUID | None:
    """Who the report is about: the one named, or else the other side right now."""
    if reporter_id != context.buyer_id:
        return context.buyer_id
    if about is None:
        return context.worker_ids[0] if context.worker_ids else None
    return about if about in context.worker_ids else None


class ReportPersonUseCase:
    def __init__(
        self, reports: PersonReportRepository, contexts: ReportContextPort, uow: UnitOfWork
    ) -> None:
        self._reports = reports
        self._contexts = contexts
        self._uow = uow

    async def execute(
        self,
        *,
        work: WorkRef,
        reporter_id: uuid.UUID,
        reason: ReportReasonEnum,
        details: str | None,
        about: uuid.UUID | None = None,
    ) -> PersonReport:
        context = await _party_context(self._contexts, work, reporter_id)
        subject_id = _subject(context, reporter_id, about)
        if subject_id is None:
            raise ConflictError("You can report someone once they're hired for the job.")

        is_client = reporter_id == context.buyer_id
        if reason not in (ABOUT_WORKER if is_client else ABOUT_CLIENT):
            raise ValidationConflictError("This reason doesn't fit this report")
        text = (details or "").strip() or None
        if reason == ReportReasonEnum.OTHER and text is None:
            raise ValidationConflictError("Tell us what happened")

        latest = await self._reports.latest_by(work, reporter_id, subject_id)
        if latest is not None and latest.closed_at is None:
            raise ConflictError(_ALREADY_OPEN)
        report = PersonReport(
            id=uuid.uuid4(),
            work=work,
            reporter_id=reporter_id,
            subject_id=subject_id,
            reason=reason,
            details=text,
            created_at=utcnow(),
        )
        try:
            await self._reports.add(report)
            await self._uow.commit()
        except IntegrityConflictError as error:
            raise ConflictError(_ALREADY_OPEN) from error
        return report


class ReportContentUseCase:
    """Report someone for a job post, a message, or their profile and photos,
    whether or not anyone was hired (ADR-019)."""

    def __init__(
        self,
        reports: PersonReportRepository,
        persons: PersonRepository,
        jobs: JobRepository,
        offers: JobOfferRepository,
        uow: UnitOfWork,
    ) -> None:
        self._reports = reports
        self._persons = persons
        self._jobs = jobs
        self._offers = offers
        self._uow = uow

    async def execute(
        self,
        *,
        reporter_id: uuid.UUID,
        person_id: uuid.UUID | None,
        job_id: uuid.UUID | None,
        reason: ReportReasonEnum,
        details: str | None,
    ) -> PersonReport:
        subject_id = await self._find_subject(person_id, job_id)
        if subject_id == reporter_id:
            raise ValidationConflictError("You can't report yourself.")
        if reason not in ABOUT_CONTENT:
            raise ValidationConflictError("This reason doesn't fit this report")
        text = (details or "").strip() or None
        if reason == ReportReasonEnum.OTHER and text is None:
            raise ValidationConflictError("Tell us what happened")

        report = PersonReport(
            id=uuid.uuid4(),
            work=WorkRef(job_id=job_id) if job_id is not None else None,
            reporter_id=reporter_id,
            subject_id=subject_id,
            reason=reason,
            details=text,
            created_at=utcnow(),
            kind=ReportKindEnum.CONTENT,
        )
        try:
            await self._reports.add(report)
            await self._uow.commit()
        except IntegrityConflictError as error:
            raise ConflictError(
                "You've already reported this person. Maritcho is looking into it."
            ) from error
        return report

    async def _find_subject(
        self, person_id: uuid.UUID | None, job_id: uuid.UUID | None
    ) -> uuid.UUID:
        """Whoever posted the job, unless someone else on it is named."""
        if job_id is not None:
            job = await self._jobs.get(job_id)
            if job is None:
                raise NotFoundError("Job not found")
            if person_id is None:
                return job.buyer_id
            if person_id not in (job.buyer_id, job.worker_id) and person_id not in (
                await self._offers.get_for_job(job_id)
            ):
                raise NotFoundError("Person not found")
        person = await self._persons.get_by_id(person_id) if person_id is not None else None
        if person is None or person.acts_as(RoleEnum.OPS):
            raise NotFoundError("Person not found")
        return person.id


class GetMyReportUseCase:
    """The latest report this person made about this work, if any."""

    def __init__(self, reports: PersonReportRepository, contexts: ReportContextPort) -> None:
        self._reports = reports
        self._contexts = contexts

    async def execute(
        self, *, work: WorkRef, person_id: uuid.UUID, about: uuid.UUID | None = None
    ) -> PersonReport | None:
        context = await _party_context(self._contexts, work, person_id)
        subject_id = _subject(context, person_id, about)
        if subject_id is None:
            return None
        return await self._reports.latest_by(work, person_id, subject_id)


class ListReportsForStaffUseCase:
    """Open reports, or everything about one person."""

    def __init__(self, reports: PersonReportRepository) -> None:
        self._reports = reports

    async def execute(
        self, *, subject_id: uuid.UUID | None, limit: int, offset: int
    ) -> Sequence[StaffReport]:
        if subject_id is not None:
            return await self._reports.list_about(subject_id, limit=limit, offset=offset)
        return await self._reports.list_open(limit=limit, offset=offset)


class CloseReportUseCase:
    def __init__(self, reports: PersonReportRepository, uow: UnitOfWork) -> None:
        self._reports = reports
        self._uow = uow

    async def execute(
        self, *, report_id: uuid.UUID, staff_id: uuid.UUID, outcome: ReportOutcomeEnum, note: str
    ) -> None:
        is_closed = await self._reports.close(
            report_id, staff_id=staff_id, outcome=outcome, note=note, closed_at=utcnow()
        )
        if not is_closed:
            raise ConflictError("This report is already closed.")
        await self._uow.commit()
