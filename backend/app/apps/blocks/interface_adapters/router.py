"""Block and unblock people (ADR-019)."""

import uuid
from collections.abc import Sequence

from fastapi import APIRouter, Depends, status
from opentelemetry import trace

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import get_current_user
from app.apps.blocks.domain.entities import BlockedPerson
from app.apps.blocks.domain.services import (
    BlockPersonUseCase,
    ListBlockedPeopleUseCase,
    UnblockPersonUseCase,
)
from app.apps.blocks.interface_adapters.dependencies import (
    get_block_person_use_case,
    get_list_blocked_people_use_case,
    get_unblock_person_use_case,
)
from app.apps.blocks.interface_adapters.schemas import BlockCreate, BlockedPersonOut
from app.core.telemetry import logger

router = APIRouter(prefix="/blocks", tags=["blocks"])
tracer = trace.get_tracer(__name__)


def _audit(event: str, actor_id: uuid.UUID, person_id: uuid.UUID) -> None:
    logger.info(
        f"{event} actor_id={actor_id}",
        extra={"audit": {"event": event, "actor_id": str(actor_id), "person_id": str(person_id)}},
    )


@router.get("", response_model=list[BlockedPersonOut])
async def list_blocked_people(
    current_user: Person = Depends(get_current_user),
    use_case: ListBlockedPeopleUseCase = Depends(get_list_blocked_people_use_case),
) -> Sequence[BlockedPerson]:
    """Whom the caller blocked. Never says who blocked the caller."""
    with tracer.start_as_current_span("blocks.list"):
        return await use_case.execute(current_user.id)


@router.post("", status_code=status.HTTP_204_NO_CONTENT)
async def block_person(
    payload: BlockCreate,
    current_user: Person = Depends(get_current_user),
    use_case: BlockPersonUseCase = Depends(get_block_person_use_case),
) -> None:
    """Works both ways: no messages, offers or bookings between the two."""
    with tracer.start_as_current_span("blocks.create"):
        person_id = await use_case.execute(
            blocker_id=current_user.id, person_id=payload.person_id, job_id=payload.job_id
        )
        _audit("person_blocked", current_user.id, person_id)


@router.delete("/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unblock_person(
    person_id: uuid.UUID,
    current_user: Person = Depends(get_current_user),
    use_case: UnblockPersonUseCase = Depends(get_unblock_person_use_case),
) -> None:
    with tracer.start_as_current_span("blocks.delete"):
        await use_case.execute(blocker_id=current_user.id, person_id=person_id)
        _audit("person_unblocked", current_user.id, person_id)
