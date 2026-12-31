import uuid
from collections.abc import Collection
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import ColumnElement, and_, case, exists, func, or_, select, union, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.infrastructure.models import (
    ActivityDayModel,
    PersonModel,
    person_can_act_as,
)
from app.apps.accounts.infrastructure.repositories import person_from_model
from app.apps.admin.domain.entities import (
    AccountActionEnum,
    AccountActionRecord,
    Analytics,
    DailyCount,
    HiredThroughEnum,
    JobFunnel,
    MoneyTotal,
    TradeActivity,
    UserDetail,
    UserJob,
    UserPage,
    UserStatusFilter,
    UserSummary,
    UserTotals,
    UserTypeFilter,
    Visits,
    WaitingWork,
    WorkerActivity,
)
from app.apps.admin.domain.repositories import AccountControlRepository, AdminReportRepository
from app.apps.admin.infrastructure.models import AccountActionModel
from app.apps.jobs.domain.entities import JOB_BUSY_STATUSES, DisputeStatusEnum, JobStatusEnum
from app.apps.jobs.infrastructure.models import DisputeModel, JobModel, JobOfferModel
from app.apps.messaging.infrastructure.models import MessageModel
from app.apps.reviews.infrastructure.models import ReviewModel
from app.apps.reviews.infrastructure.repositories import worker_rating_stats
from app.apps.workers.infrastructure.models import SkillModel, StandingModel, WorkerVettingModel
from app.shared_kernel.clock import LOCAL_TZ, local_date
from app.shared_kernel.enums import RoleEnum, VerificationStatusEnum

_LOCAL_TZ_NAME = "Africa/Harare"

_TOP_WORKERS = 10
_RECENT_JOBS = 20

_IS_HIRING = person_can_act_as(RoleEnum.BUYER)
_IS_WORKING = person_can_act_as(RoleEnum.WORKER)
_IS_STAFF = person_can_act_as(RoleEnum.OPS)
_IS_FROZEN = PersonModel.frozen_at.is_not(None)

_IS_HIRED = JobModel.worker_id.is_not(None)
_IS_COMPLETED = JobModel.status == JobStatusEnum.COMPLETED
_HAS_OFFER = exists().where(JobOfferModel.job_id == JobModel.id)
# The hired worker had sent an offer; otherwise the client picked them unasked.
_HIRED_VIA_OFFER = exists().where(
    JobOfferModel.job_id == JobModel.id, JobOfferModel.worker_id == JobModel.worker_id
)


def _count_if(condition: ColumnElement[bool]) -> ColumnElement[int]:
    return func.count(case((condition, 1)))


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


class SqlAlchemyAdminReportRepository(AdminReportRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def analytics(self, *, days: int, now: datetime) -> Analytics:
        today = local_date(now)
        first_day = today - timedelta(days=days - 1)
        start = datetime.combine(first_day, time.min, tzinfo=LOCAL_TZ).astimezone(UTC)
        previous_start = start - timedelta(days=days)

        totals = (
            await self._db.execute(
                select(
                    func.count(),
                    _count_if(_IS_HIRING),
                    _count_if(_IS_WORKING),
                    _count_if(and_(_IS_HIRING, _IS_WORKING)),
                    _count_if(_IS_STAFF),
                    _count_if(_IS_FROZEN),
                    _count_if(
                        and_(
                            ~_IS_STAFF,
                            PersonModel.created_at >= previous_start,
                            PersonModel.created_at < start,
                        )
                    ),
                ).select_from(PersonModel)
            )
        ).one()

        local_day = func.date(func.timezone(_LOCAL_TZ_NAME, PersonModel.created_at))
        signup_rows = await self._db.execute(
            select(local_day, func.count())
            .where(PersonModel.created_at >= start, ~_IS_STAFF)
            .group_by(local_day)
        )
        per_day = {day: int(count) for day, count in signup_rows.all()}
        signups_by_day = [
            DailyCount(day=day, count=per_day.get(day, 0))
            for day in (first_day + timedelta(days=index) for index in range(days))
        ]

        in_period = JobModel.created_at >= start
        funnel = (
            await self._db.execute(
                select(
                    func.count(),
                    _count_if(_HAS_OFFER),
                    _count_if(_IS_HIRED),
                    _count_if(_IS_COMPLETED),
                    _count_if(JobModel.status == JobStatusEnum.CANCELLED),
                    _count_if(and_(_IS_HIRED, _HIRED_VIA_OFFER)),
                )
                .select_from(JobModel)
                .where(in_period)
            )
        ).one()
        jobs_posted_previous = await self._db.scalar(
            select(func.count())
            .select_from(JobModel)
            .where(JobModel.created_at >= previous_start, JobModel.created_at < start)
        )

        money_rows = await self._db.execute(
            select(JobModel.currency, func.sum(JobModel.quote_amount))
            .where(
                in_period,
                _IS_COMPLETED,
                JobModel.currency.is_not(None),
                JobModel.quote_amount.is_not(None),
            )
            .group_by(JobModel.currency)
            .order_by(JobModel.currency)
        )
        trade_rows = await self._db.execute(
            select(JobModel.trade, func.count().label("posted"), _count_if(_IS_HIRED))
            .where(in_period)
            .group_by(JobModel.trade)
            .order_by(func.count().desc(), JobModel.trade)
        )
        won = func.count()
        worker_rows = await self._db.execute(
            select(
                JobModel.worker_id,
                PersonModel.display_name,
                won,
                _count_if(_IS_COMPLETED),
                _count_if(_HIRED_VIA_OFFER),
            )
            .join(PersonModel, PersonModel.id == JobModel.worker_id)
            .where(in_period)
            .group_by(JobModel.worker_id, PersonModel.display_name)
            .order_by(won.desc(), _count_if(_IS_COMPLETED).desc(), JobModel.worker_id)
            .limit(_TOP_WORKERS)
        )

        # Posted a job, sent an offer or wrote a message in the period.
        active = union(
            select(JobModel.buyer_id).where(in_period),
            select(JobOfferModel.worker_id).where(JobOfferModel.created_at >= start),
            select(MessageModel.sender_id).where(MessageModel.created_at >= start),
        ).subquery()
        active_people = await self._db.scalar(select(func.count()).select_from(active))

        hired, via_offer = int(funnel[2]), int(funnel[5])
        return Analytics(
            days=days,
            users=UserTotals(
                total=totals[0],
                hiring=totals[1],
                working=totals[2],
                both=totals[3],
                staff=totals[4],
                frozen=totals[5],
            ),
            signups=sum(item.count for item in signups_by_day),
            signups_previous=totals[6],
            signups_by_day=signups_by_day,
            active_people=active_people or 0,
            visits=await self._visits(first_day, today),
            jobs=JobFunnel(
                posted=funnel[0],
                got_offer=funnel[1],
                hired=hired,
                completed=funnel[3],
                cancelled=funnel[4],
                hired_through_offer=via_offer,
                hired_picked_by_client=hired - via_offer,
            ),
            jobs_posted_previous=jobs_posted_previous or 0,
            completed_value=[
                MoneyTotal(currency=currency, amount=amount)
                for currency, amount in money_rows.all()
                if currency is not None and amount is not None
            ],
            trades=[
                TradeActivity(trade=trade, posted=posted, hired=trade_hired)
                for trade, posted, trade_hired in trade_rows.all()
            ],
            top_workers=[
                WorkerActivity(
                    worker_id=worker_id,
                    display_name=name,
                    jobs_won=jobs_won,
                    jobs_completed=completed,
                    through_offer=through_offer,
                )
                for worker_id, name, jobs_won, completed, through_offer in worker_rows.all()
                if worker_id is not None
            ],
            waiting=await self._waiting(),
        )

    async def _visits(self, first_day: date, today: date) -> Visits:
        since = await self._db.scalar(select(func.min(ActivityDayModel.day)))
        in_period = and_(ActivityDayModel.day.between(first_day, today), ~_IS_STAFF)
        totals = (
            await self._db.execute(
                select(
                    func.count(ActivityDayModel.person_id.distinct()),
                    func.coalesce(func.sum(ActivityDayModel.logins), 0),
                )
                .join(PersonModel, PersonModel.id == ActivityDayModel.person_id)
                .where(in_period)
            )
        ).one()
        rows = await self._db.execute(
            select(ActivityDayModel.day, func.count())
            .join(PersonModel, PersonModel.id == ActivityDayModel.person_id)
            .where(in_period)
            .group_by(ActivityDayModel.day)
        )
        per_day = {day: int(count) for day, count in rows.all()}
        return Visits(
            since=since,
            people=totals[0],
            logins=totals[1],
            # Days before counting began are left out, not shown as zero.
            by_day=[
                DailyCount(day=day, count=per_day.get(day, 0))
                for day in (
                    first_day + timedelta(days=index)
                    for index in range((today - first_day).days + 1)
                )
                if since is not None and day >= since
            ],
        )

    async def _waiting(self) -> WaitingWork:
        documents = (
            await self._db.execute(
                select(
                    _count_if(WorkerVettingModel.id_status == VerificationStatusEnum.PENDING),
                    _count_if(
                        WorkerVettingModel.police_clearance_status
                        == VerificationStatusEnum.PENDING
                    ),
                )
            )
        ).one()
        reviews = await self._db.scalar(
            select(func.count())
            .select_from(ReviewModel)
            .where(ReviewModel.reported_at.is_not(None), ReviewModel.moderated_at.is_(None))
        )
        disputes = await self._db.scalar(
            select(func.count())
            .select_from(DisputeModel)
            .where(DisputeModel.status == DisputeStatusEnum.OPEN)
        )
        return WaitingWork(
            identity_documents=documents[0] + documents[1],
            reported_reviews=reviews or 0,
            open_disputes=disputes or 0,
        )

    async def list_users(
        self,
        *,
        query: str | None,
        user_type: UserTypeFilter | None,
        status: UserStatusFilter | None,
        limit: int,
        offset: int,
    ) -> UserPage:
        filters: list[ColumnElement[bool]] = []
        if query is not None:
            filters.append(_search_filter(query))
        if user_type is not None:
            filters.append(
                {
                    UserTypeFilter.HIRING: _IS_HIRING,
                    UserTypeFilter.WORKING: _IS_WORKING,
                    UserTypeFilter.STAFF: _IS_STAFF,
                }[user_type]
            )
        if status is not None:
            filters.append(_IS_FROZEN if status == UserStatusFilter.FROZEN else ~_IS_FROZEN)

        total = await self._db.scalar(
            select(func.count()).select_from(PersonModel).where(*filters)
        )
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
                roles=sorted(
                    person_from_model(model).capabilities, key=lambda role: role.value
                ),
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
                    _count_if(and_(JobModel.worker_id == user_id, _IS_COMPLETED)),
                    _count_if(and_(JobModel.buyer_id == user_id, _IS_COMPLETED)),
                    # A suggested worker (MATCHED) isn't hired yet, so nothing is under way.
                    _count_if(
                        and_(
                            JobModel.status.in_(JOB_BUSY_STATUSES),
                            JobModel.worker_id.is_not(None),
                        )
                    ),
                    _count_if(exists().where(DisputeModel.job_id == JobModel.id)),
                ).where(is_party)
            )
        ).one()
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
            select(JobModel, _HIRED_VIA_OFFER)
            .where(is_party)
            .order_by(JobModel.created_at.desc().nulls_last(), JobModel.id)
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
            active_jobs=counts[2],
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


class SqlAlchemyAccountControlRepository(AccountControlRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_for_update(self, user_id: uuid.UUID) -> Person | None:
        model = await self._db.scalar(
            select(PersonModel)
            .where(PersonModel.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return person_from_model(model) if model else None

    async def set_frozen(self, user_id: uuid.UUID, frozen_at: datetime | None) -> None:
        await self._db.execute(
            update(PersonModel).where(PersonModel.id == user_id).values(frozen_at=frozen_at)
        )

    async def record_action(
        self,
        *,
        person_id: uuid.UUID,
        actor_id: uuid.UUID,
        action: AccountActionEnum,
        reason: str,
        created_at: datetime,
    ) -> None:
        self._db.add(
            AccountActionModel(
                person_id=person_id,
                actor_id=actor_id,
                action=action,
                reason=reason,
                created_at=created_at,
            )
        )
        await self._db.flush()
