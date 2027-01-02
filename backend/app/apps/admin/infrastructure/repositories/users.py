import uuid
from collections.abc import Collection
from datetime import datetime

from sqlalchemy import ColumnElement, and_, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.infrastructure.models import (
    ActivityDayModel,
    PersonModel,
)
from app.apps.accounts.infrastructure.repositories import person_from_model
from app.apps.admin.domain.entities import (
    AccountActionRecord,
    HiredThroughEnum,
    UserDetail,
    UserJob,
    UserPage,
    UserStatusFilter,
    UserSummary,
    UserTypeFilter,
)
from app.apps.admin.domain.repositories import (
    UserDirectoryRepository,
)
from app.apps.admin.infrastructure.models import AccountActionModel
from app.apps.admin.infrastructure.repositories.conditions import (
    HIRED_VIA_OFFER,
    IS_COMPLETED,
    IS_DELETED,
    IS_FROZEN,
    IS_HIRING,
    IS_STAFF,
    IS_WORKING,
    count_if,
)
from app.apps.crews.domain.entities import CREW_BUSY_STATUSES
from app.apps.crews.infrastructure.models import CrewModel, CrewOrderModel
from app.apps.jobs.domain.entities import JOB_BUSY_STATUSES, JOB_UNDER_WAY_STATUSES
from app.apps.jobs.infrastructure.models import DisputeModel, JobModel, JobOfferModel
from app.apps.reviews.infrastructure.repositories import worker_rating_stats
from app.apps.workers.infrastructure.models import SkillModel, StandingModel, WorkerVettingModel

_RECENT_JOBS = 20


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _search_filter(query: str) -> ColumnElement[bool]:
    """Name, or any part of the phone number as people write it (077 412...)."""
    by_name = PersonModel.display_name.ilike(f"%{_escape_like(query)}%", escape="\\")
    digits = "".join(char for char in query if char.isdigit())
    looks_like_phone = digits != "" and all(char.isdigit() or char in "+ -()" for char in query)
    if not looks_like_phone:
        return by_name
    national = digits[1:] if digits.startswith("0") and len(digits) > 1 else digits
    return or_(by_name, PersonModel.phone.contains(national))


class SqlAlchemyUserDirectoryRepository(UserDirectoryRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def list_users(
        self,
        *,
        query: str | None,
        user_type: UserTypeFilter | None,
        status: UserStatusFilter | None,
        limit: int,
        offset: int,
    ) -> UserPage:
        filters: list[ColumnElement[bool]] = [~IS_DELETED]
        if query is not None:
            filters.append(_search_filter(query))
        if user_type is not None:
            filters.append(
                {
                    UserTypeFilter.HIRING: IS_HIRING,
                    UserTypeFilter.WORKING: IS_WORKING,
                    UserTypeFilter.STAFF: IS_STAFF,
                }[user_type]
            )
        if status is not None:
            filters.append(IS_FROZEN if status == UserStatusFilter.FROZEN else ~IS_FROZEN)

        total = await self._db.scalar(select(func.count()).select_from(PersonModel).where(*filters))
        rows = await self._db.execute(
            select(PersonModel)
            .where(*filters)
            .order_by(PersonModel.created_at.desc().nulls_last(), PersonModel.id)
            .limit(limit)
            .offset(offset)
        )
        return UserPage(total=total or 0, users=await self._summaries(rows.scalars().all()))

    async def _summaries(self, models: Collection[PersonModel]) -> list[UserSummary]:
        ids = [model.id for model in models]
        posted_rows = await self._db.execute(
            select(JobModel.buyer_id, func.count())
            .where(JobModel.buyer_id.in_(ids))
            .group_by(JobModel.buyer_id)
        )
        won_rows = await self._db.execute(
            select(JobModel.worker_id, func.count())
            .where(JobModel.worker_id.in_(ids))
            .group_by(JobModel.worker_id)
        )
        posted = {person_id: count for person_id, count in posted_rows.all()}
        won = {person_id: count for person_id, count in won_rows.all()}
        return [
            UserSummary(
                id=model.id,
                phone=model.phone,
                display_name=model.display_name,
                roles=sorted(person_from_model(model).capabilities, key=lambda role: role.value),
                home_suburb=model.home_suburb,
                created_at=model.created_at,
                frozen_at=model.frozen_at,
                jobs_posted=posted.get(model.id, 0),
                jobs_won=won.get(model.id, 0),
            )
            for model in models
        ]

    async def get_user(self, user_id: uuid.UUID, *, now: datetime) -> UserDetail | None:
        model = await self._db.get(PersonModel, user_id, populate_existing=True)
        if model is None:
            return None
        summary = (await self._summaries([model]))[0]

        is_party = or_(JobModel.buyer_id == user_id, JobModel.worker_id == user_id)
        counts = (
            await self._db.execute(
                select(
                    count_if(and_(JobModel.worker_id == user_id, IS_COMPLETED)),
                    count_if(and_(JobModel.buyer_id == user_id, IS_COMPLETED)),
                    # A suggested worker (MATCHED) isn't hired yet, so nothing is under way.
                    count_if(
                        and_(
                            JobModel.status.in_(JOB_BUSY_STATUSES),
                            JobModel.worker_id.is_not(None),
                        )
                    ),
                    count_if(exists().where(DisputeModel.job_id == JobModel.id)),
                ).where(is_party)
            )
        ).one()
        crew_orders_under_way = await self._db.scalar(
            select(func.count())
            .select_from(CrewOrderModel)
            .outerjoin(CrewModel, CrewModel.id == CrewOrderModel.crew_id)
            .where(
                or_(CrewOrderModel.buyer_id == user_id, CrewModel.lead_id == user_id),
                CrewOrderModel.status.in_(CREW_BUSY_STATUSES),
            )
        )
        offers_sent = await self._db.scalar(
            select(func.count())
            .select_from(JobOfferModel)
            .where(JobOfferModel.worker_id == user_id)
        )
        trades = await self._db.scalars(
            select(SkillModel.trade).where(SkillModel.worker_id == user_id).order_by(SkillModel.id)
        )
        activity = (
            await self._db.execute(
                select(
                    func.max(ActivityDayModel.day),
                    func.coalesce(func.sum(ActivityDayModel.logins), 0),
                ).where(ActivityDayModel.person_id == user_id)
            )
        ).one()
        standing = await self._db.get(StandingModel, user_id)
        vetting = await self._db.get(WorkerVettingModel, user_id)
        ratings = await worker_rating_stats(self._db, [user_id], now)
        rating_average, rating_count = ratings.get(user_id, (None, 0))

        job_rows = await self._db.execute(
            select(JobModel, HIRED_VIA_OFFER)
            .where(is_party)
            # Work under way first: staff may need to end it.
            .order_by(
                JobModel.status.in_(JOB_UNDER_WAY_STATUSES).desc(),
                JobModel.created_at.desc().nulls_last(),
                JobModel.id,
            )
            .limit(_RECENT_JOBS)
        )
        action_rows = await self._db.execute(
            select(AccountActionModel, PersonModel.display_name)
            .join(PersonModel, PersonModel.id == AccountActionModel.actor_id)
            .where(AccountActionModel.person_id == user_id)
            .order_by(AccountActionModel.created_at.desc())
        )
        return UserDetail(
            summary=summary,
            trades=list(trades.all()),
            grade=standing.grade if standing else None,
            id_status=vetting.id_status if vetting else None,
            police_clearance_status=vetting.police_clearance_status if vetting else None,
            rating_average=float(rating_average) if rating_average is not None else None,
            rating_count=rating_count,
            offers_sent=offers_sent or 0,
            jobs_completed_as_worker=counts[0],
            jobs_completed_as_client=counts[1],
            active_jobs=counts[2] + (crew_orders_under_way or 0),
            disputes=counts[3],
            last_visit_on=activity[0],
            logins=activity[1],
            recent_jobs=[
                UserJob(
                    job_id=job.id,
                    trade=job.trade,
                    suburb=job.suburb,
                    status=job.status.value,
                    created_at=job.created_at,
                    is_worker=job.worker_id == user_id,
                    hired_through=(
                        None
                        if job.worker_id is None
                        else HiredThroughEnum.OFFER
                        if via_offer
                        else HiredThroughEnum.PICKED_BY_CLIENT
                    ),
                )
                for job, via_offer in job_rows.all()
            ],
            actions=[
                AccountActionRecord(
                    action=action.action,
                    reason=action.reason,
                    actor_name=actor_name,
                    created_at=action.created_at,
                )
                for action, actor_name in action_rows.all()
            ],
        )
