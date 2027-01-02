import { z } from "zod";

import { reviewDirectionSchema, reviewTagSchema } from "@/core/api/schemas/enums";
import { isoDate, uuid } from "@/core/api/schemas/primitives";

/** One side's review of the other on a completed job or crew job (ADR-011, ADR-016). */
export const reviewSchema = z.object({
  id: uuid,
  job_id: uuid.nullable(),
  crew_order_id: uuid.nullable(),
  direction: reviewDirectionSchema,
  rating: z.number().int().min(1).max(5),
  tags: z.array(reviewTagSchema),
  comment: z.string().nullable(),
  created_at: isoDate,
  published_at: isoDate.nullable(),
  visible_after: isoDate,
  had_dispute: z.boolean(),
  reply: z.string().nullable(),
  replied_at: isoDate.nullable(),
});

export const workReviewsSchema = z.object({
  job_id: uuid.nullable(),
  crew_order_id: uuid.nullable(),
  my_direction: reviewDirectionSchema,
  window_closes_at: isoDate.nullable(),
  can_review: z.boolean(),
  mine: reviewSchema.nullable(),
  theirs: reviewSchema.nullable(),
  is_theirs_waiting: z.boolean(),
});

export const publicReviewSchema = z.object({
  id: uuid,
  direction: reviewDirectionSchema,
  rating: z.number().int().min(1).max(5),
  tags: z.array(reviewTagSchema),
  comment: z.string().nullable(),
  reviewer_name: z.string(),
  reviewer_suburb: z.string().nullable(),
  trade: z.string(),
  created_at: isoDate,
  had_dispute: z.boolean(),
  reply: z.string().nullable(),
  replied_at: isoDate.nullable(),
});

export const reviewSummarySchema = z.object({
  count: z.number().int(),
  average: z.coerce.number().nullable(),
  score: z.coerce.number().nullable(),
  is_new: z.boolean(),
  tag_counts: z.record(z.string(), z.number().int()),
});

export const reviewPageSchema = z.object({
  summary: reviewSummarySchema,
  reviews: z.array(publicReviewSchema),
});

export type Review = z.infer<typeof reviewSchema>;

export type WorkReviews = z.infer<typeof workReviewsSchema>;

export type PublicReview = z.infer<typeof publicReviewSchema>;

export type ReviewSummary = z.infer<typeof reviewSummarySchema>;

export type ReviewPage = z.infer<typeof reviewPageSchema>;
