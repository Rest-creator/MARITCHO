import uuid
from abc import ABC, abstractmethod
from datetime import datetime

from app.apps.accounts.domain.entities import Person
from app.apps.admin.domain.entities import (
    AccountActionEnum,
    Analytics,
    UserDetail,
    UserPage,
    UserStatusFilter,
    UserTypeFilter,
)


class AnalyticsRepository(ABC):
    """Read-only totals across every app's tables."""

    @abstractmethod
    async def analytics(self, *, days: int, now: datetime) -> Analytics: ...


class UserDirectoryRepository(ABC):
    """Read-only view of people and what they have done."""

    @abstractmethod
    async def list_users(
        self,
        *,
        query: str | None,
        user_type: UserTypeFilter | None,
        status: UserStatusFilter | None,
        limit: int,
        offset: int,
    ) -> UserPage: ...

    @abstractmethod
    async def get_user(self, user_id: uuid.UUID, *, now: datetime) -> UserDetail | None: ...


class AccountControlRepository(ABC):
    @abstractmethod
    async def get_for_update(self, user_id: uuid.UUID) -> Person | None:
        """Locks the row, so two admins can't act on one account at once."""

    @abstractmethod
    async def set_frozen(self, user_id: uuid.UUID, frozen_at: datetime | None) -> None: ...

    @abstractmethod
    async def record_action(
        self,
        *,
        person_id: uuid.UUID,
        actor_id: uuid.UUID,
        action: AccountActionEnum,
        reason: str,
        created_at: datetime,
    ) -> None: ...
