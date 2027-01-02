from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import and_, exists, func, select, union
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.infrastructure.models import (
    ActivityDayModel,
    PersonModel,
)
from app.apps.admin.domain.entities import (
    Analytics,
    DailyCount,
    JobFunnel,
    MoneyTotal,
    TradeActivity,
    UserTotals,
    Visits,
    WaitingWork,
    WorkerActivity,
)
from app.apps.admin.domain.repositories import (
    AnalyticsRepository,
)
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
from app.apps.jobs.domain.entities import DisputeStatusEnum, JobStatusEnum
from app.apps.jobs.infrastructure.models import DisputeModel, JobModel, JobOfferModel
from app.apps.messaging.infrastructure.models import MessageModel
from app.apps.reports.infrastructure.models import PersonReportModel
from app.apps.reviews.infrastructure.models import ReviewModel
from app.apps.workers.infrastructure.models import WorkerVettingModel
from app.shared_kernel.clock import LOCAL_TZ, local_date
from app.shared_kernel.enums import VerificationStatusEnum

_LOCAL_TZ_NAME = "Africa/Harare"

_TOP_WORKERS = 10

_IS_HIRED = JobModel.worker_id.is_not(None)
_HAS_OFFER = exists().where(JobOfferModel.job_id == JobModel.id)


class SqlAlchemyAnalyticsRepository(AnalyticsRepository):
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
                    count_if(IS_HIRING),
                    count_if(IS_WORKING),
                    count_if(and_(IS_HIRING, IS_WORKING)),
                    count_if(IS_STAFF),
                    count_if(IS_FROZEN),
                    count_if(
                        and_(
                            ~IS_STAFF,
                            PersonModel.created_at >= previous_start,
                            PersonModel.created_at < start,
                        )
                    ),
                )
                .select_from(PersonModel)
                .where(~IS_DELETED)
            )
        ).one()

        local_day = func.date(func.timezone(_LOCAL_TZ_NAME, PersonModel.created_at))
        signup_rows = await self._db.execute(
            select(local_day, func.count())
            .where(PersonModel.created_at >= start, ~IS_STAFF)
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
                    count_if(_HAS_OFFER),
                    count_if(_IS_HIRED),
                    count_if(IS_COMPLETED),
                    count_if(JobModel.status == JobStatusEnum.CANCELLED),
                    count_if(and_(_IS_HIRED, HIRED_VIA_OFFER)),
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
                IS_COMPLETED,
                JobModel.currency.is_not(None),
                JobModel.quote_amount.is_not(None),
            )
            .group_by(JobModel.currency)
            .order_by(JobModel.currency)
        )
        trade_rows = await self._db.execute(
            select(JobModel.trade, func.count().label("posted"), count_if(_IS_HIRED))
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
                count_if(IS_COMPLETED),
                count_if(HIRED_VIA_OFFER),
            )
            .join(PersonModel, PersonModel.id == JobModel.worker_id)
            .where(in_period)
            .group_by(JobModel.worker_id, PersonModel.display_name)
            .order_by(won.desc(), count_if(IS_COMPLETED).desc(), JobModel.worker_id)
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
        in_period = and_(ActivityDayModel.day.between(first_day, today), ~IS_STAFF)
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
                    count_if(WorkerVettingModel.id_status == VerificationStatusEnum.PENDING),
                    count_if(
                        WorkerVettingModel.police_clearance_status == VerificationStatusEnum.PENDING
                    ),
                )
            )
        ).one()
        reviews = await self._db.scalar(
            select(func.count())
            .select_from(ReviewModel)
            .where(ReviewModel.reported_at.is_not(None), ReviewModel.hidden_at.is_(None))
        )
        disputes = await self._db.scalar(
            select(func.count())
            .select_from(DisputeModel)
            .where(DisputeModel.status == DisputeStatusEnum.OPEN)
        )
        reports = await self._db.scalar(
            select(func.count())
            .select_from(PersonReportModel)
            .where(PersonReportModel.closed_at.is_(None))
        )
        return WaitingWork(
            identity_documents=documents[0] + documents[1],
            reported_reviews=reviews or 0,
            open_disputes=disputes or 0,
            open_reports=reports or 0,
        )
