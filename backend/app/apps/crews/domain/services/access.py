import uuid

from app.apps.crews.domain.entities import (
    CrewOrder,
)
from app.apps.crews.domain.repositories import (
    CrewRepository,
)
from app.core.exceptions import (
    ForbiddenError,
)
from app.shared_kernel.enums import RoleEnum


async def get_crew_lead_id(crews: CrewRepository, order: CrewOrder) -> uuid.UUID | None:
    if order.crew_id is None:
        return None
    crew = await crews.get(order.crew_id)
    return crew.lead_id if crew else None


def require_crew_order_party(
    order: CrewOrder,
    lead_id: uuid.UUID | None,
    current_user_id: uuid.UUID,
    current_user_role: RoleEnum,
) -> None:
    is_party = current_user_id == order.buyer_id or (
        lead_id is not None and current_user_id == lead_id
    )
    if not is_party and current_user_role != RoleEnum.OPS:
        raise ForbiddenError("Not permitted to view this crew order")
