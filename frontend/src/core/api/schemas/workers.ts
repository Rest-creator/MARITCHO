import { z } from "zod";

import {
  distanceBandSchema,
  gradeSchema,
  tradeSchema,
  verificationStatusSchema,
} from "@/core/api/schemas/enums";
import { decimal, isoDate, nullableDecimal, uuid } from "@/core/api/schemas/primitives";

export const skillSchema = z.object({
  id: uuid,
  worker_id: uuid,
  trade: tradeSchema,
  grade: gradeSchema.nullable(),
  proof_url: z.string().nullable(),
});

export const serviceAreaSchema = z.object({
  id: uuid,
  worker_id: uuid,
  suburb: z.string(),
  travel_means: z.string().nullable(),
});

export const standingSchema = z.object({
  worker_id: uuid,
  grade: gradeSchema,
  on_time_rate: decimal,
  dispute_rate: decimal,
  fill_rate: decimal,
  jobs_completed: z.number().int(),
  is_frozen: z.boolean(),
  rating_average: nullableDecimal.optional(),
  rating_count: z.number().int().optional(),
});

export const referenceSchema = z.object({
  id: uuid,
  worker_id: uuid,
  name: z.string(),
  phone: z.string(),
  created_at: isoDate,
});

/** A photo shown to clients as evidence of completed work. */
export const workPhotoSchema = z.object({
  id: uuid,
  photo_url: z.string(),
  created_at: isoDate,
});

export const workerVettingSchema = z.object({
  worker_id: uuid,
  id_photo_url: z.string().nullable(),
  id_submitted_at: isoDate.nullable(),
  reference_count: z.number().int(),
  vouch_count: z.number().int(),
  grade: gradeSchema,
  police_clearance_url: z.string().nullable().optional(),
  police_clearance_submitted_at: isoDate.nullable().optional(),
  // ADR-010: badges follow an OPS review, not the upload.
  id_status: verificationStatusSchema.nullable().optional(),
  id_rejection_reason: z.string().nullable().optional(),
  id_verified_name: z.string().nullable().optional(),
  police_clearance_status: verificationStatusSchema.nullable().optional(),
  police_clearance_rejection_reason: z.string().nullable().optional(),
  /** Plain dates (YYYY-MM-DD). */
  police_clearance_issued_on: z.string().nullable().optional(),
  police_clearance_expires_on: z.string().nullable().optional(),
  has_police_clearance: z.boolean().optional(),
});

export const vouchSchema = z.object({
  id: uuid,
  worker_id: uuid,
  voucher_id: uuid,
  created_at: isoDate,
});

export const workerWorkRecordSchema = z.object({
  job_id: uuid,
  what_was_done: z.string(),
  client_words: z.string().nullable().optional(),
  before_photo_url: z.string().nullable().optional(),
  after_photo_url: z.string().nullable().optional(),
  signed_off_at: isoDate.nullable().optional(),
});

export const workerSummarySchema = z.object({
  worker_id: uuid,
  display_name: z.string().nullable().optional(),
  suburb: z.string().nullable().optional(),
  trades: z.array(tradeSchema),
  proof_urls: z.array(z.string()).optional().default([]),
  grade: gradeSchema,
  on_time_rate: decimal,
  dispute_rate: decimal,
  fill_rate: decimal,
  jobs_completed: z.number().int(),
  rating_average: nullableDecimal.optional(),
  rating_count: z.number().int().optional(),
  is_available: z.boolean().optional().default(true),
  travel_km: z.number().int().optional().default(50),
  travel_means: z.string().nullable().optional(),
  distance_band: distanceBandSchema.nullable().optional(),
  distance_km: z.number().nullable().optional(),
  similarity_score: z.number().nullable().optional(),
  has_police_clearance: z.boolean().optional(),
});

export const workerProfileSchema = workerSummarySchema.extend({
  service_areas: z.array(z.string()).optional().default([]),
  reference_count: z.number().int().optional().default(0),
  recent_work: z.array(workerWorkRecordSchema).optional().default([]),
  work_photo_urls: z.array(z.string()).optional().default([]),
});

export type Skill = z.infer<typeof skillSchema>;

export type ServiceArea = z.infer<typeof serviceAreaSchema>;

export type Standing = z.infer<typeof standingSchema>;

export type Reference = z.infer<typeof referenceSchema>;

export type WorkPhoto = z.infer<typeof workPhotoSchema>;

export type WorkerVetting = z.infer<typeof workerVettingSchema>;

export type Vouch = z.infer<typeof vouchSchema>;

export type WorkerWorkRecord = z.infer<typeof workerWorkRecordSchema>;

export type WorkerSummary = z.infer<typeof workerSummarySchema>;

export type WorkerProfile = z.infer<typeof workerProfileSchema>;
