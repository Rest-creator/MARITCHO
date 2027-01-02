import { z } from "zod";

import { isoDate, uuid } from "@/core/api/schemas/primitives";

/** Why one side of a job reports the other (ADR-016). */
export const reportReasonSchema = z.enum([
  "DIDNT_PAY",
  "PAID_LESS",
  "NOT_THERE",
  "DIDNT_COME",
  "TOOK_MONEY",
  "CHANGED_PRICE",
  "UNSAFE",
  "OTHER",
  // About what someone wrote, posted or showed (ADR-019).
  "OFFENSIVE",
  "SCAM",
]);

/** The signed-in person's own report; what staff decide isn't included. */
export const myReportSchema = z.object({
  id: uuid,
  reason: reportReasonSchema,
  details: z.string().nullable(),
  created_at: isoDate,
  is_closed: z.boolean(),
});

export type ReportReason = z.infer<typeof reportReasonSchema>;
export type MyReport = z.infer<typeof myReportSchema>;
