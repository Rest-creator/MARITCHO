"""Staff side of disputes, and ending a job that is stuck (ADR-014). OPS only."""

import uuid
from collections.abc import Sequence

from fastapi import APIRouter, Depends, status
from opentelemetry import trace

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import RequireRole
from app.apps.jobs.domain.entities import OpenDispute
from app.apps.jobs.domain.services import (
    CloseDisputeUseCase,
    CloseJobByStaffUseCase,
    ListOpenDisputesUseCase,
)
from app.apps.jobs.interface_adapters.dependencies import (
    get_close_dispute_use_case,
    get_close_job_by_staff_use_case,
    get_list_open_disputes_use_case,
)
from app.apps.jobs.interface_adapters.schemas import (
    DisputeCloseCreate,
    OpenDisputeOut,
    WorkCloseCreate,
)
from app.core.pagination import Pagination, pagination_params
from app.core.telemetry import logger
from app.shared_kernel.enums import RoleEnum

router = APIRouter(prefix="/ops/disputes", tags=["ops"])
jobs_router = APIRouter(prefix="/ops/jobs", tags=["ops"])
tracer = trace.get_tracer(__name__)


@router.get("", response_model=list[OpenDisputeOut])
async def list_open_disputes(
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    pagination: Pagination = Depends(pagination_params),
    use_case: ListOpenDisputesUseCase = Depends(get_list_open_disputes_use_case),
) -> Sequence[OpenDispute]:
    """Disputes the worker hasn't answered yet, oldest first."""
    with tracer.start_as_current_span("ops.disputes.list_open") as span:
        disputes = await use_case.execute(limit=pagination.limit, offset=pagination.offset)
        span.set_attribute("disputes.open_count", len(disputes))
        return disputes


@router.post("/{dispute_id}/close", status_code=status.HTTP_204_NO_CONTENT)
async def close_dispute(
    dispute_id: uuid.UUID,
    payload: DisputeCloseCreate,
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    use_case: CloseDisputeUseCase = Depends(get_close_dispute_use_case),
) -> None:
    """Put the job back to IN_PROGRESS for a return visit. Moves no money."""
    with tracer.start_as_current_span("ops.disputes.close") as span:
        span.set_attribute("dispute.id", str(dispute_id))
        await use_case.execute(dispute_id=dispute_id, staff_id=current_user.id, note=payload.note)
        logger.info(
            f"Dispute closed by staff dispute_id={dispute_id}",
            extra={
                "audit": {
                    "event": "dispute_closed_by_staff",
                    "dispute_id": str(dispute_id),
                    "actor_id": str(current_user.id),
                }
            },
        )


@jobs_router.post("/{job_id}/close", status_code=status.HTTP_204_NO_CONTENT)
async def close_job(
    job_id: uuid.UUID,
    payload: WorkCloseCreate,
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    use_case: CloseJobByStaffUseCase = Depends(get_close_job_by_staff_use_case),
) -> None:
    """End work under way that can't be finished. Charges no commission."""
    with tracer.start_as_current_span("ops.jobs.close") as span:
        span.set_attribute("job.id", str(job_id))
        await use_case.execute(job_id, staff_id=current_user.id, note=payload.note)
        logger.info(
            f"Job closed by staff job_id={job_id}",
            extra={
                "audit": {
                    "event": "job_closed_by_staff",
                    "job_id": str(job_id),
                    "actor_id": str(current_user.id),
                }
            },
        )
