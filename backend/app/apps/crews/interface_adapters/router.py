import uuid
from collections.abc import Sequence

from fastapi import APIRouter, Depends, status
from opentelemetry import trace

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import RequireRole, get_current_user
from app.apps.crews.domain.entities import (
    CrewMatchCandidate,
    CrewMembership,
    CrewOrder,
    CrewOrderLedgerEntry,
    CrewView,
)
from app.apps.crews.domain.services import (
    AcceptInvitationUseCase,
    AddCrewMemberUseCase,
    BookCrewOrderUseCase,
    CancelCrewOrderUseCase,
    CompleteCrewOrderUseCase,
    CreateCrewOrderUseCase,
    CreateCrewUseCase,
    DeclineCrewOrderUseCase,
    GetCrewOrderLedgerUseCase,
    GetCrewOrderMatchesUseCase,
    GetCrewOrderUseCase,
    GetOwnCrewUseCase,
    LeaveCrewUseCase,
    ListAssignedCrewOrdersUseCase,
    ListMyCrewOrdersUseCase,
    ListMyMembershipsUseCase,
    RemoveCrewMemberUseCase,
    SubmitCrewOrderQuoteUseCase,
)
from app.apps.crews.interface_adapters.dependencies import (
    get_accept_invitation_use_case,
    get_add_crew_member_use_case,
    get_book_crew_order_use_case,
    get_cancel_crew_order_use_case,
    get_complete_crew_order_use_case,
    get_create_crew_order_use_case,
    get_create_crew_use_case,
    get_decline_crew_order_use_case,
    get_get_crew_order_ledger_use_case,
    get_get_crew_order_matches_use_case,
    get_get_crew_order_use_case,
    get_get_own_crew_use_case,
    get_leave_crew_use_case,
    get_list_assigned_crew_orders_use_case,
    get_list_my_crew_orders_use_case,
    get_list_my_memberships_use_case,
    get_remove_crew_member_use_case,
    get_submit_crew_order_quote_use_case,
)
from app.apps.crews.interface_adapters.schemas import (
    CrewBookingCreate,
    CrewCreate,
    CrewMatchCandidateOut,
    CrewMemberAdd,
    CrewMembershipOut,
    CrewOrderCompletionCreate,
    CrewOrderCreate,
    CrewOrderDetailOut,
    CrewOrderLedgerEntryOut,
    CrewOrderOut,
    CrewOrderQuoteCreate,
    CrewOut,
    DeclinedCrewOut,
)
from app.core.pagination import Pagination, pagination_params
from app.shared_kernel.enums import RoleEnum

# Any worker may lead a crew or be in one; AGGREGATOR accounts only lead.
CREW_ROLES = [RoleEnum.WORKER, RoleEnum.AGGREGATOR]

crews_router = APIRouter(prefix="/crews/me", tags=["crews"])
memberships_router = APIRouter(prefix="/crews/memberships", tags=["crews"])
crew_orders_router = APIRouter(prefix="/crew-orders", tags=["crew-orders"])
tracer = trace.get_tracer(__name__)


@crews_router.post("", response_model=CrewOut, status_code=status.HTTP_201_CREATED)
async def create_crew(
    payload: CrewCreate,
    current_user: Person = Depends(RequireRole(CREW_ROLES)),
    use_case: CreateCrewUseCase = Depends(get_create_crew_use_case),
) -> CrewView:
    return await use_case.execute(current_user, payload.name)


@crews_router.get("", response_model=CrewOut)
async def get_own_crew(
    current_user: Person = Depends(RequireRole(CREW_ROLES)),
    use_case: GetOwnCrewUseCase = Depends(get_get_own_crew_use_case),
) -> CrewView:
    return await use_case.execute(current_user.id)


@crews_router.post("/members", response_model=CrewOut, status_code=status.HTTP_201_CREATED)
async def add_crew_member(
    payload: CrewMemberAdd,
    current_user: Person = Depends(RequireRole(CREW_ROLES)),
    use_case: AddCrewMemberUseCase = Depends(get_add_crew_member_use_case),
) -> CrewView:
    """Invite a worker. They count as part of the crew once they accept."""
    with tracer.start_as_current_span("crews.invite") as span:
        crew = await use_case.execute(
            current_user.id, worker_id=payload.worker_id, phone=payload.phone
        )
        span.set_attribute("crew.id", str(crew.id))
        return crew


@crews_router.delete("/members/{worker_id}", response_model=CrewOut)
async def remove_crew_member(
    worker_id: uuid.UUID,
    current_user: Person = Depends(RequireRole(CREW_ROLES)),
    use_case: RemoveCrewMemberUseCase = Depends(get_remove_crew_member_use_case),
) -> CrewView:
    return await use_case.execute(current_user.id, worker_id)


@memberships_router.get("", response_model=list[CrewMembershipOut])
async def list_my_memberships(
    current_user: Person = Depends(RequireRole([RoleEnum.WORKER])),
    use_case: ListMyMembershipsUseCase = Depends(get_list_my_memberships_use_case),
) -> list[CrewMembership]:
    """Crews other people lead that this worker is in or invited to."""
    with tracer.start_as_current_span("crews.list_memberships"):
        return await use_case.execute(current_user.id)


@memberships_router.post("/{crew_id}/accept", status_code=status.HTTP_204_NO_CONTENT)
async def accept_invitation(
    crew_id: uuid.UUID,
    current_user: Person = Depends(RequireRole([RoleEnum.WORKER])),
    use_case: AcceptInvitationUseCase = Depends(get_accept_invitation_use_case),
) -> None:
    with tracer.start_as_current_span("crews.accept_invitation") as span:
        span.set_attribute("crew.id", str(crew_id))
        await use_case.execute(current_user.id, crew_id)


@memberships_router.delete("/{crew_id}", status_code=status.HTTP_204_NO_CONTENT)
async def leave_crew(
    crew_id: uuid.UUID,
    current_user: Person = Depends(RequireRole([RoleEnum.WORKER])),
    use_case: LeaveCrewUseCase = Depends(get_leave_crew_use_case),
) -> None:
    """Say no to an invitation, or leave a crew."""
    with tracer.start_as_current_span("crews.leave") as span:
        span.set_attribute("crew.id", str(crew_id))
        await use_case.execute(current_user.id, crew_id)


@crew_orders_router.get("/mine", response_model=list[CrewOrderOut])
async def list_my_crew_orders(
    current_user: Person = Depends(RequireRole([RoleEnum.BUYER])),
    pagination: Pagination = Depends(pagination_params),
    use_case: ListMyCrewOrdersUseCase = Depends(get_list_my_crew_orders_use_case),
) -> Sequence[CrewOrder]:
    with tracer.start_as_current_span("crew_orders.list_mine"):
        return await use_case.execute(
            current_user.id, limit=pagination.limit, offset=pagination.offset
        )


@crew_orders_router.get("/assigned", response_model=list[CrewOrderOut])
async def list_assigned_crew_orders(
    current_user: Person = Depends(RequireRole(CREW_ROLES)),
    pagination: Pagination = Depends(pagination_params),
    use_case: ListAssignedCrewOrdersUseCase = Depends(get_list_assigned_crew_orders_use_case),
) -> Sequence[CrewOrder]:
    """Orders booked with the crew this person leads."""
    with tracer.start_as_current_span("crew_orders.list_assigned"):
        return await use_case.execute(
            current_user.id, limit=pagination.limit, offset=pagination.offset
        )


@crew_orders_router.post(
    "/request", response_model=CrewOrderOut, status_code=status.HTTP_201_CREATED
)
async def create_crew_order(
    payload: CrewOrderCreate,
    current_user: Person = Depends(RequireRole([RoleEnum.BUYER])),
    use_case: CreateCrewOrderUseCase = Depends(get_create_crew_order_use_case),
) -> CrewOrder:
    """An organization requests a crew (N workers of a trade) for a site."""
    return await use_case.execute(
        buyer_id=current_user.id,
        trade=payload.trade,
        suburb=payload.suburb,
        address=payload.address,
        landmark_narrative=payload.landmark_narrative,
        latitude=payload.latitude,
        longitude=payload.longitude,
        workers_needed=payload.workers_needed,
        problem_description=payload.problem_description,
    )


@crew_orders_router.get("/{order_id}", response_model=CrewOrderDetailOut)
async def get_crew_order(
    order_id: uuid.UUID,
    current_user: Person = Depends(get_current_user),
    use_case: GetCrewOrderUseCase = Depends(get_get_crew_order_use_case),
) -> CrewOrderDetailOut:
    detail = await use_case.execute(order_id, current_user.id, current_user.role)
    return CrewOrderDetailOut(
        **CrewOrderOut.model_validate(detail.order).model_dump(),
        crew_name=detail.crew_name,
        contact_name=detail.contact_name,
        contact_phone=detail.contact_phone,
        was_declined=detail.was_declined,
        declined_crews=[DeclinedCrewOut.model_validate(crew) for crew in detail.declined_crews],
    )


@crew_orders_router.get("/{order_id}/matches", response_model=list[CrewMatchCandidateOut])
async def get_crew_order_matches(
    order_id: uuid.UUID,
    current_user: Person = Depends(RequireRole([RoleEnum.BUYER])),
    use_case: GetCrewOrderMatchesUseCase = Depends(get_get_crew_order_matches_use_case),
) -> list[CrewMatchCandidate]:
    """Run the crew matching engine and return up to 3 ranked crew candidates."""
    return await use_case.execute(order_id, current_user.id)


@crew_orders_router.post("/{order_id}/book", response_model=CrewOrderOut)
async def book_crew_order(
    order_id: uuid.UUID,
    payload: CrewBookingCreate,
    current_user: Person = Depends(RequireRole([RoleEnum.BUYER])),
    use_case: BookCrewOrderUseCase = Depends(get_book_crew_order_use_case),
) -> CrewOrder:
    """Book a matched crew. The crew becomes unavailable (as a whole) for other
    orders until this one completes. Takes no money (ADR-016)."""
    return await use_case.execute(
        order_id=order_id,
        buyer_id=current_user.id,
        crew_id=payload.crew_id,
        currency=payload.currency,
    )


@crew_orders_router.post("/{order_id}/cancel", response_model=CrewOrderOut)
async def cancel_crew_order(
    order_id: uuid.UUID,
    current_user: Person = Depends(RequireRole([RoleEnum.BUYER])),
    use_case: CancelCrewOrderUseCase = Depends(get_cancel_crew_order_use_case),
) -> CrewOrder:
    """Withdraw an order before a crew is booked."""
    with tracer.start_as_current_span("crew_orders.cancel") as span:
        span.set_attribute("crew_order.id", str(order_id))
        return await use_case.execute(order_id, current_user.id)


@crew_orders_router.post("/{order_id}/decline", status_code=status.HTTP_204_NO_CONTENT)
async def decline_crew_order(
    order_id: uuid.UUID,
    current_user: Person = Depends(RequireRole(CREW_ROLES)),
    use_case: DeclineCrewOrderUseCase = Depends(get_decline_crew_order_use_case),
) -> None:
    """The booked crew's lead says no before starting; the client can choose
    another crew."""
    with tracer.start_as_current_span("crew_orders.decline") as span:
        span.set_attribute("crew_order.id", str(order_id))
        await use_case.execute(order_id, current_user.id)


@crew_orders_router.post("/{order_id}/quote", response_model=CrewOrderOut)
async def submit_crew_order_quote(
    order_id: uuid.UUID,
    payload: CrewOrderQuoteCreate,
    current_user: Person = Depends(get_current_user),
    use_case: SubmitCrewOrderQuoteUseCase = Depends(get_submit_crew_order_quote_use_case),
) -> CrewOrder:
    """The booked crew's lead submits their on-site price assessment."""
    return await use_case.execute(
        order_id=order_id,
        current_user_id=current_user.id,
        labor_amount=payload.labor_amount,
        materials_amount=payload.materials_amount,
    )


@crew_orders_router.post("/{order_id}/complete", response_model=CrewOrderOut)
async def complete_crew_order(
    order_id: uuid.UUID,
    payload: CrewOrderCompletionCreate,
    current_user: Person = Depends(RequireRole([RoleEnum.BUYER])),
    use_case: CompleteCrewOrderUseCase = Depends(get_complete_crew_order_use_case),
) -> CrewOrder:
    """Buyer signs off. No per-worker RecordEntry is
    written for crew orders — see database_schema_design.md for why."""
    return await use_case.execute(
        order_id=order_id, buyer_id=current_user.id, what_was_done=payload.what_was_done
    )


@crew_orders_router.get("/{order_id}/ledger", response_model=list[CrewOrderLedgerEntryOut])
async def get_crew_order_ledger(
    order_id: uuid.UUID,
    current_user: Person = Depends(get_current_user),
    pagination: Pagination = Depends(pagination_params),
    use_case: GetCrewOrderLedgerUseCase = Depends(get_get_crew_order_ledger_use_case),
) -> Sequence[CrewOrderLedgerEntry]:
    return await use_case.execute(
        order_id,
        current_user.id,
        current_user.role,
        limit=pagination.limit,
        offset=pagination.offset,
    )
