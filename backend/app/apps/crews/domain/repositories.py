import uuid
from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from app.apps.crews.domain.entities import (
    Crew,
    CrewMember,
    CrewMembership,
    CrewOrder,
    CrewOrderLedgerEntry,
    DeclinedCrew,
    StaffCrewOrder,
)
from app.shared_kernel.enums import CurrencyEnum, LedgerEntryTypeEnum, TradeEnum


class CrewRepository(ABC):
    @abstractmethod
    async def create(self, *, lead_id: uuid.UUID, name: str | None) -> Crew:
        """Flushes (populating id); raises IntegrityConflictError if this
        lead already has a crew (unique lead_id). Does not commit."""

    @abstractmethod
    async def get(self, crew_id: uuid.UUID) -> Crew | None: ...

    @abstractmethod
    async def get_by_lead(self, lead_id: uuid.UUID) -> Crew | None: ...

    @abstractmethod
    async def get_for_update(self, crew_id: uuid.UUID) -> Crew | None:
        """Locks the crew, so two clients can't book it at the same moment."""

    @abstractmethod
    async def list_bookable(self, *, exclude_lead_id: uuid.UUID) -> Sequence[Crew]:
        """Every crew whose lead's account is not frozen, except this person's own."""


class CrewMemberRepository(ABC):
    @abstractmethod
    async def add(
        self, *, crew_id: uuid.UUID, worker_id: uuid.UUID, accepted_at: datetime | None = None
    ) -> CrewMember:
        """Flushes; raises IntegrityConflictError on a duplicate
        (crew_id, worker_id). Does not commit."""

    @abstractmethod
    async def get(self, crew_id: uuid.UUID, worker_id: uuid.UUID) -> CrewMember | None: ...

    @abstractmethod
    async def remove(self, member: CrewMember) -> None:
        """Deletes the row. Stages only — does not commit."""

    @abstractmethod
    async def accept(self, member: CrewMember, accepted_at: datetime) -> None:
        """Stages only — does not commit."""

    @abstractmethod
    async def list_by_crew(self, crew_id: uuid.UUID) -> list[CrewMember]:
        """Members and open invitations."""

    @abstractmethod
    async def list_memberships(self, worker_id: uuid.UUID) -> list[CrewMembership]:
        """Crews this worker is in or invited to, leaving out the one they lead."""

    @abstractmethod
    async def list_accepted_ids_by_crews(
        self, crew_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, list[uuid.UUID]]:
        """Batched, for matching."""


class CrewOrderRepository(ABC):
    @abstractmethod
    async def create(
        self,
        *,
        buyer_id: uuid.UUID,
        trade: TradeEnum,
        suburb: str,
        address: str,
        landmark_narrative: str | None,
        latitude: Decimal | None,
        longitude: Decimal | None,
        workers_needed: int,
        problem_description: str | None,
    ) -> CrewOrder:
        """Flushes (populating id/timestamps). Does not commit."""

    @abstractmethod
    async def get(self, order_id: uuid.UUID) -> CrewOrder | None: ...

    @abstractmethod
    async def get_for_update(self, order_id: uuid.UUID) -> CrewOrder | None:
        """Locks the order while its status changes."""

    @abstractmethod
    async def list_by_buyer(
        self, buyer_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[CrewOrder]:
        """Newest first."""

    @abstractmethod
    async def list_by_crew(
        self, crew_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[CrewOrder]:
        """Newest first."""

    @abstractmethod
    async def list_for_staff(self, *, limit: int, offset: int) -> Sequence[StaffCrewOrder]:
        """Every order, newest first."""

    @abstractmethod
    async def save(self, order: CrewOrder) -> None:
        """Persists mutated fields for an existing row. Flushes only — does not commit."""

    @abstractmethod
    async def add_booking(self, order: CrewOrder, lead_id: uuid.UUID, booked_at: datetime) -> None:
        """Remembers who was hired. Flushes only."""

    @abstractmethod
    async def decline_booking(self, order_id: uuid.UUID, declined_at: datetime) -> None:
        """Marks the current booking as turned down; it is never deleted."""

    @abstractmethod
    async def list_declined(
        self, order_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, list[DeclinedCrew]]:
        """By order: each leader once, latest first."""

    @abstractmethod
    async def close_by_staff(
        self, order_id: uuid.UUID, *, staff_id: uuid.UUID, note: str, closed_at: datetime
    ) -> bool:
        """Cancels work under way; False when none is. Does not commit."""

    @abstractmethod
    async def is_crew_busy(self, crew_id: uuid.UUID) -> bool: ...

    @abstractmethod
    async def get_busy_crew_ids(self, crew_ids: Sequence[uuid.UUID]) -> set[uuid.UUID]:
        """Batched form of is_crew_busy, to avoid N+1 checks over a candidate pool."""


class CrewOrderLedgerEntryRepository(ABC):
    @abstractmethod
    async def add(
        self,
        *,
        crew_order_id: uuid.UUID,
        amount: Decimal,
        entry_type: LedgerEntryTypeEnum,
        currency: CurrencyEnum,
        external_reference: str | None = None,
    ) -> CrewOrderLedgerEntry:
        """Flushes (populating id). Does not commit. crew_order_ledger_entries
        is insert-only at the DB level (trigger blocks UPDATE/DELETE)."""

    @abstractmethod
    async def list_by_crew_order(
        self, crew_order_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[CrewOrderLedgerEntry]: ...
