import { z } from "zod";

import {
  currencySchema,
  distanceBandSchema,
  gradeSchema,
  jobStatusSchema,
  neededBySchema,
  pricingModeSchema,
  tradeSchema,
  workerCheckSchema,
} from "@/core/api/schemas/enums";
import { decimal, isoDate, nullableDecimal, uuid } from "@/core/api/schemas/primitives";

export const jobSchema = z.object({
  id: uuid,
  buyer_id: uuid,
  worker_id: uuid.nullable(),
  status: jobStatusSchema,
  trade: tradeSchema,
  suburb: z.string(),
  address: z.string(),
  landmark_narrative: z.string().nullable(),
  latitude: nullableDecimal,
  longitude: nullableDecimal,
  problem_description: z.string().nullable(),
  problem_photo_url: z.string().nullable(),
  budget_amount: nullableDecimal,
  currency: currencySchema.nullable(),
  labor_amount: nullableDecimal,
  materials_amount: nullableDecimal,
  quote_amount: nullableDecimal,
  created_at: isoDate,
  updated_at: isoDate,
  needed_by: neededBySchema.optional(),
  pricing_mode: pricingModeSchema.optional(),
  required_check: workerCheckSchema.nullable().optional(),
  /** Maritcho's commission, fixed at hire; null when this job isn't charged. */
  commission_percent: nullableDecimal.optional(),
  worker_display_name: z.string().nullable().optional(),
});

export const myJobSchema = jobSchema.extend({ offer_count: z.number().int() });

export const openJobSchema = z.object({
  job_id: uuid,
  trade: tradeSchema,
  suburb: z.string(),
  budget_amount: nullableDecimal,
  problem_description: z.string().nullable(),
  created_at: isoDate.nullable(),
  distance_band: distanceBandSchema,
  distance_km: z.number(),
  needed_by: neededBySchema.optional(),
  pricing_mode: pricingModeSchema.optional(),
  similarity_score: z.number().nullable().optional(),
  is_premium: z.boolean().optional(),
});

export const jobSearchResultSchema = z.object({
  job_id: uuid,
  trade: tradeSchema,
  suburb: z.string(),
  budget_amount: nullableDecimal,
  problem_description: z.string().nullable(),
  created_at: isoDate.nullable(),
  needed_by: neededBySchema.optional(),
  pricing_mode: pricingModeSchema.optional(),
  similarity_score: z.number(),
  matched_trade: tradeSchema.nullable().optional(),
});

export const skillSearchResultSchema = z.object({
  id: z.string(),
  label: z.string(),
  trade: tradeSchema.nullable(),
  category: z.string(),
  similarity_score: z.number(),
});

export const myOfferSchema = z.object({
  id: uuid,
  job_id: uuid,
  quoted_amount: decimal,
  availability_note: z.string().nullable(),
  created_at: isoDate,
  updated_at: isoDate,
  job_trade: tradeSchema,
  job_suburb: z.string(),
  job_status: jobStatusSchema,
  needed_by: neededBySchema.optional(),
});

export const jobOfferSchema = z.object({
  id: uuid,
  job_id: uuid,
  worker_id: uuid,
  quoted_amount: decimal,
  availability_note: z.string().nullable(),
  created_at: isoDate,
  updated_at: isoDate,
  worker_display_name: z.string().nullable().optional(),
});

export const matchCandidateSchema = z.object({
  worker_id: uuid,
  suburb: z.string(),
  travel_means: z.string().nullable(),
  distance_band: distanceBandSchema,
  distance_km: z.number(),
  grade: gradeSchema,
  on_time_rate: decimal,
  dispute_rate: decimal,
  fill_rate: decimal,
  jobs_completed: z.number().int(),
  reason: z.string(),
  quoted_amount: nullableDecimal,
  availability_note: z.string().nullable(),
  quoted_at: isoDate.nullable(),
  display_name: z.string().nullable().optional(),
  rating_average: nullableDecimal.optional(),
  rating_count: z.number().int().optional(),
  has_police_clearance: z.boolean().optional(),
});

export const disputeSchema = z.object({
  id: uuid,
  job_id: uuid,
  raised_by_id: uuid,
  reason: z.string(),
  status: z.string(),
  worker_response: z.string().nullable(),
  before_photo_url: z.string().nullable(),
  after_photo_url: z.string().nullable(),
  created_at: isoDate,
  responded_at: isoDate.nullable(),
});

export const recordEntrySchema = z.object({
  id: uuid,
  job_id: uuid,
  worker_id: uuid,
  what_was_done: z.string(),
  client_words: z.string().nullable(),
  before_photo_url: z.string().nullable(),
  after_photo_url: z.string().nullable(),
  signed_off_at: isoDate,
});

export const jobEligibilitySchema = z.object({
  is_eligible: z.boolean(),
  required_trade: tradeSchema,
  matched_by: z.enum(["TRADE", "SIMILARITY"]).nullable(),
  similarity_score: z.number().nullable(),
  reason: z.string(),
  missing_check: workerCheckSchema.nullable().optional(),
});

/**
 * Public teaser behind a shared job link (GET /jobs/{job_id}/share): only the
 * kind of work and the suburb. `trade` stays a string because the backend
 * knows more trades than the app's Stage One list.
 */
export const jobShareSchema = z.object({
  job_id: uuid,
  trade: z.string().min(1),
  suburb: z.string(),
  needed_by: neededBySchema,
  pricing_mode: pricingModeSchema,
  is_open: z.boolean(),
  created_at: isoDate.nullable(),
});

export type Job = z.infer<typeof jobSchema>;

export type MyJob = z.infer<typeof myJobSchema>;

export type OpenJob = z.infer<typeof openJobSchema>;

export type JobSearchResult = z.infer<typeof jobSearchResultSchema>;

export type SkillSearchResult = z.infer<typeof skillSearchResultSchema>;

export type MyOffer = z.infer<typeof myOfferSchema>;

export type JobOffer = z.infer<typeof jobOfferSchema>;

export type MatchCandidate = z.infer<typeof matchCandidateSchema>;

export type Dispute = z.infer<typeof disputeSchema>;

export type RecordEntry = z.infer<typeof recordEntrySchema>;

export type JobEligibility = z.infer<typeof jobEligibilitySchema>;

export type JobShare = z.infer<typeof jobShareSchema>;
