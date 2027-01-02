import { z } from "zod";

import {
  currencySchema,
  gradeSchema,
  jobStatusSchema,
  normalizeIsoDate,
  reportReasonSchema,
  reviewDirectionSchema,
  roleSchema,
  tradeSchema,
} from "@/core/api/schemas";

/* The admin side's contract (ADR-014): backend/app/apps/admin/interface_adapters/schemas.py. */

const count = z.number().int();
const isoDate = z.string().transform(normalizeIsoDate);
const reviewStatus = z.enum(["PENDING", "VERIFIED", "REJECTED"]).nullable();

export const analyticsSchema = z.object({
  days: count,
  users: z.object({
    total: count,
    hiring: count,
    working: count,
    both: count,
    staff: count,
    frozen: count,
  }),
  signups: count,
  signups_previous: count,
  signups_by_day: z.array(z.object({ day: z.string(), count })),
  active_people: count,
  visits: z.object({
    since: z.string().nullable(),
    people: count,
    logins: count,
    by_day: z.array(z.object({ day: z.string(), count })),
  }),
  jobs: z.object({
    posted: count,
    got_offer: count,
    hired: count,
    completed: count,
    cancelled: count,
    hired_through_offer: count,
    hired_picked_by_client: count,
  }),
  jobs_posted_previous: count,
  completed_value: z.array(z.object({ currency: currencySchema, amount: z.coerce.number() })),
  trades: z.array(z.object({ trade: tradeSchema, posted: count, hired: count })),
  top_workers: z.array(
    z.object({
      worker_id: z.string(),
      display_name: z.string().nullable(),
      jobs_won: count,
      jobs_completed: count,
      through_offer: count,
    }),
  ),
  waiting: z.object({
    identity_documents: count,
    reported_reviews: count,
    open_disputes: count,
    open_reports: count,
  }),
});

const adminUserSchema = z.object({
  id: z.string(),
  phone: z.string(),
  display_name: z.string().nullable(),
  roles: z.array(roleSchema),
  home_suburb: z.string().nullable(),
  created_at: isoDate.nullable(),
  frozen_at: isoDate.nullable(),
  jobs_posted: count,
  jobs_won: count,
});

export const adminUserPageSchema = z.object({ total: count, users: z.array(adminUserSchema) });

export const adminUserDetailSchema = z.object({
  summary: adminUserSchema,
  trades: z.array(tradeSchema),
  grade: gradeSchema.nullable(),
  id_status: reviewStatus,
  police_clearance_status: reviewStatus,
  rating_average: z.number().nullable(),
  rating_count: count,
  offers_sent: count,
  jobs_completed_as_worker: count,
  jobs_completed_as_client: count,
  disputes: count,
  active_jobs: count,
  last_visit_on: z.string().nullable(),
  logins: count,
  recent_jobs: z.array(
    z.object({
      job_id: z.string(),
      trade: tradeSchema,
      suburb: z.string(),
      status: jobStatusSchema,
      created_at: isoDate.nullable(),
      is_worker: z.boolean(),
      hired_through: z.enum(["OFFER", "PICKED_BY_CLIENT"]).nullable(),
    }),
  ),
  actions: z.array(
    z.object({
      action: z.enum(["FREEZE", "UNFREEZE"]),
      reason: z.string(),
      actor_name: z.string().nullable(),
      created_at: isoDate,
    }),
  ),
});

export const pendingDocumentSchema = z.object({
  worker_id: z.string(),
  worker_name: z.string().nullable(),
  worker_phone: z.string(),
  document: z.enum(["ID", "POLICE_CLEARANCE"]),
  photo_url: z.string(),
  submitted_at: isoDate.nullable(),
  id_status: reviewStatus,
  id_verified_name: z.string().nullable(),
});

export const reportedReviewSchema = z.object({
  review_id: z.string(),
  direction: reviewDirectionSchema,
  rating: count,
  comment: z.string().nullable(),
  reply: z.string().nullable(),
  report_reason: z.string().nullable(),
  reported_at: isoDate.nullable(),
  subject_name: z.string().nullable(),
  author_name: z.string().nullable(),
});

export const openDisputeSchema = z.object({
  id: z.string(),
  job_id: z.string(),
  trade: tradeSchema,
  suburb: z.string(),
  reason: z.string(),
  created_at: isoDate.nullable(),
  quote_amount: z.coerce.number().nullable(),
  currency: currencySchema.nullable(),
  client_id: z.string(),
  client_name: z.string().nullable(),
  client_phone: z.string(),
  worker_id: z.string(),
  worker_name: z.string().nullable(),
  worker_phone: z.string(),
});

const reportPersonSchema = z.object({
  id: z.string(),
  name: z.string().nullable(),
  phone: z.string(),
});

/** One side of a job reporting the other (ADR-016), or what someone wrote (ADR-019). */
export const staffReportSchema = z.object({
  id: z.string(),
  kind: z.enum(["WORK", "CONTENT"]),
  reason: reportReasonSchema,
  details: z.string().nullable(),
  created_at: isoDate,
  closed_at: isoDate.nullable(),
  outcome: z.enum(["UPHELD", "DISMISSED"]).nullable(),
  staff_note: z.string().nullable(),
  /** Null when the report isn't about a job. */
  trade: tradeSchema.nullable(),
  suburb: z.string().nullable(),
  quote_amount: z.coerce.number().nullable(),
  currency: currencySchema.nullable(),
  reporter: reportPersonSchema,
  subject: reportPersonSchema,
  is_subject_worker: z.boolean(),
  is_subject_frozen: z.boolean(),
  upheld_before: count,
});

export type StaffReport = z.output<typeof staffReportSchema>;
export type PendingDocument = z.output<typeof pendingDocumentSchema>;
export type ReportedReview = z.output<typeof reportedReviewSchema>;
export type OpenDispute = z.output<typeof openDisputeSchema>;
export type Analytics = z.output<typeof analyticsSchema>;
export type AdminUser = z.output<typeof adminUserSchema>;
export type AdminUserDetail = z.output<typeof adminUserDetailSchema>;
