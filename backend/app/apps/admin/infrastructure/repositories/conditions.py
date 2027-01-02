"""SQL conditions the admin reports share."""

from sqlalchemy import ColumnElement, case, exists, func

from app.apps.accounts.infrastructure.models import (
    PersonModel,
    person_can_act_as,
)
from app.apps.jobs.domain.entities import JobStatusEnum
from app.apps.jobs.infrastructure.models import JobModel, JobOfferModel
from app.shared_kernel.enums import RoleEnum

IS_HIRING = person_can_act_as(RoleEnum.BUYER)
IS_WORKING = person_can_act_as(RoleEnum.WORKER)
IS_STAFF = person_can_act_as(RoleEnum.OPS)
IS_DELETED = PersonModel.deleted_at.is_not(None)
# A deleted account is frozen too, so it stays hidden; staff count them apart.
IS_FROZEN = PersonModel.frozen_at.is_not(None)

IS_COMPLETED = JobModel.status == JobStatusEnum.COMPLETED
# The hired worker had sent an offer; otherwise the client picked them unasked.
HIRED_VIA_OFFER = exists().where(
    JobOfferModel.job_id == JobModel.id, JobOfferModel.worker_id == JobModel.worker_id
)


def count_if(condition: ColumnElement[bool]) -> ColumnElement[int]:
    return func.count(case((condition, 1)))
