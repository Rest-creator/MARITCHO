import uuid

from app.apps.admin.domain.entities import (
    AccountActionEnum,
    Analytics,
    UserDetail,
    UserPage,
    UserStatusFilter,
    UserTypeFilter,
)
from app.apps.admin.domain.repositories import (
    AccountControlRepository,
    AnalyticsRepository,
    UserDirectoryRepository,
)
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import RoleEnum
from app.shared_kernel.unit_of_work import UnitOfWork


class GetAnalyticsUseCase:
    def __init__(self, analytics: AnalyticsRepository) -> None:
        self._analytics = analytics

    async def execute(self, *, days: int) -> Analytics:
        return await self._analytics.analytics(days=days, now=utcnow())


class ListUsersUseCase:
    def __init__(self, users: UserDirectoryRepository) -> None:
        self._users = users

    async def execute(
        self,
        *,
        query: str | None,
        user_type: UserTypeFilter | None,
        status: UserStatusFilter | None,
        limit: int,
        offset: int,
    ) -> UserPage:
        cleaned = (query or "").strip()
        return await self._users.list_users(
            query=cleaned or None,
            user_type=user_type,
            status=status,
            limit=limit,
            offset=offset,
        )


class GetUserUseCase:
    def __init__(self, users: UserDirectoryRepository) -> None:
        self._users = users

    async def execute(self, user_id: uuid.UUID) -> UserDetail:
        user = await self._users.get_user(user_id, now=utcnow())
        if user is None:
            raise NotFoundError("User not found")
        return user


class SetAccountFrozenUseCase:
    """Freeze or unfreeze an account (ADR-014). Reversible, and never deletes
    anything: jobs, reviews and money records stay as they are."""

    def __init__(
        self, accounts: AccountControlRepository, users: UserDirectoryRepository, uow: UnitOfWork
    ) -> None:
        self._accounts = accounts
        self._users = users
        self._uow = uow

    async def execute(
        self, *, user_id: uuid.UUID, actor_id: uuid.UUID, freeze: bool, reason: str
    ) -> UserDetail:
        person = await self._accounts.get_for_update(user_id)
        if person is None:
            raise NotFoundError("User not found")
        if person.acts_as(RoleEnum.OPS):
            # Includes yourself: nobody can lock every admin out from here.
            raise ForbiddenError("Staff accounts can't be frozen here.")
        if person.is_deleted:
            raise ConflictError("This person deleted their account. It can't be changed.")
        if person.is_frozen == freeze:
            raise ConflictError(
                "This account is already frozen." if freeze else "This account isn't frozen."
            )

        now = utcnow()
        await self._accounts.set_frozen(user_id, now if freeze else None)
        await self._accounts.record_action(
            person_id=user_id,
            actor_id=actor_id,
            action=AccountActionEnum.FREEZE if freeze else AccountActionEnum.UNFREEZE,
            reason=reason,
            created_at=now,
        )
        await self._uow.commit()

        user = await self._users.get_user(user_id, now=now)
        if user is None:
            raise NotFoundError("User not found")
        return user
