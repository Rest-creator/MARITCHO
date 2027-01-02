import uuid
from datetime import datetime

from app.apps.jobs.domain.eligibility import (
    EligibilityAction,
    JobEligibility,
    audit_eligibility_denial,
    evaluate_job_eligibility,
    missing_check_eligibility,
    own_job_eligibility,
    trades_worth_scanning,
)
from app.apps.jobs.domain.entities import (
    JobSearchResult,
    JobStatusEnum,
    MatchCandidate,
    OpenJobCandidate,
)
from app.apps.jobs.domain.matching import JobMatchingService
from app.apps.jobs.domain.repositories import (
    JobOfferRepository,
    JobRepository,
)
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.shared_kernel.embeddings import (
    RELEVANCE_THRESHOLD,
    cosine_similarity,
    embed_text,
    infer_best_trade,
    relevance_score,
)
from app.shared_kernel.enums import (
    DistanceBandEnum,
    NeededByEnum,
    TradeEnum,
    WorkerCheckEnum,
)
from app.shared_kernel.geo import BAND_RANK, classify_distance
from app.shared_kernel.ports import (
    BlockPort,
    PremiumPort,
    SuburbLookupPort,
    WorkerMatchingProfilePort,
)
from app.shared_kernel.unit_of_work import UnitOfWork


class GetJobMatchesUseCase:
    """Run the matching engine and return up to 3 ranked worker candidates.

    The first call on a REQUESTED job transitions it to MATCHED. A job past
    that lifecycle stage (BOOKED or later) no longer accepts new matches.
    """

    def __init__(
        self,
        jobs: JobRepository,
        matching: JobMatchingService,
        offers: JobOfferRepository,
        uow: UnitOfWork,
    ) -> None:
        self._jobs = jobs
        self._matching = matching
        self._offers = offers
        self._uow = uow

    async def execute(self, job_id: uuid.UUID, current_user_id: uuid.UUID) -> list[MatchCandidate]:
        job = await self._jobs.get_for_update(job_id)
        if job is None:
            raise NotFoundError("Job not found")

        if job.buyer_id != current_user_id:
            raise ForbiddenError("Not permitted to view matches for this job")

        if job.status not in (JobStatusEnum.REQUESTED, JobStatusEnum.MATCHED):
            raise ConflictError("Job is no longer accepting matches")

        offers_by_worker = await self._offers.get_for_job(job.id)
        candidates = await self._matching.find_top_candidates(
            job, priority_worker_ids=set(offers_by_worker)
        )
        for candidate in candidates:
            offer = offers_by_worker.get(candidate.worker_id)
            if offer is not None:
                candidate.quoted_amount = offer.quoted_amount
                candidate.availability_note = offer.availability_note
                candidate.quoted_at = offer.updated_at or offer.created_at

        if job.status == JobStatusEnum.REQUESTED:
            job.status = JobStatusEnum.MATCHED
            await self._jobs.save(job)
            await self._uow.commit()

        return candidates


class ListOpenJobsForWorkerUseCase:
    """Worker-facing reverse view of matching: given a worker, find jobs
    (across all of that worker's trades) they could still submit a
    JobOffer on. Mirrors JobMatchingService.find_top_candidates' distance
    loop in the opposite direction (one worker -> many jobs instead of one
    job -> many workers), reusing the same shared_kernel.geo helpers.
    """

    def __init__(
        self,
        jobs: JobRepository,
        worker_profiles: WorkerMatchingProfilePort,
        suburbs: SuburbLookupPort,
        premium: PremiumPort,
        blocks: BlockPort,
    ) -> None:
        self._jobs = jobs
        self._worker_profiles = worker_profiles
        self._suburbs = suburbs
        self._premium = premium
        self._blocks = blocks

    async def execute(
        self,
        worker_id: uuid.UUID,
        *,
        limit: int,
        offset: int,
        query: str | None = None,
    ) -> list[OpenJobCandidate]:
        skills = await self._worker_profiles.get_skills_for_worker(worker_id)
        if not skills:
            return []

        areas = (await self._worker_profiles.get_service_areas({worker_id})).get(worker_id, [])
        if not areas:
            return []

        cleaned_query = (query or "").strip()
        similarity_by_job_id: dict[uuid.UUID, float] = {}
        if cleaned_query:
            query_vec = embed_text(cleaned_query)
            vector_hits = await self._jobs.search_open_by_vector(
                query_vec, trades=trades_worth_scanning(skills), limit=100
            )
            candidate_jobs = []
            for job, sim in vector_hits:
                score = relevance_score(
                    cleaned_query,
                    sim,
                    description=job.problem_description,
                    suburb=job.suburb,
                    trade=job.trade.value,
                )
                if score >= RELEVANCE_THRESHOLD:
                    candidate_jobs.append(job)
                    similarity_by_job_id[job.id] = score
        else:
            candidate_jobs = []
            for trade in trades_worth_scanning(skills):
                candidate_jobs.extend(await self._jobs.list_open_for_trade(trade))
        # Own trades always pass; catch-all jobs only when their description
        # clearly reads as one of this worker's trades (similarity search).
        # A dual-role account never sees its own posted jobs in this feed —
        # offering on it is blocked downstream anyway (own_job_eligibility),
        # but surfacing it here would just be a dead end.
        checks = (await self._worker_profiles.get_passed_checks({worker_id})).get(worker_id, set())
        blocked_ids = await self._blocks.blocked_with(worker_id)
        candidate_jobs = [
            job
            for job in candidate_jobs
            if job.buyer_id != worker_id
            and job.buyer_id not in blocked_ids
            and (job.required_check is None or job.required_check in checks)
            and evaluate_job_eligibility(
                job_trade=job.trade,
                problem_description=job.problem_description or "",
                worker_skills=skills,
            ).is_eligible
        ]
        if not candidate_jobs:
            return []

        suburb_names = {job.suburb for job in candidate_jobs} | {area.suburb for area in areas}
        coords = await self._suburbs.get_coords(suburb_names)

        premium_ids = await self._premium.get_premium_ids({job.buyer_id for job in candidate_jobs})

        ranked: list[tuple[bool, float, datetime, OpenJobCandidate]] = []
        for job in candidate_jobs:
            best: tuple[int, float, DistanceBandEnum] | None = None
            for area in areas:
                band, km = classify_distance(job.suburb, area.suburb, coords)
                rank = BAND_RANK[band]
                if best is None or (rank, km) < (best[0], best[1]):
                    best = (rank, km, band)

            assert best is not None, "areas is non-empty, so best must be set"
            band_rank, km, band = best
            if band == DistanceBandEnum.FAR:
                continue

            sim_score = similarity_by_job_id.get(job.id)
            candidate = OpenJobCandidate(
                job_id=job.id,
                trade=job.trade,
                suburb=job.suburb,
                budget_amount=job.budget_amount,
                problem_description=job.problem_description or "",
                created_at=job.created_at,
                distance_band=band,
                distance_km=round(km, 1),
                needed_by=job.needed_by,
                similarity_score=sim_score,
                pricing_mode=job.pricing_mode,
                is_premium=job.buyer_id in premium_ids,
            )
            needed_value = (
                job.needed_by.value
                if isinstance(job.needed_by, NeededByEnum)
                else str(job.needed_by)
            )
            urgent_rank = {"TODAY": 0, "THIS_WEEK": 1, "FLEXIBLE": 2}.get(needed_value, 2)
            base_rank = float(urgent_rank * 10 + band_rank)
            if sim_score is not None:
                # Boost higher vector similarity first while still respecting distance/urgency
                sort_score = base_rank - (sim_score * 25.0)
            else:
                sort_score = base_rank
            # Premium jobs come first when browsing; a search goes by what fits best.
            is_after = not candidate.is_premium and not cleaned_query
            ranked.append((is_after, sort_score, job.created_at or datetime.min, candidate))

        ranked.sort(key=lambda entry: (entry[0], entry[1], -entry[2].timestamp()))
        return [entry[3] for entry in ranked[offset : offset + limit]]


class SearchOpenJobsUseCase:
    """pgvector-powered hybrid semantic search across open jobs.

    Buyers search everything. A *worker* only ever sees jobs they're
    eligible for (see `eligibility.py`): previously a solar installer's
    search surfaced plumbing jobs they could open but never take."""

    def __init__(
        self,
        jobs: JobRepository,
        blocks: BlockPort,
        worker_profiles: WorkerMatchingProfilePort | None = None,
    ) -> None:
        self._jobs = jobs
        self._blocks = blocks
        self._worker_profiles = worker_profiles

    async def execute(
        self,
        query: str,
        *,
        viewer_id: uuid.UUID,
        trade: TradeEnum | None = None,
        suburb: str | None = None,
        limit: int = 20,
        worker_id: uuid.UUID | None = None,
    ) -> list[JobSearchResult]:
        cleaned = query.strip()
        if not cleaned:
            return []

        worker_skills: set[TradeEnum] | None = None
        checks: set[WorkerCheckEnum] = set()
        if worker_id is not None and self._worker_profiles is not None:
            worker_skills = await self._worker_profiles.get_skills_for_worker(worker_id)
            checks = (await self._worker_profiles.get_passed_checks({worker_id})).get(
                worker_id, set()
            )
            scannable = trades_worth_scanning(worker_skills)
            if not scannable or (trade is not None and trade not in scannable):
                return []

        inferred_trade, _ = infer_best_trade(cleaned)
        query_vec = embed_text(cleaned, trade=trade, suburb=suburb)
        if trade is not None:
            trades_filter: list[TradeEnum] | None = [trade]
        elif worker_skills is not None:
            trades_filter = trades_worth_scanning(worker_skills)
        else:
            trades_filter = None
        rows = await self._jobs.search_open_by_vector(
            query_vec,
            trades=trades_filter,
            suburb=suburb,
            limit=limit,
        )
        blocked_ids = await self._blocks.blocked_with(viewer_id)
        results: list[JobSearchResult] = []
        for job, sim in rows:
            if job.buyer_id in blocked_ids:
                continue
            if worker_skills is not None and (
                job.buyer_id == worker_id
                or (job.required_check is not None and job.required_check not in checks)
                or not evaluate_job_eligibility(
                    job_trade=job.trade,
                    problem_description=job.problem_description or "",
                    worker_skills=worker_skills,
                ).is_eligible
            ):
                continue
            # Re-check direct cosine similarity as a safeguard if DB distance was 0
            if sim == 0.0 and job.problem_description:
                job_vec = embed_text(job.problem_description, trade=job.trade, suburb=job.suburb)
                sim = max(0.0, cosine_similarity(query_vec, job_vec))
            final_score = relevance_score(
                cleaned,
                sim,
                description=job.problem_description,
                suburb=job.suburb,
                trade=job.trade.value,
            )
            if final_score < RELEVANCE_THRESHOLD:
                continue
            results.append(
                JobSearchResult(
                    job_id=job.id,
                    trade=job.trade,
                    suburb=job.suburb,
                    budget_amount=job.budget_amount,
                    problem_description=job.problem_description or "",
                    created_at=job.created_at,
                    needed_by=job.needed_by,
                    similarity_score=final_score,
                    matched_trade=inferred_trade,
                    pricing_mode=job.pricing_mode,
                )
            )
        results.sort(
            key=lambda item: (
                -item.similarity_score,
                -(item.created_at.timestamp() if item.created_at else 0.0),
            )
        )
        return results[:limit]


class CheckJobEligibilityUseCase:
    """Can this worker see and offer on this job? Lets the app explain a
    mismatch ("this job needs plumbing…") instead of a dead end, and audits
    every denied look."""

    def __init__(self, jobs: JobRepository, worker_profiles: WorkerMatchingProfilePort) -> None:
        self._jobs = jobs
        self._worker_profiles = worker_profiles

    async def execute(self, *, job_id: uuid.UUID, worker_id: uuid.UUID) -> JobEligibility:
        job = await self._jobs.get(job_id)
        if job is None:
            raise NotFoundError("Job not found")
        skills = await self._worker_profiles.get_skills_for_worker(worker_id)
        eligibility = own_job_eligibility(
            job_trade=job.trade, buyer_id=job.buyer_id, worker_id=worker_id
        ) or evaluate_job_eligibility(
            job_trade=job.trade,
            problem_description=job.problem_description or "",
            worker_skills=skills,
        )
        if eligibility.is_eligible and job.required_check is not None:
            checks = await self._worker_profiles.get_passed_checks({worker_id})
            eligibility = (
                missing_check_eligibility(
                    job_trade=job.trade,
                    required_check=job.required_check,
                    passed_checks=checks.get(worker_id, set()),
                )
                or eligibility
            )
        if not eligibility.is_eligible:
            audit_eligibility_denial(
                action=EligibilityAction.VIEW,
                worker_id=worker_id,
                job_id=job_id,
                eligibility=eligibility,
                worker_skills=skills,
            )
        return eligibility
