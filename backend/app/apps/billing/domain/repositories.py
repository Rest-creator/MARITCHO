import uuid
from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from app.apps.billing.domain.entities import (
    BillingSettings,
    CommissionEntry,
    CommissionKindEnum,
    OwingWorker,
    PremiumPeriod,
    SpendingLine,
)


class BillingSettingsRepository(ABC):
    @abstractmethod
    async def current(self) -> BillingSettings: ...

    @abstractmethod
    async def add(self, settings: BillingSettings, *, staff_id: uuid.UUID) -> None:
        """Keeps the earlier settings as history. Does not commit."""


class CommissionRepository(ABC):
    @abstractmethod
    async def add(
        self, entry: CommissionEntry, *, worker_id: uuid.UUID, recorded_by: uuid.UUID | None
    ) -> None:
        """Raises IntegrityConflictError when the job was already charged or
        the payment reference already recorded. Does not commit."""

    @abstractmethod
    async def owed(self, worker_id: uuid.UUID) -> Decimal: ...

    @abstractmethod
    async def list_for(
        self, worker_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[CommissionEntry]:
        """Newest first."""

    @abstractmethod
    async def list_owing(
        self, settings: BillingSettings, *, limit: int, offset: int
    ) -> Sequence[OwingWorker]:
        """Who owes something, most first."""

    @abstractmethod
    async def owed_total(self) -> Decimal: ...

    @abstractmethod
    async def total_of(self, kind: CommissionKindEnum, *, since: datetime) -> Decimal: ...


class PremiumRepository(ABC):
    @abstractmethod
    async def add(
        self, period: PremiumPeriod, *, person_id: uuid.UUID, recorded_by: uuid.UUID
    ) -> None:
        """Raises IntegrityConflictError for a reference already used. Does not commit."""

    @abstractmethod
    async def active_until(self, person_id: uuid.UUID, now: datetime) -> datetime | None:
        """When Premium runs out, counting periods already paid ahead; None without it."""

    @abstractmethod
    async def list_for(self, person_id: uuid.UUID) -> Sequence[PremiumPeriod]:
        """Newest first."""

    @abstractmethod
    async def cancel(self, period_id: uuid.UUID, *, staff_id: uuid.UUID, now: datetime) -> bool:
        """False when there is no such period, or it is already cancelled."""

    @abstractmethod
    async def count_active(self, now: datetime) -> int: ...

    @abstractmethod
    async def paid_since(self, since: datetime) -> Decimal: ...


class SpendingRepository(ABC):
    @abstractmethod
    async def finished_between(
        self, buyer_id: uuid.UUID, start: datetime, end: datetime
    ) -> Sequence[SpendingLine]:
        """Oldest first."""
