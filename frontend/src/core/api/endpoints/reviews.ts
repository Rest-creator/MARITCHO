import { apiRequest } from "@/core/api/http";
import {
  type Review,
  type ReviewPage,
  reviewPageSchema,
  reviewSchema,
  type ReviewTag,
  type WorkReviews,
  workReviewsSchema,
} from "@/core/api/schemas";
import { type WorkRef, workPath } from "@/core/api/work";

export type SubmitReviewInput = WorkRef & {
  rating: number;
  tags: ReviewTag[];
  comment?: string;
};

export function submitReview({ rating, tags, comment, ...work }: SubmitReviewInput): Promise<void> {
  return apiRequest(`${workPath(work)}/review`, {
    method: "POST",
    body: { rating, tags, ...(comment === undefined ? {} : { comment }) },
  });
}

/** Both sides' reviews of one job or crew job, as the signed-in party sees them (ADR-011). */
export function fetchWorkReviews(work: WorkRef): Promise<WorkReviews> {
  return apiRequest(`${workPath(work)}/reviews`, { schema: workReviewsSchema });
}

export function fetchWorkerReviews(workerId: string, limit: number = 20): Promise<ReviewPage> {
  return apiRequest(`/workers/${encodeURIComponent(workerId)}/reviews?limit=${limit}`, {
    schema: reviewPageSchema,
  });
}

/** What workers said about the client behind an open job (who stays hidden). */
export function fetchClientReviewsForJob(jobId: string): Promise<ReviewPage> {
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}/client-reviews?limit=3`, {
    schema: reviewPageSchema,
  });
}

export function replyToReview(reviewId: string, reply: string): Promise<Review> {
  return apiRequest(`/reviews/${encodeURIComponent(reviewId)}/reply`, {
    method: "POST",
    body: { reply },
    schema: reviewSchema,
  });
}

export function reportReview(reviewId: string, reason: string): Promise<Review> {
  return apiRequest(`/reviews/${encodeURIComponent(reviewId)}/report`, {
    method: "POST",
    body: { reason },
    schema: reviewSchema,
  });
}
