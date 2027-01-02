"""Staff side of crew orders (ADR-015). OPS only."""

import uuid

from fastapi import APIRouter, Depends, status
from opentelemetry import trace

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import RequireRole
from app.apps.crews.domain.services import (
    CloseCrewOrderByStaffUseCase,
    ListCrewOrdersForStaffUseCase,
)
from app.apps.crews.interface_adapters.dependencies import (
    get_close_crew_order_by_staff_use_case,
    get_list_crew_orders_for_staff_use_case,
)
from app.apps.crews.interface_adapters.schemas import (
    StaffCrewOrderOut,
    StaffDeclinedCrewOut,
    WorkCloseCreate,
)
from app.core.pagination import Pagination, pagination_params
from app.core.telemetry import logger
from app.shared_kernel.enums import RoleEnum

router = APIRouter(prefix="/ops/crew-orders", tags=["ops"])
tracer = trace.get_tracer(__name__)


@router.get("", response_model=list[StaffCrewOrderOut])
async def list_crew_orders(
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    pagination: Pagination = Depends(pagination_params),
    use_case: ListCrewOrdersForStaffUseCase = Depends(get_list_crew_orders_for_staff_use_case),
) -> list[StaffCrewOrderOut]:
    """Every crew order, newest first, with both people to phone."""
    with tracer.start_as_current_span("ops.crew_orders.list") as span:
        rows = await use_case.execute(limit=pagination.limit, offset=pagination.offset)
        span.set_attribute("crew_orders.count", len(rows))
        return [
            StaffCrewOrderOut(
                id=row.order.id,
                status=row.order.status,
                trade=row.order.trade,
                suburb=row.order.suburb,
                workers_needed=row.order.workers_needed,
                quote_amount=row.order.quote_amount,
                currency=row.order.currency,
                created_at=row.order.created_at,
                crew_name=row.crew_name,
                buyer_id=row.order.buyer_id,
                buyer_name=row.buyer_name,
                buyer_phone=row.buyer_phone,
                lead_name=row.lead_name,
                lead_phone=row.lead_phone,
                declined_crews=[
                    StaffDeclinedCrewOut.model_validate(crew) for crew in row.declined_crews
                ],
            )
            for row in rows
        ]


@router.post("/{order_id}/close", status_code=status.HTTP_204_NO_CONTENT)
async def close_crew_order(
    order_id: uuid.UUID,
    payload: WorkCloseCreate,
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    use_case: CloseCrewOrderByStaffUseCase = Depends(get_close_crew_order_by_staff_use_case),
) -> None:
    """End work under way that can't be finished. Charges no commission."""
    with tracer.start_as_current_span("ops.crew_orders.close") as span:
        span.set_attribute("crew_order.id", str(order_id))
        await use_case.execute(order_id, staff_id=current_user.id, note=payload.note)
        logger.info(
            f"Crew order closed by staff order_id={order_id}",
            extra={
                "audit": {
                    "event": "crew_order_closed_by_staff",
                    "order_id": str(order_id),
                    "actor_id": str(current_user.id),
                }
            },
        )
