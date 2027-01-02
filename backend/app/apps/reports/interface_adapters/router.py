"""Report the other side of a job or crew job to Maritcho (ADR-016), or what
someone wrote, posted or showed (ADR-019)."""

import uuid

from fastapi import APIRouter, Depends, status
from opentelemetry import trace

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import get_current_user
from app.apps.reports.domain.entities import PersonReport
from app.apps.reports.domain.services import (
    GetMyReportUseCase,
    ReportContentUseCase,
    ReportPersonUseCase,
)
from app.apps.reports.interface_adapters.dependencies import (
    get_my_report_use_case,
    get_report_content_use_case,
    get_report_person_use_case,
)
from app.apps.reports.interface_adapters.schemas import (
    ContentReportCreate,
    MyReportOut,
    PersonReportCreate,
)
from app.core.telemetry import logger
from app.shared_kernel.work import WorkRef

router = APIRouter(tags=["reports"])
tracer = trace.get_tracer(__name__)


def _record(span: trace.Span, report: PersonReport) -> None:
    span.set_attribute("report.id", str(report.id))
    span.set_attribute("report.reason", report.reason.value)
    logger.info(
        f"Person reported report_id={report.id} reason={report.reason.value}",
        extra={
            "audit": {
                "event": "person_reported",
                "report_id": str(report.id),
                "reporter_id": str(report.reporter_id),
                "subject_id": str(report.subject_id),
            }
        },
    )


async def _report(
    work: WorkRef, payload: PersonReportCreate, reporter: Person, use_case: ReportPersonUseCase
) -> MyReportOut:
    with tracer.start_as_current_span("reports.create") as span:
        report = await use_case.execute(
            work=work,
            reporter_id=reporter.id,
            reason=payload.reason,
            details=payload.details,
            about=payload.about,
        )
        _record(span, report)
        return MyReportOut.of(report)


async def _my_report(
    work: WorkRef, person: Person, use_case: GetMyReportUseCase, about: uuid.UUID | None = None
) -> MyReportOut | None:
    with tracer.start_as_current_span("reports.get_mine"):
        report = await use_case.execute(work=work, person_id=person.id, about=about)
        return MyReportOut.of(report) if report else None


@router.post(
    "/jobs/{job_id}/report", response_model=MyReportOut, status_code=status.HTTP_201_CREATED
)
async def report_person_on_job(
    job_id: uuid.UUID,
    payload: PersonReportCreate,
    current_user: Person = Depends(get_current_user),
    use_case: ReportPersonUseCase = Depends(get_report_person_use_case),
) -> MyReportOut:
    """Client reports the worker, or worker reports the client, once hired."""
    return await _report(WorkRef(job_id=job_id), payload, current_user, use_case)


@router.get("/jobs/{job_id}/report", response_model=MyReportOut | None)
async def get_my_job_report(
    job_id: uuid.UUID,
    current_user: Person = Depends(get_current_user),
    use_case: GetMyReportUseCase = Depends(get_my_report_use_case),
) -> MyReportOut | None:
    """The caller's own latest report on this job, or null."""
    return await _my_report(WorkRef(job_id=job_id), current_user, use_case)


@router.post(
    "/crew-orders/{order_id}/report",
    response_model=MyReportOut,
    status_code=status.HTTP_201_CREATED,
)
async def report_person_on_crew_order(
    order_id: uuid.UUID,
    payload: PersonReportCreate,
    current_user: Person = Depends(get_current_user),
    use_case: ReportPersonUseCase = Depends(get_report_person_use_case),
) -> MyReportOut:
    """Client reports the crew's leader, or the leader reports the client."""
    return await _report(WorkRef(crew_order_id=order_id), payload, current_user, use_case)


@router.get("/crew-orders/{order_id}/report", response_model=MyReportOut | None)
async def get_my_crew_order_report(
    order_id: uuid.UUID,
    about: uuid.UUID | None = None,
    current_user: Person = Depends(get_current_user),
    use_case: GetMyReportUseCase = Depends(get_my_report_use_case),
) -> MyReportOut | None:
    """The caller's own latest report on this crew job, or null."""
    return await _my_report(WorkRef(crew_order_id=order_id), current_user, use_case, about)


@router.post("/reports", response_model=MyReportOut, status_code=status.HTTP_201_CREATED)
async def report_content(
    payload: ContentReportCreate,
    current_user: Person = Depends(get_current_user),
    use_case: ReportContentUseCase = Depends(get_report_content_use_case),
) -> MyReportOut:
    """Report a job post, a message, or a profile. Nobody has to be hired."""
    with tracer.start_as_current_span("reports.create_content") as span:
        report = await use_case.execute(
            reporter_id=current_user.id,
            person_id=payload.person_id,
            job_id=payload.job_id,
            reason=payload.reason,
            details=payload.details,
        )
        _record(span, report)
        return MyReportOut.of(report)
