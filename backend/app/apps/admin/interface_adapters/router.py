"""The admin side (ADR-014): analytics, people and account freezes. OPS only."""

import uuid

from fastapi import APIRouter, Depends, Query
from opentelemetry import trace

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import RequireRole
from app.apps.admin.domain.entities import (
    Analytics,
    UserDetail,
    UserPage,
    UserStatusFilter,
    UserTypeFilter,
)
from app.apps.admin.domain.services import (
    GetAnalyticsUseCase,
    GetUserUseCase,
    ListUsersUseCase,
    SetAccountFrozenUseCase,
)
from app.apps.admin.interface_adapters.dependencies import (
    get_analytics_use_case,
    get_list_users_use_case,
    get_set_account_frozen_use_case,
    get_user_use_case,
)
from app.apps.admin.interface_adapters.schemas import (
    AccountActionCreate,
    AdminUserDetailOut,
    AdminUserPageOut,
    AnalyticsOut,
)
from app.core.pagination import Pagination, pagination_params
from app.core.telemetry import logger
from app.shared_kernel.enums import RoleEnum

router = APIRouter(prefix="/ops", tags=["ops"])
tracer = trace.get_tracer(__name__)


@router.get("/analytics", response_model=AnalyticsOut)
async def read_analytics(
    days: int = Query(30, ge=1, le=365, description="Length of the period, ending today"),
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    use_case: GetAnalyticsUseCase = Depends(get_analytics_use_case),
) -> Analytics:
    """Sign-ups, jobs, who is getting work and what is waiting for staff."""
    with tracer.start_as_current_span("ops.analytics.read") as span:
        span.set_attribute("analytics.days", days)
        return await use_case.execute(days=days)


@router.get("/users", response_model=AdminUserPageOut)
async def list_users(
    q: str | None = Query(None, max_length=100, description="Name or phone number"),
    user_type: UserTypeFilter | None = Query(None, alias="type"),
    status: UserStatusFilter | None = Query(None),
    pagination: Pagination = Depends(pagination_params),
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    use_case: ListUsersUseCase = Depends(get_list_users_use_case),
) -> UserPage:
    """Everyone with an account, newest first."""
    with tracer.start_as_current_span("ops.users.list") as span:
        page = await use_case.execute(
            query=q,
            user_type=user_type,
            status=status,
            limit=pagination.limit,
            offset=pagination.offset,
        )
        span.set_attribute("users.total", page.total)
        return page


@router.get("/users/{user_id}", response_model=AdminUserDetailOut)
async def read_user(
    user_id: uuid.UUID,
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    use_case: GetUserUseCase = Depends(get_user_use_case),
) -> UserDetail:
    with tracer.start_as_current_span("ops.users.read") as span:
        span.set_attribute("user.id", str(user_id))
        return await use_case.execute(user_id)


async def _set_frozen(
    *,
    user_id: uuid.UUID,
    actor: Person,
    freeze: bool,
    reason: str,
    use_case: SetAccountFrozenUseCase,
) -> UserDetail:
    event = "account_frozen" if freeze else "account_unfrozen"
    with tracer.start_as_current_span(f"ops.users.{event}") as span:
        span.set_attribute("user.id", str(user_id))
        user = await use_case.execute(
            user_id=user_id, actor_id=actor.id, freeze=freeze, reason=reason
        )
        # The reason can name people, so it stays in the database, not the logs.
        logger.info(
            f"{event} user_id={user_id}",
            extra={"audit": {"event": event, "user_id": str(user_id), "actor_id": str(actor.id)}},
        )
        return user


@router.post("/users/{user_id}/freeze", response_model=AdminUserDetailOut)
async def freeze_user(
    user_id: uuid.UUID,
    payload: AccountActionCreate,
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    use_case: SetAccountFrozenUseCase = Depends(get_set_account_frozen_use_case),
) -> UserDetail:
    """Sign the person out and keep them out, unlisted and unbookable, until unfrozen."""
    return await _set_frozen(
        user_id=user_id, actor=current_user, freeze=True, reason=payload.reason, use_case=use_case
    )


@router.post("/users/{user_id}/unfreeze", response_model=AdminUserDetailOut)
async def unfreeze_user(
    user_id: uuid.UUID,
    payload: AccountActionCreate,
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    use_case: SetAccountFrozenUseCase = Depends(get_set_account_frozen_use_case),
) -> UserDetail:
    return await _set_frozen(
        user_id=user_id, actor=current_user, freeze=False, reason=payload.reason, use_case=use_case
    )
