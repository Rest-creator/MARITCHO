"""Staff side of reports about people (ADR-016). OPS only."""

import uuid

from fastapi import APIRouter, Depends, status
from opentelemetry import trace

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import RequireRole
from app.apps.reports.domain.services import (
    CloseReportUseCase,
    ListReportsForStaffUseCase,
)
from app.apps.reports.interface_adapters.dependencies import (
    get_close_report_use_case,
    get_list_reports_for_staff_use_case,
)
from app.apps.reports.interface_adapters.schemas import (
    ReportCloseCreate,
    StaffReportOut,
)
from app.core.pagination import Pagination, pagination_params
from app.core.telemetry import logger
from app.shared_kernel.enums import RoleEnum

router = APIRouter(prefix="/ops/reports", tags=["ops"])
tracer = trace.get_tracer(__name__)


@router.get("", response_model=list[StaffReportOut])
async def list_reports(
    subject_id: uuid.UUID | None = None,
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    pagination: Pagination = Depends(pagination_params),
    use_case: ListReportsForStaffUseCase = Depends(get_list_reports_for_staff_use_case),
) -> list[StaffReportOut]:
    """Open reports, oldest first. With `subject_id`, every report about that
    person, open or closed, newest first."""
    with tracer.start_as_current_span("ops.reports.list") as span:
        rows = await use_case.execute(
            subject_id=subject_id, limit=pagination.limit, offset=pagination.offset
        )
        span.set_attribute("reports.count", len(rows))
        return [StaffReportOut.of(row) for row in rows]


@router.post("/{report_id}/close", status_code=status.HTTP_204_NO_CONTENT)
async def close_report(
    report_id: uuid.UUID,
    payload: ReportCloseCreate,
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    use_case: CloseReportUseCase = Depends(get_close_report_use_case),
) -> None:
    """Record what staff found. Freezing the account is a separate step."""
    with tracer.start_as_current_span("ops.reports.close") as span:
        span.set_attribute("report.id", str(report_id))
        span.set_attribute("report.outcome", payload.outcome.value)
        await use_case.execute(
            report_id=report_id,
            staff_id=current_user.id,
            outcome=payload.outcome,
            note=payload.note,
        )
        logger.info(
            f"Report closed report_id={report_id} outcome={payload.outcome.value}",
            extra={
                "audit": {
                    "event": "person_report_closed",
                    "report_id": str(report_id),
                    "actor_id": str(current_user.id),
                    "outcome": payload.outcome.value,
                }
            },
        )
