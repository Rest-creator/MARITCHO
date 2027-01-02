import uuid
from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import datetime

from app.apps.reports.domain.entities import (
    PersonReport,
    ReportContext,
    ReportOutcomeEnum,
    StaffReport,
)
from app.shared_kernel.work import WorkRef


class PersonReportRepository(ABC):
    @abstractmethod
    async def add(self, report: PersonReport) -> None:
        """Stages only. A second open report by the same person about the same
        work, or about what the same person wrote, surfaces as
        IntegrityConflictError."""

    @abstractmethod
    async def latest_by(
        self, work: WorkRef, reporter_id: uuid.UUID, subject_id: uuid.UUID
    ) -> PersonReport | None:
        """Only reports about hired work, not about what someone wrote."""

    @abstractmethod
    async def list_open(self, *, limit: int, offset: int) -> Sequence[StaffReport]:
        """Waiting for staff, oldest first."""

    @abstractmethod
    async def list_about(
        self, subject_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[StaffReport]:
        """Every report about one person, open or closed, newest first."""

    @abstractmethod
    async def close(
        self,
        report_id: uuid.UUID,
        *,
        staff_id: uuid.UUID,
        outcome: ReportOutcomeEnum,
        note: str,
        closed_at: datetime,
    ) -> bool:
        """False when it is missing or already closed. Does not commit."""


class ReportContextPort(ABC):
    @abstractmethod
    async def get(self, work: WorkRef) -> ReportContext | None: ...
