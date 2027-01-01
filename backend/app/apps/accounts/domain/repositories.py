import uuid
from abc import ABC, abstractmethod
from datetime import datetime

from app.apps.accounts.domain.entities import Person
from app.shared_kernel.enums import RoleEnum


class PersonRepository(ABC):
    @abstractmethod
    async def get_by_id(self, person_id: uuid.UUID) -> Person | None: ...

    @abstractmethod
    async def get_for_update(self, person_id: uuid.UUID) -> Person | None:
        """Like get_by_id, but holds the person until the transaction ends."""

    @abstractmethod
    async def get_by_phone(self, phone: str) -> Person | None: ...
    @abstractmethod
    async def update(self, person: Person) -> None: ...

    @abstractmethod
    async def create(
        self,
        *,
        phone: str,
        role: RoleEnum,
        password_hash: str | None = None,
        display_name: str | None = None,
    ) -> Person:
        """Stages the new row (add + flush) but does not commit — the
        calling use case commits once via UnitOfWork."""


class ActivityRepository(ABC):
    """Which days each person used Maritcho, and how often they logged in (ADR-014)."""

    @abstractmethod
    async def record_visit(self, person_id: uuid.UUID, now: datetime) -> None:
        """Called on every signed-in request; writes once per person per day."""

    @abstractmethod
    async def record_login(self, person_id: uuid.UUID, now: datetime) -> None: ...
