"""Staff side of reviews (ADR-011). OPS only."""

import uuid
from collections.abc import Sequence

from fastapi import APIRouter, Depends
from opentelemetry import trace

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import RequireRole
from app.apps.reviews.domain.entities import Review
from app.apps.reviews.domain.services import (
    ListReportedReviewsUseCase,
    ModerateReviewUseCase,
)
from app.apps.reviews.interface_adapters.dependencies import (
    get_list_reported_reviews_use_case,
    get_moderate_review_use_case,
)
from app.apps.reviews.interface_adapters.schemas import (
    ModerationCreate,
    ReportedReviewOut,
    ReviewOut,
)
from app.core.pagination import Pagination, pagination_params
from app.core.telemetry import logger
from app.shared_kernel.enums import RoleEnum

router = APIRouter(prefix="/ops/reviews", tags=["ops"])
tracer = trace.get_tracer(__name__)


@router.get("/reported", response_model=list[ReportedReviewOut])
async def list_reported_reviews(
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    pagination: Pagination = Depends(pagination_params),
    use_case: ListReportedReviewsUseCase = Depends(get_list_reported_reviews_use_case),
) -> Sequence[ReportedReviewOut]:
    with tracer.start_as_current_span("ops.reviews.list_reported") as span:
        rows = await use_case.execute(limit=pagination.limit, offset=pagination.offset)
        span.set_attribute("reviews.reported_count", len(rows))
        return [
            ReportedReviewOut(
                review_id=row.review.id,
                job_id=row.review.job_id,
                crew_order_id=row.review.crew_order_id,
                direction=row.review.direction,
                rating=row.review.rating,
                comment=row.review.comment,
                reply=row.review.reply,
                report_reason=row.review.report_reason,
                reported_at=row.review.reported_at,
                subject_name=row.subject_name,
                author_name=row.author_name,
            )
            for row in rows
        ]


@router.post("/{review_id}/moderate", response_model=ReviewOut)
async def moderate_review(
    review_id: uuid.UUID,
    payload: ModerationCreate,
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    use_case: ModerateReviewUseCase = Depends(get_moderate_review_use_case),
) -> Review:
    """Keep a reported review, or remove it from view and from the rating."""
    with tracer.start_as_current_span("ops.reviews.moderate") as span:
        span.set_attribute("review.id", str(review_id))
        span.set_attribute("review.decision", payload.decision)
        review = await use_case.execute(
            review_id=review_id,
            moderator_id=current_user.id,
            remove=payload.decision == "REMOVE",
        )
        logger.info(
            f"Review moderated review_id={review_id} decision={payload.decision}",
            extra={
                "audit": {
                    "event": "review_moderated",
                    "review_id": str(review_id),
                    "moderator_id": str(current_user.id),
                    "decision": payload.decision,
                }
            },
        )
        return review
