import uuid

from app.apps.jobs.domain.entities import (
    Job,
    JobStatusEnum,
)
from app.core.exceptions import (
    ForbiddenError,
)
from app.shared_kernel.enums import (
    RoleEnum,
)

# Offer-submitted-but-not-booked workers are only job parties while the job
# is still open for offers. Once it's BOOKED (or later), a losing bidder's
# offer row must stop granting access — only job.buyer_id/job.worker_id do.
OFFER_GRANTS_PARTY_STATUSES = (JobStatusEnum.REQUESTED, JobStatusEnum.MATCHED)


def require_job_party(job: Job, current_user_id: uuid.UUID, current_user_role: RoleEnum) -> None:
    is_party_to_job = current_user_id in (job.buyer_id, job.worker_id)
    if not is_party_to_job and current_user_role != RoleEnum.OPS:
        raise ForbiddenError("Not permitted to view this job")
