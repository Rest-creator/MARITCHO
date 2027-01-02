"""Cross-app abstract interfaces (ADR-007).

Each port is declared here (rather than inside the consuming app) because
it's shared by more than one consumer/supplier pairing today. A consuming
app's domain/application code depends only on the ABC; the owning app's
infrastructure layer implements it; `main.py` (the composition root) wires
the concrete instance in.
"""

import uuid
from abc import ABC, abstractmethod
from decimal import Decimal

from app.shared_kernel.enums import CurrencyEnum, TradeEnum, WorkerCheckEnum
from app.shared_kernel.value_objects import (
    WorkerJobStats,
    WorkerProfileSnapshot,
    WorkerServiceAreaSnapshot,
    WorkerStandingSnapshot,
)
from app.shared_kernel.work import WorkRef


class WorkerAvailabilityPort(ABC):
    """Whether workers are tied to an active or disputed Quick Hire job.

    Owned by the jobs app (`JobRepository` also implements this), consumed
    by: the crews app's matching service (a worker can't be assigned to a
    crew while individually busy on a Quick Hire job), and the workers
    app's standing endpoint (`is_frozen` while a job is disputed).
    """

    @abstractmethod
    async def is_worker_busy(self, worker_id: uuid.UUID) -> bool: ...

    @abstractmethod
    async def get_busy_worker_ids(self, worker_ids: set[uuid.UUID]) -> set[uuid.UUID]: ...

    @abstractmethod
    async def is_worker_disputed(self, worker_id: uuid.UUID) -> bool: ...


class WorkerJobStatsPort(ABC):
    """Aggregate Job/Dispute counts for one worker, needed to recompute
    their Standing (ADR-007). Owned by the jobs app, consumed by the
    workers app's RecomputeStandingUseCase."""

    @abstractmethod
    async def get_stats(self, worker_id: uuid.UUID) -> WorkerJobStats: ...


class WorkerMatchingProfilePort(ABC):
    """Worker-side data needed by jobs/crews matching services: which
    workers have a given skill, their declared service areas, and their
    current standing. Owned by the workers app.

    Combining these into one query per matching run was a single JOIN in
    the pre-refactor code; as separate app-boundary calls it's now several
    queries instead of one. Accepted cost of strict layering at pilot
    scale — see the already-batched (not per-candidate) busy-check
    precedent, and the dev-log's Finding #10 (Python-side matching is
    itself an already-deliberate scale trade-off).
    """

    @abstractmethod
    async def get_worker_ids_with_skill(self, trade: TradeEnum) -> set[uuid.UUID]: ...

    @abstractmethod
    async def get_skills_for_worker(self, worker_id: uuid.UUID) -> set[TradeEnum]:
        """The reverse direction of get_worker_ids_with_skill — needed by
        ListOpenJobsForWorkerUseCase to know which trades to search."""

    @abstractmethod
    async def get_service_areas(
        self, worker_ids: set[uuid.UUID]
    ) -> dict[uuid.UUID, list[WorkerServiceAreaSnapshot]]: ...

    @abstractmethod
    async def get_standings(
        self, worker_ids: set[uuid.UUID]
    ) -> dict[uuid.UUID, WorkerStandingSnapshot]: ...

    @abstractmethod
    async def get_profiles(
        self, worker_ids: set[uuid.UUID]
    ) -> dict[uuid.UUID, WorkerProfileSnapshot]: ...

    @abstractmethod
    async def get_passed_checks(
        self, worker_ids: set[uuid.UUID]
    ) -> dict[uuid.UUID, set[WorkerCheckEnum]]:
        """Checks Maritcho has done and that still count today."""


class CommissionPort(ABC):
    """What workers pay Maritcho for finished work (ADR-017). Owned by the
    billing app, consumed by jobs and crews."""

    @abstractmethod
    async def percent_for_new_work(self, currency: CurrencyEnum) -> Decimal | None:
        """The rate to fix on work being booked now; None when nothing is charged."""

    @abstractmethod
    async def charge(
        self, *, work: WorkRef, worker_id: uuid.UUID, price: Decimal, percent: Decimal | None
    ) -> None:
        """Adds the commission to what the worker owes. Does not commit."""

    @abstractmethod
    async def get_blocked_ids(self, worker_ids: set[uuid.UUID]) -> set[uuid.UUID]:
        """Who owes too much to take new work."""


class PremiumPort(ABC):
    """Which employers pay for Premium (ADR-017). Owned by the billing app."""

    @abstractmethod
    async def get_premium_ids(self, person_ids: set[uuid.UUID]) -> set[uuid.UUID]: ...

    @abstractmethod
    async def can_use_premium(self, person_id: uuid.UUID) -> bool:
        """True with Premium, and for everyone until Maritcho starts selling it."""


class BlockPort(ABC):
    """Who has blocked whom (ADR-019). Owned by the blocks app. Everything that
    hides a frozen account from someone also hides these people."""

    @abstractmethod
    async def blocked_with(self, person_id: uuid.UUID) -> set[uuid.UUID]:
        """Everyone this person blocked, and everyone who blocked them."""


class PaymentCollectionPort(ABC):
    """Ask a buyer for money through a gateway (ADR-002).

    Owned by the payments app (`EcoCashGateway` implements this). Nothing
    calls it: since ADR-016 people pay each other outside Maritcho.
    """

    @abstractmethod
    async def initiate_collection(self, *, phone: str, amount: Decimal, reference: str) -> str: ...


class SuburbLookupPort(ABC):
    """Suburb existence checks and coordinate lookups.

    Owned by the suburbs app (`SqlAlchemySuburbRepository` implements
    this), consumed by the jobs and crews apps: booking-time "does this
    suburb exist" validation, and matching-time distance-band coordinate
    lookups. Discovered as a genuine third cross-app dependency while
    building the jobs/crews matching services — not called out by name in
    the original migration plan, but the identical pattern as the other
    two ports.
    """

    @abstractmethod
    async def exists(self, name: str) -> bool: ...

    @abstractmethod
    async def get_coords(self, names: set[str]) -> dict[str, tuple[Decimal, Decimal]]: ...


class MediaAudiencePort(ABC):
    """What an uploaded file is used for, which decides who may open it.

    Owned by the workers app (it holds identity documents and evidence of
    completed work), consumed by the media app.
    """

    @abstractmethod
    async def is_identity_document(self, media_id: uuid.UUID) -> bool: ...

    @abstractmethod
    async def is_work_photo(self, media_id: uuid.UUID) -> bool: ...
