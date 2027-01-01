import uuid
from collections.abc import Sequence

from app.apps.jobs.domain.entities import (
    LedgerEntry,
    RecordEntry,
)
from app.apps.jobs.domain.repositories import (
    JobRepository,
    LedgerEntryRepository,
    RecordEntryRepository,
)
from app.apps.jobs.domain.services.access import require_job_party
from app.core.exceptions import (
    NotFoundError,
)
from app.shared_kernel.enums import (
    RoleEnum,
)


class GetJobLedgerUseCase:
    def __init__(self, jobs: JobRepository, ledger: LedgerEntryRepository) -> None:
        self._jobs = jobs
        self._ledger = ledger

    async def execute(
        self,
        job_id: uuid.UUID,
        current_user_id: uuid.UUID,
        current_user_role: RoleEnum,
        *,
        limit: int,
        offset: int,
    ) -> Sequence[LedgerEntry]:
        job = await self._jobs.get(job_id)
        if job is None:
            raise NotFoundError("Job not found")
        require_job_party(job, current_user_id, current_user_role)
        return await self._ledger.list_by_job(job_id, limit=limit, offset=offset)


class GetJobRecordUseCase:
    def __init__(self, jobs: JobRepository, records: RecordEntryRepository) -> None:
        self._jobs = jobs
        self._records = records

    async def execute(
        self, job_id: uuid.UUID, current_user_id: uuid.UUID, current_user_role: RoleEnum
    ) -> RecordEntry:
        job = await self._jobs.get(job_id)
        if job is None:
            raise NotFoundError("Job not found")
        require_job_party(job, current_user_id, current_user_role)

        record = await self._records.get_by_job(job_id)
        if record is None:
            raise NotFoundError("No record entry yet")
        return record
